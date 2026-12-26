from playwright.sync_api import sync_playwright
pw=sync_playwright().start()
b=pw.chromium.connect_over_cdp('http://127.0.0.1:63410')
t=next(t for t in b.contexts[0].pages if '/tablet-home/' in t.url)
if __name__=='__main__':
 print(t.evaluate('''async()=>{const h=document.querySelector('home-assistant').hass; const ds=await h.callWS({type:'config/device_registry/list'});return [h.connected,h.config.time_zone,Boolean(h.config.latitude&&h.config.longitude), h.config.country,ds.filter(d=>/camera|摄像/i.test(d.model+' '+d.name)).map(d=>[d.model,d.model_id]),Object.keys(h.states).filter(k=>/^(camera|weather|sun|scene|script)\\./.test(k)),document.fullscreenEnabled]}'''));pw.stop()
