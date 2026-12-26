param(
    $Jdk = "$HOME\.jdks\azul-17.0.16",
    $Work = 'C:\Windows\Temp\opencode\panelapk5'
)
$ErrorActionPreference = 'Stop'
$tools = "$Work\android-15"
$platform = "$Work\android-35\android.jar"
$out = "$Work\$(New-Guid)"
$keys = "$PSScriptRoot\signing"
$apk = "$PSScriptRoot\HomePanel.apk"
function Run($exe) {
    & $exe @args
    if ($LASTEXITCODE) { throw "$exe failed: $LASTEXITCODE" }
}
New-Item -Type Directory -Path "$out\classes" -Force | Out-Null
Push-Location $PSScriptRoot
try {
    # Chromium WebView requires both permissions to expose audio input devices.
    foreach ($permission in 'RECORD_AUDIO','MODIFY_AUDIO_SETTINGS') {
        if (!(Select-String -Path AndroidManifest.xml -SimpleMatch "android.permission.$permission" -Quiet)) {
            throw "Missing WebView microphone permission: $permission"
        }
    }
    Run "$tools\aapt2.exe" compile --dir res -o "$out\res.zip"
    Run "$tools\aapt2.exe" link -I $platform --manifest AndroidManifest.xml -o "$out\base.apk" "$out\res.zip"
    Run "$Jdk\bin\javac.exe" -encoding UTF-8 --release 8 -cp $platform -d "$out\classes" PanelActivity.java
    Run "$Jdk\bin\jar.exe" cf "$out\classes.jar" -C "$out\classes" .
    Run "$Jdk\bin\java.exe" -cp "$tools\lib\d8.jar" com.android.tools.r8.D8 --min-api 26 --lib $platform --output $out "$out\classes.jar"
    Run "$Jdk\bin\jar.exe" uf "$out\base.apk" -C $out classes.dex
    Run "$tools\zipalign.exe" -p 4 "$out\base.apk" "$out\aligned.apk"
    if (!(Test-Path $keys)) {
        New-Item -Type Directory $keys | Out-Null
        $bytes = New-Object byte[] 32
        [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        ConvertTo-SecureString ([Convert]::ToBase64String($bytes)) -AsPlainText -Force | ConvertFrom-SecureString | Set-Content "$keys\local.dpapi"
    }
    $secret = Get-Content "$keys\local.dpapi" | ConvertTo-SecureString
    $env:PANEL_SIGN_PASS = [Net.NetworkCredential]::new('', $secret).Password
    if (!(Test-Path "$keys\panel.p12")) {
        Run "$Jdk\bin\keytool.exe" -genkeypair -alias panel -keystore "$keys\panel.p12" '-storepass:env' PANEL_SIGN_PASS -dname 'CN=HomePanel' -keyalg RSA -keysize 3072 -validity 10000
    }
    Run "$Jdk\bin\java.exe" -jar "$tools\lib\apksigner.jar" sign --ks "$keys\panel.p12" --ks-pass env:PANEL_SIGN_PASS --v4-signing-enabled false --out $apk "$out\aligned.apk"
    Run "$Jdk\bin\java.exe" -jar "$tools\lib\apksigner.jar" verify --verbose $apk
} finally {
    Remove-Item Env:PANEL_SIGN_PASS -ErrorAction SilentlyContinue
    Pop-Location
}
