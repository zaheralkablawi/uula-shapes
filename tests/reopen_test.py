# Reopen a drawing this tool inserted (no AI call), change the line width, update. Also ✏️ without the original picture.
#   python3 tests/reopen_test.py [ppt|word]
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from ui_test import REPLY
T=pathlib.Path(__file__).parent; APP=(T.parent/'build'/'app.html').as_uri(); HOST=sys.argv[1] if len(sys.argv)>1 else 'ppt'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg=await b.new_page(viewport={'width':360,'height':760},device_scale_factor=2)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/office.js',lambda r:r.fulfill(path=str(T/('mock_ppt.js' if HOST=='ppt' else 'mock_word.js')),content_type='text/javascript'))
    calls=[]
    async def ai(route):
      calls.append(json.loads(route.request.post_data)); rep=dict(REPLY,texts=[{"text":"تعديل","x":250,"y":340}])
      await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"content":[{"type":"text","text":json.dumps(rep,ensure_ascii=False)}],"stop_reason":"end_turn"}))
    await pg.route('https://api.anthropic.com/v1/messages',ai)
    await pg.goto(APP); await pg.evaluate("localStorage.clear();sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
    # a drawing made earlier (its saved JSON), now selected in the slide / document
    saved=json.dumps({"v":1,"m":REPLY,"st":{"line":"#1f71de","w":1.5,"fs":16,"size":8}},ensure_ascii=False)
    if HOST=='ppt':
      await pg.evaluate("""s=>{ window.__selShapes=[{id:'77',left:100,top:50,width:200,height:150,tags:{getItemOrNullObject:()=>({value:s,isNullObject:false,load(){}})}}]; }""",saved)
    else:
      await pg.evaluate("""s=>{ const e=s.replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); window.__selOoxml='<w:document><wp:docPr id="5" name="UULA Shapes" descr="'+e+'"/></w:document>'; }""",saved)
    await pg.click('#analyze'); await pg.wait_for_timeout(300)
    r={'ai_calls_on_open':len(calls),'settings_opened':await pg.is_visible('#setModal'),'msg':await pg.text_content('#msg'),'btn':await pg.text_content('#insTxt'),
       'line':await pg.evaluate('window.__ushp.ST.line'),'points':await pg.evaluate('window.__ushp.M.points.length')}
    await pg.select_option('#wSel','3'); await pg.click('#insert'); await pg.wait_for_timeout(400); r['update_msg']=await pg.text_content('#msg')
    if HOST=='ppt': r['new_line_w']=await pg.evaluate("[...new Set(__shapes.filter(s=>s.type==='Line').map(s=>s.lineFormat.weight))]"); r['new_tag_w']=json.loads(await pg.evaluate("__shapes.find(s=>s.type==='Group').tag"))['st']['w']
    else: r['ooxml_w3']='w="38100"' in (await pg.evaluate('__ooxml[0]||""'))
    # ✏️ without the original picture (needs a key)
    await pg.evaluate("localStorage.setItem('ushp-prov','claude');localStorage.setItem('ushp-key-claude','sk')")
    await pg.fill('#askIn','أضف كلمة'); await pg.press('#askIn','Enter'); await pg.wait_for_function("!document.getElementById('askBtn').disabled"); await pg.wait_for_timeout(200)
    r['ask_calls']=len(calls); r['ask_has_image']=bool(calls and calls[-1]['messages'][0]['content'][0].get('source',{}).get('data')); r['ask_texts']=await pg.evaluate("window.__ushp.M.texts.map(t=>t.text)")
    await pg.locator('#pv').screenshot(path=str(T/'out-reopen.png'))
    print(json.dumps(r,ensure_ascii=False)); print('errors',errs or 'none'); await b.close()
asyncio.run(main())
