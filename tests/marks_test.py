# Parallel marks (>>) with ticks on the same side + angle dot marks. Mocked AI and Office.
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri(); HOST=sys.argv[1] if len(sys.argv)>1 else 'ppt'
pt=lambda i,x,y,l,lx,ly:{"id":i,"x":x,"y":y,"label":l,"dot":False,"lx":lx,"ly":ly}
REPLY={"points":[pt("P1",70,68,"ع",52,72),pt("P2",258,68,"س",272,62),pt("P3",298,180,"ص",314,184),pt("P4",110,180,"ل",108,196),
  pt("Q1",420,180,"ب",436,190),pt("Q2",350,40,"أ",348,28),pt("Q3",240,180,"ج",228,192)],
 "segments":[{"a":"P1","b":"P2","dashed":False,"arrow":"none"},{"a":"P2","b":"P3","dashed":False,"arrow":"none"},{"a":"P3","b":"P4","dashed":False,"arrow":"none"},{"a":"P4","b":"P1","dashed":False,"arrow":"none"},{"a":"P4","b":"P2","dashed":False,"arrow":"none"},
  {"a":"Q1","b":"Q2","dashed":False,"arrow":"none"},{"a":"Q2","b":"Q3","dashed":False,"arrow":"none"},{"a":"Q3","b":"Q1","dashed":False,"arrow":"none"}],
 "circles":[],"ellipses":[],"arcs":[],"polygons":[],
 "angles":[{"a":"P4","v":"P2","b":"P1","right":False,"count":0,"dot":False,"text":"١"},{"a":"P2","v":"P4","b":"P3","right":False,"count":0,"dot":False,"text":"٢"},
   {"a":"Q2","v":"Q1","b":"Q3","right":False,"count":0,"dot":True,"text":""}],
 "ticks":[{"a":"P1","b":"P2","count":1},{"a":"P4","b":"P3","count":1},{"a":"Q1","b":"Q2","count":2},{"a":"Q3","b":"Q1","count":1}],
 "parallels":[{"a":"P1","b":"P2","count":2},{"a":"P4","b":"P3","count":2}],"texts":[]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':560},device_scale_factor=2)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/('mock_ppt.js' if HOST=='ppt' else 'mock_word.js')),content_type='text/javascript'))
    async def ai(route): await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(REPLY,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('ushp-prov','claude');localStorage.setItem('ushp-key-claude','sk')"); await pg.reload(); await pg.wait_for_timeout(300)
    await pg.set_input_files('#picFile',str(T/'fig.png')); await pg.wait_for_function("window.__ushp.M"); await pg.wait_for_timeout(300)
    mm=await pg.evaluate('window.__ushp.M'); await pg.locator('#pv').screenshot(path=str(T/'out-marks.png'))
    r={'parallels':len(mm['parallels']),'angle_dot':mm['angles'][2]['dot'],'count0':mm['angles'][0]['count']}
    await pg.click('#insert'); await pg.wait_for_timeout(400); r['msg']=await pg.text_content('#msg')
    if HOST=='ppt':
      from collections import Counter; r['shapes']=dict(Counter(await pg.evaluate("__shapes.filter(s=>!s.deleted).map(s=>s.type)"))); r['tag_has_par']='"parallels"' in await pg.evaluate("__shapes.find(s=>s.type==='Group').tag")
    print(json.dumps(r,ensure_ascii=False)); print('errors',errs or 'none'); await b.close()
asyncio.run(main())
