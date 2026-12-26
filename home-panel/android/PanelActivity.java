package local.homepanel.tablet;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.*;
import android.widget.Button;
import java.io.ByteArrayInputStream;
import java.util.Arrays;

public final class PanelActivity extends Activity {
    private static final String HOME = "http://127.0.0.1:8123/tablet-home/home";
    private WebView browser;
    private PermissionRequest pending;
    private View fullscreen;
    private WebChromeClient.CustomViewCallback callback;

    private static boolean local(Uri uri) {
        return "http".equals(uri.getScheme()) && "127.0.0.1:8123".equals(uri.getEncodedAuthority());
    }

    private static boolean allowed(WebResourceRequest request) {
        Uri uri = request.getUrl();
        if (local(uri)) return true;
        if (request.isForMainFrame()) return false;
        if ("data".equals(uri.getScheme()) || "about:blank".equals(uri.toString())) return true;
        if ("https".equals(uri.getScheme())) {
            String host = uri.getEncodedAuthority();
            return "api.open-meteo.com".equals(host) || "geocoding-api.open-meteo.com".equals(host);
        }
        if ("blob".equals(uri.getScheme())) uri = Uri.parse(uri.getEncodedSchemeSpecificPart());
        String endpoint = uri.getEncodedAuthority();
        return local(uri) || ("http".equals(uri.getScheme()) &&
                ("127.0.0.1:1984".equals(endpoint) || "127.0.0.1:1987".equals(endpoint)));
    }

    private boolean onPanel() {
        String page = browser.getUrl();
        return page != null && local(Uri.parse(page));
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        browser = new WebView(this);
        setContentView(browser);
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WebSettings settings = browser.getSettings();
        settings.setUserAgentString(settings.getUserAgentString() + " PadHome/1.3");
        // HA marks /local/index.html cacheable for 31 days, including changed dashboards.
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        settings.setTextZoom(100);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setGeolocationEnabled(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        CookieManager.getInstance().setAcceptThirdPartyCookies(browser, false);
        browser.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !allowed(request);
            }

            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                // Let Chromium handle OPTIONS, CORS, range requests and streaming unchanged.
                if (allowed(request)) return null;
                return new WebResourceResponse("text/plain", "UTF-8", 403, "Forbidden", null,
                        new ByteArrayInputStream(new byte[0]));
            }

            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (!request.isForMainFrame()) return;
                Button retry = new Button(PanelActivity.this);
                retry.setText("无法连接家庭面板，点击重试");
                retry.setOnClickListener(v -> {
                    ((ViewGroup) retry.getParent()).removeView(retry);
                    browser.loadUrl(HOME);
                });
                addContentView(retry, new ViewGroup.LayoutParams(-1, -1));
            }
        });
        browser.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest request) {
                if (pending != null || !local(request.getOrigin()) || !onPanel() ||
                        !Arrays.asList(request.getResources()).contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) {
                    request.deny();
                    return;
                }
                pending = request;
                if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                    completeMic(true);
                } else {
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
                }
            }

            @Override public void onPermissionRequestCanceled(PermissionRequest request) {
                if (pending == request) pending = null;
            }

            @Override public void onShowCustomView(View view, CustomViewCallback cb) {
                if (fullscreen != null || !onPanel()) {
                    cb.onCustomViewHidden();
                    return;
                }
                fullscreen = view;
                callback = cb;
                addContentView(view, new ViewGroup.LayoutParams(-1, -1));
            }

            @Override public void onHideCustomView() { closeFullscreen(); }
        });
        browser.loadUrl(HOME);
    }

    private void completeMic(boolean allowed) {
        PermissionRequest request = pending;
        pending = null;
        if (request == null) return;
        if (allowed && onPanel() && local(request.getOrigin())) {
            request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else request.deny();
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == 1) completeMic(results.length == 1 && results[0] == PackageManager.PERMISSION_GRANTED);
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (!focused) return;
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            android.view.WindowInsetsController bars = getWindow().getInsetsController();
            bars.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            bars.hide(android.view.WindowInsets.Type.systemBars());
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);
        }
    }

    private void closeFullscreen() {
        if (fullscreen == null) return;
        ((ViewGroup) fullscreen.getParent()).removeView(fullscreen);
        fullscreen = null;
        WebChromeClient.CustomViewCallback cb = callback;
        callback = null;
        cb.onCustomViewHidden();
    }

    // HA embeds the panel in a same-origin frame inside its shadow DOM.
    private static final String CLOSE_OVERLAY =
            "(function closeOverlay(w){" +
            "  const d=w.document, dialog=d.querySelector('dialog[open]');" +
            "  if(dialog){dialog.close();return true;}" +
            "  const bubble=d.getElementById('isleBubble');" +
            "  if(bubble?.open && typeof bubble.close==='function'){bubble.close();return true;}" +
            "  for(let i=0;i<w.frames.length;i++){" +
            "    try{if(closeOverlay(w.frames[i]))return true;}catch(e){}" +
            "  }return false;" +
            "})(window)";

    @Override public void onBackPressed() {
        if (!onPanel()) {
            moveTaskToBack(true);
            return;
        }
        browser.evaluateJavascript(CLOSE_OVERLAY, handled -> {
            if (!isDestroyed() && !isFinishing() && !"true".equals(handled)) navigateBack();
        });
    }

    private void navigateBack() {
        if (fullscreen != null) closeFullscreen();
        else if (browser.canGoBack() && !HOME.equals(browser.getUrl())) browser.goBack();
        else moveTaskToBack(true);
    }

    @Override protected void onDestroy() {
        completeMic(false);
        closeFullscreen();
        ((ViewGroup) browser.getParent()).removeView(browser);
        browser.destroy();
        super.onDestroy();
    }
}
