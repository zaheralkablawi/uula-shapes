# UI + analysis + insertion test with a mocked AI reply and mocked Office (no real AI key, no real Office here).
#   python3 tests/ui_test.py [ppt|word]
import asyncio, json, sys, pathlib, base64
from playwright.async_api import async_playwright
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri(); HOST=sys.argv[1] if len(sys.argv)>1 else 'ppt'
REPLY={"points":[{"id":"P1","x":101,"y":62,"label":"A","dot":False,"lx":88,"ly":50},{"id":"P2","x":99,"y":298,"label":"B","dot":False,"lx":84,"ly":316},
 {"id":"P3","x":402,"y":303,"label":"C","dot":False,"lx":418,"ly":314},{"id":"P4","x":600,"y":181,"label":"O","dot":True,"lx":592,"ly":204},
 {"id":"P5","x":668,"y":111,"label":"D","dot":False,"lx":686,"ly":100}],
 "segments":[{"a":"P1","b":"P2","dashed":False,"arrow":"none"},{"a":"P2","b":"P3","dashed":False,"arrow":"none"},{"a":"P3","b":"P1","dashed":False,"arrow":"none"},{"a":"P4","b":"P5","dashed":True,"arrow":"end"}],
 "circles":[{"center":"P4","r":99,"dashed":False}],"arcs":[{"x1":300,"y1":300,"xm":306,"ym":272,"x2":322,"y2":250,"dashed":False}],
 "polygons":[{"pts":["P1","P2","P3"],"fill":"#dbe8ff"}],"angles":[{"a":"P1","v":"P2","b":"P3","right":True,"count":1,"text":""},{"a":"P2","v":"P3","b":"P1","right":False,"count":2,"text":"س"}],
 "ticks":[{"a":"P1","b":"P2","count":1}],"texts":[{"text":"5 سم","x":250,"y":322}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':1050},device_scale_factor=2)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append('console: '+m.text))
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/('mock_ppt.js' if HOST=='ppt' else 'mock_word.js')),content_type='text/javascript'))
    sent={}
    async def ai(route):
      sent['headers']=route.request.headers; sent['body']=json.loads(route.request.post_data)
      await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(REPLY,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.wait_for_timeout(400)
    await pg.screenshot(path=str(T/'out-empty.png'))
    await pg.click('#analyze'); await pg.wait_for_timeout(200); vis=await pg.is_visible('#setModal')
    await pg.screenshot(path=str(T/'out-settings.png'))
    await pg.fill('#keyIn','sk-test'); await pg.click('#setSave')
    await pg.set_input_files('#picFile',str(T/'fig.png')); await pg.wait_for_timeout(300)
    await pg.click('#analyze'); await pg.wait_for_function("!document.getElementById('analyze').disabled"); await pg.wait_for_timeout(200)
    m=await pg.evaluate('JSON.stringify(window.__ushp.M)'); mm=json.loads(m)
    await pg.screenshot(path=str(T/'out-analyzed.png'),full_page=True)
    await pg.click('#ovBtn'); await pg.wait_for_timeout(200); await pg.locator('#pv').screenshot(path=str(T/'out-overlay.png')); await pg.click('#ovBtn')
    # drag point C a little
    h=pg.locator('#fig .hp[data-id="P3"]'); bb=await h.bounding_box(); await pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2); await pg.mouse.down(); await pg.mouse.move(bb['x']+30,bb['y']+10,steps=4); await pg.mouse.up()
    moved=await pg.evaluate("window.__ushp.M.points.find(p=>p.id==='P3').x")
    await pg.click('#undoBtn'); undone=await pg.evaluate("window.__ushp.M.points.find(p=>p.id==='P3').x")
    await pg.click('#boldBtn'); await pg.click('#italBtn'); await pg.select_option('#fontSel','Cambria Math'); await pg.locator('#pv').screenshot(path=str(T/'out-bi.png'))
    await pg.click('#insert'); await pg.wait_for_timeout(500); msg=await pg.text_content('#msg')
    res={'settings_opened_without_key':vis,'msg':msg,'moved_x':round(moved,1),'undo_x':round(undone,1),
      'req_model':sent['body']['model'],'req_has_schema':'format' in sent['body'].get('output_config',{}),'req_browser_hdr':sent['headers'].get('anthropic-dangerous-direct-browser-access'),
      'img_type':sent['body']['messages'][0]['content'][0]['source']['media_type'],
      'cleanup_AB_vertical':mm['points'][0]['x']==mm['points'][1]['x'],'cleanup_BC_horizontal':mm['points'][1]['y']==mm['points'][2]['y'],
      'D_on_circle':round(((mm['points'][4]['x']-mm['points'][3]['x'])**2+(mm['points'][4]['y']-mm['points'][3]['y'])**2)**.5,2)}
    if HOST=='ppt':
      sh=await pg.evaluate("__shapes.filter(s=>!s.deleted).map(s=>({type:s.type,adj:s.adj,text:s.text,rot:s.rotation,l:+s.left?.toFixed?.(1),t:+s.top?.toFixed?.(1),w:+s.width?.toFixed?.(1),h:+s.height?.toFixed?.(1)}))")
      from collections import Counter; res['shapes']=dict(Counter(s['type'] for s in sh)); res['font']=await pg.evaluate("(()=>{const t=__shapes.find(s=>s.type==='Text'); return t.textFrame.textRange.font})()"); res['arcs']=[s['adj'] for s in sh if s['type']=='Arc']
    else:
      x=await pg.evaluate('__ooxml[0]||""'); (T/'out-word.xml').write_text(x,encoding='utf8'); res['ooxml_len']=len(x)
      await pg.evaluate("window.__failOoxml=true"); await pg.click('#insert'); await pg.wait_for_timeout(300); res['fallback_msg']=await pg.text_content('#msg'); res['pics']=await pg.evaluate('__pics.length')
    print(json.dumps(res,ensure_ascii=False,indent=1)); print('errors',errs or 'none'); await b.close()
if __name__=='__main__': asyncio.run(main())
