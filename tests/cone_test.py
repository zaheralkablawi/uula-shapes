# Cone (old style: base as two arcs -> must become one ellipse) + cylinder (ellipses) + undo/redo keys. Mocked AI and Office.
#   python3 tests/cone_test.py [ppt|word]
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri(); HOST=sys.argv[1] if len(sys.argv)>1 else 'ppt'
pt=lambda i,x,y,l='':{"id":i,"x":x,"y":y,"label":l,"dot":False,"lx":x,"ly":y-18 if l else y}
REPLY={"points":[pt("P1",150,60,"أ"),pt("P2",62,300),pt("P3",238,302),pt("P4",150,301,"م"),
  pt("C1",360,90),pt("C2",520,92),pt("C3",360,300),pt("C4",520,300)],
 "segments":[{"a":"P1","b":"P2","dashed":False,"arrow":"none"},{"a":"P1","b":"P3","dashed":False,"arrow":"none"},{"a":"P1","b":"P4","dashed":True,"arrow":"none"},{"a":"P4","b":"P3","dashed":True,"arrow":"none"},
  {"a":"C1","b":"C3","dashed":False,"arrow":"none"},{"a":"C2","b":"C4","dashed":False,"arrow":"none"}],
 "circles":[],"ellipses":[{"a":"C1","b":"C2","ry":22,"front":"solid","back":"solid"},{"a":"C3","b":"C4","ry":22,"front":"solid","back":"dashed"}],
 "arcs":[{"x1":62,"y1":300,"xm":150,"ym":276,"x2":238,"y2":302,"dashed":True},{"x1":238,"y1":302,"xm":150,"ym":326,"x2":62,"y2":300,"dashed":False}],
 "polygons":[],"angles":[],"ticks":[],"texts":[]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':760},device_scale_factor=2)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/('mock_ppt.js' if HOST=='ppt' else 'mock_word.js')),content_type='text/javascript'))
    calls=[]
    async def ai(route):
      body=json.loads(route.request.post_data); calls.append(body['messages'][0]['content'][-1]['text'])
      rep=REPLY if len(calls)==1 else dict(REPLY,texts=[{"text":"r = 5","x":150,"y":340}])
      await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(rep,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.wait_for_timeout(300)
    await pg.evaluate("localStorage.setItem('ushp-prov','claude');localStorage.setItem('ushp-key-claude','sk')"); await pg.reload(); await pg.wait_for_timeout(300)
    await pg.set_input_files('#picFile',str(T/'fig.png')); await pg.wait_for_function("window.__ushp.M&&window.__ushp.M.ellipses"); await pg.wait_for_timeout(200)
    mm=await pg.evaluate('window.__ushp.M'); await pg.locator('#pv').screenshot(path=str(T/'out-cone.png'))
    res={'ellipses':mm['ellipses'],'arcs_left':len(mm['arcs'])}
    h=pg.locator('#fig .hp[data-id="P1"]'); bb=await h.bounding_box(); await pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2); await pg.mouse.down(); await pg.mouse.move(bb['x']+40,bb['y'],steps=4); await pg.mouse.up()
    x=lambda: pg.evaluate("window.__ushp.M.points.find(p=>p.id==='P1').x")
    a=await x(); await pg.keyboard.press('Control+z'); u=await x(); await pg.keyboard.press('Control+y'); r=await x(); await pg.keyboard.press('Control+z'); await pg.keyboard.press('Control+Shift+z'); r2=await x()
    await pg.click('#undoBtn'); u2=await x(); await pg.click('#redoBtn'); r3=await x()
    res['undo_redo']=[round(v,1) for v in (a,u,r,r2,u2,r3)]; res['redo_disabled_at_end']=await pg.is_disabled('#redoBtn')
    await pg.keyboard.press('Control+z')
    await pg.fill('#askIn','اكتب نصف القطر 5'); await pg.press('#askIn','Enter'); await pg.wait_for_function("!document.getElementById('askBtn').disabled"); await pg.wait_for_timeout(200)
    res['ask_prompt_ok']=('اكتب نصف القطر 5' in calls[-1]) and ('"ellipses"' in calls[-1]); res['ask_texts']=await pg.evaluate("window.__ushp.M.texts.map(t=>t.text)"); res['ask_msg']=await pg.text_content('#msg')
    await pg.locator('body').screenshot(path=str(T/'out-ask.png'))
    await pg.click('#undoBtn'); res['ask_undo_texts']=await pg.evaluate("window.__ushp.M.texts.length")
    await pg.click('#insert'); await pg.wait_for_timeout(400); res['msg']=await pg.text_content('#msg')
    if HOST=='ppt': res['shapes']=await pg.evaluate("__shapes.filter(s=>!s.deleted&&(s.type=='Arc'||s.type=='Ellipse')).map(s=>({type:s.type,adj:s.adj,rot:s.rotation,w:+s.width.toFixed(1),h:+s.height.toFixed(1),dash:s.lineFormat&&s.lineFormat.dashStyle}))")
    else: (T/'out-cone-word.xml').write_text(await pg.evaluate('__ooxml[0]||""'),encoding='utf8')
    print(json.dumps(res,ensure_ascii=False)); print('errors',errs or 'none'); await b.close()
asyncio.run(main())
