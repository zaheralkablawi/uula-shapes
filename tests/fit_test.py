# Auto fit: after analysis the whole drawing is inside the box; again after the pane is resized; manual zoom stops it.
import asyncio, json, pathlib, sys
from playwright.async_api import async_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from ui_test import REPLY
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri()
CHK="(()=>{const s=document.getElementById('pvScroll'),f=document.getElementById('fig').getBoundingClientRect();return {fits:f.height<=s.clientHeight+1&&f.width<=s.clientWidth+1,fh:Math.round(f.height),sh:s.clientHeight,fw:Math.round(f.width),sw:s.clientWidth}})()"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':560},device_scale_factor=2)
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/'mock_ppt.js'),content_type='text/javascript'))
    async def ai(route): await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(REPLY,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.evaluate("localStorage.setItem('ushp-prov','claude');localStorage.setItem('ushp-key-claude','sk');sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
    await pg.set_input_files('#picFile',str(T/'fig.png')); await pg.wait_for_function("window.__ushp.M"); await pg.wait_for_timeout(300)
    r={'after_analysis':await pg.evaluate(CHK)}; await pg.screenshot(path=str(T/'out-fit.png'))
    await pg.set_viewport_size({'width':360,'height':430}); await pg.wait_for_timeout(300); r['after_resize_small']=await pg.evaluate(CHK)
    await pg.set_viewport_size({'width':300,'height':900}); await pg.wait_for_timeout(300); r['after_resize_tall']=await pg.evaluate(CHK)
    await pg.click('#zoomIn'); await pg.click('#zoomIn'); await pg.set_viewport_size({'width':300,'height':800}); await pg.wait_for_timeout(300); r['manual_zoom_kept']=not (await pg.evaluate(CHK))['fits']
    await pg.click('#zoomFit'); await pg.wait_for_timeout(100); r['fit_button']=await pg.evaluate(CHK)
    print(json.dumps(r)); await b.close()
asyncio.run(main())
