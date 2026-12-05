# Shaded upright cylinder with dimension lines (the messy reply that broke it) + a cylinder lying down. Mocked AI and Office.
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri(); HOST=sys.argv[1] if len(sys.argv)>1 else 'ppt'
pt=lambda i,x,y,l='':{"id":i,"x":x,"y":y,"label":l,"dot":False,"lx":x,"ly":y}
S=lambda a,b,d=False,ar='none':{"a":a,"b":b,"dashed":d,"arrow":ar}
REPLY={"points":[pt("T1",140,390),pt("T2",330,390),pt("B1",140,480),pt("B2",332,481),pt("D1",130,388),pt("D2",128,482),pt("W1",138,353),pt("W2",330,353),
  pt("H1",70,100),pt("H2",100,55),pt("H3",100,145),pt("H4",260,55),pt("H5",260,145),pt("O1",100,100),pt("O2",270,100)],
 "segments":[S("T1","B1"),S("T2","B2"),S("D1","D2",False,"bars"),S("W1","W2",False,"bars"),S("H2","H4"),S("H3","H5"),S("O1","O2",True)],
 "circles":[],
 "ellipses":[{"a":"T1","b":"T2","ry":30,"front":"solid","back":"solid"},{"a":"B1","b":"B2","ry":28,"front":"none","back":"dashed"},
   {"a":"H2","b":"H3","ry":32,"front":"solid","back":"solid"},{"a":"H4","b":"H5","ry":32,"front":"solid","back":"dashed"}],
 "arcs":[{"x1":141,"y1":486,"xm":236,"ym":515,"x2":331,"y2":486,"dashed":False}],
 "polygons":[{"pts":["T1","T2","B2","B1"],"fill":"#a9a1c4"}],"angles":[],"ticks":[],"parallels":[],
 "texts":[{"text":"28","x":235,"y":340},{"text":"10","x":110,"y":435},{"text":"3","x":92,"y":78},{"text":"11","x":180,"y":115}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':640},device_scale_factor=2)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/('mock_ppt.js' if HOST=='ppt' else 'mock_word.js')),content_type='text/javascript'))
    async def ai(route): await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(REPLY,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('ushp-prov','claude');localStorage.setItem('ushp-key-claude','sk')"); await pg.reload(); await pg.wait_for_timeout(300)
    await pg.set_input_files('#picFile',str(T/'fig.png')); await pg.wait_for_function("window.__ushp.M"); await pg.wait_for_timeout(300)
    mm=await pg.evaluate('window.__ushp.M'); await pg.locator('#pv').screenshot(path=str(T/'out-cyl.png'))
    P={q['id']:q for q in mm['points']}
    r={'ellipses':[(e['a'],e['b'],e['front'],e['back']) for e in mm['ellipses']],'arcs':len(mm['arcs']),'dim10':[s for s in mm['segments'] if s['arrow']=='bars'][0],
       'dim10_vertical':abs(P['D1']['x']-P['D2']['x'])<0.01}
    await pg.click('#insert'); await pg.wait_for_timeout(400); r['msg']=await pg.text_content('#msg')
    if HOST=='ppt':
      from collections import Counter; sh=await pg.evaluate("__shapes.filter(s=>!s.deleted).map(s=>({t:s.type,f:s.fillc,rot:s.rotation}))"); r['shapes']=dict(Counter(s['t'] for s in sh)); r['filled_ellipses']=sum(1 for s in sh if s['t']=='Ellipse' and s['f'])
    else: (T/'out-cyl-word.xml').write_text(await pg.evaluate('__ooxml[0]||""'),encoding='utf8')
    print(json.dumps(r,ensure_ascii=False)); print('errors',errs or 'none'); await b.close()
asyncio.run(main())
