$ErrorActionPreference = 'Stop'
$env:ADB_LIBUSB='1'
$adb='.\home-panel\tablet\platform-tools\adb.exe'
if (!$env:PAD_SERIAL) { throw 'Set PAD_SERIAL first' }
$path='home-panel/tablet/home.html'
& $adb -s $env:PAD_SERIAL push $path /data/local/tmp/pad-home-update.html
if($LASTEXITCODE){throw 'USB transfer failed'}
$expected=(Get-FileHash $path).Hash.ToLower()
$install=@'
set -e
cd ha/www/home-panel
sha256sum /data/local/tmp/pad-home-update.html | grep -q EXPECTED
install -m 600 /data/local/tmp/pad-home-update.html index.staged
mv index.staged index.html
curl -fsS --max-time 8 http://127.0.0.1:8123/local/home-panel/index.html | sha256sum | grep EXPECTED
'@
python home-panel/tablet/tx.py ($install.Replace('EXPECTED',$expected))
if($LASTEXITCODE){throw 'Check failed'}
& $adb -s $env:PAD_SERIAL shell rm -f /data/local/tmp/pad-home-update.html
