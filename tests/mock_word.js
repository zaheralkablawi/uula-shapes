window.__ooxml=[]; window.__pics=[];
window.Office={onReady(f){setTimeout(()=>f({host:'Word'}),10)},context:{requirements:{isSetSupported:()=>true},document:{}},CoercionType:{XmlSvg:'x',Image:'image'},HostType:{PowerPoint:'PowerPoint',Word:'Word'}};
window.Word={run:async f=>{ const sel={insertOoxml(x){ if(window.__failOoxml) throw new Error('nope'); __ooxml.push(x); },getOoxml(){ return {value:window.__selOoxml||''}; },insertInlinePictureFromBase64(b){ const p={}; __pics.push(b); return p; }};
  await f({document:{getSelection:()=>sel},sync:async()=>{}}); }};
