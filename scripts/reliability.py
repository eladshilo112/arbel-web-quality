from quality import *
from collections import Counter
doc="""<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><title>בדיקה</title><style>body{font:18px Arial;margin:16px}button{font:inherit;color:#111;background:#eee;padding:10px}</style><main><h1>פרויקט לדוגמה</h1><p>100 ₪</p><a href="tel:0000000000">טלפון</a> <a href="https://wa.me/0000000000">הודעה</a><br><button id="contact" aria-expanded="false" aria-controls="panel">פתיחה</button><section id="panel" hidden>מידע לדוגמה</section></main><script>let b=document.querySelector('button'),x=document.querySelector('section');b.onclick=()=>{x.hidden=!x.hidden;b.setAttribute('aria-expanded',String(!x.hidden))}</script></html>"""
cases={
'price':('100 ₪','900 ₪','copy'),'tel':('tel:000','tel:999','links'),'whatsapp':('wa.me/000','wa.me/999','links'),
'dir':('dir="rtl"','dir="ltr"','dir'),'lang':('lang="he"','lang="en"','lang'),
'title':('פרויקט לדוגמה','פרויקט אחר','head'),'structure':('<main>','<main><nav></nav>','structure'),
'hidden-content':('מידע לדוגמה','מידע אחר','content'),'label':('id="contact"','aria-label="wrong" id="contact"','label'),
'handler':('x.hidden=!x.hidden','x.hidden=true','action'),'disabled':('<button id','<button disabled id','reachability'),
'keyboard':('<button id','<button tabindex="-1" id','reachability'),'hidden':('<button id','<button hidden id','reachability'),
'asset':('</main>','<img alt="x" src="/missing.png"></main>','broken'),
'fragment':('</main>','<a href="#lost"></a></main>','fragments'),
'overflow':('</style>','main{width:140vw}</style>','overflow'),
'opacity':('</style>','button{opacity:0}</style>','reachability'),
'panel-overflow':('</style>','section{width:130vw}</style>','openOverflow'),
'font':('font:inherit','font:24px Arial','font'),'padding':('padding:10px','padding:19px','spacing'),
'color':('color:#111','color:#900','colors'),'missing-target':('aria-controls="panel"','','unknown'),
'shift':('padding:10px','padding:10px;position:relative;top:9px','box'),
'error':('</script>',';throw Error("test")</script>','errors')}
def suite(root,out):
 d=output(out);print(d,flush=True);rows=[];meta={'rows':rows,'source':digest(Path(__file__)),'rounds':3}
 try:
  budget()
  with sync_playwright() as pw:
   b=pw.chromium.launch()
   for turn in range(3):
    matched=critical=fp=0
    for i,(name,case) in enumerate([('reference',None),('identical',None),('comment',None),*cases.items()]):
     data=doc
     if case:
      a,c,k=case;assert a in data;data=data.replace(a,c,1)
     if name=='comment':data+='<!-- control -->'
     app=Local(b,root,'index.html',lambda _:data)
     try:
      p=app.go();x=observe(p,'#contact',d,f'{turn}-{i}')
      x.update(errors=app.errors,blocked=app.blocked)
     finally:app.close()
     if not i:
      ref=x
      if any(assess(x,x).values()):raise ValueError('reference failed '+str(assess(x,x)))
      continue
     v=assess(ref,x);got=v['fail']+v['review']+v['unknown']
     if case:
      hit=k in got if k!='unknown' else bool(v['unknown'])
      matched+=int(hit)
      if k not in ['font','spacing','colors','box','unknown'] and (not hit or not v['fail']):critical+=1
     else:
      hit=not got;fp+=int(not hit)
     rows.append(dict(name=f'{turn+1} · {name}',expected=case[2] if case else 'pass',observed=got,fail=[] if hit else ['תוצאה לא צפויה'],review=[],unknown=[],images={'צילום':x['initial']}))
    meta[str(turn)]=dict(matched=matched,total=len(cases),critical_misses=critical,false_positives=fp)
    dump(d/'progress.json',meta)
   b.close()
  n=len(cases)+2
  if any([x['observed'] for x in rows[:n]]!=[x['observed'] for x in rows[j*n:(j+1)*n]] for j in (1,2)):rows.append(dict(name='עקביות',fail=['תוצאה השתנתה'],review=[],unknown=[]))
 except Exception as err:traceback.print_exc();rows.append(dict(name='לא הושלם',fail=[],review=[],unknown=[str(err)[:240]]))
 return report(d,meta)
if __name__=='__main__':
 root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=True)
 if not (root/'index.html').exists():(root/'index.html').write_text(doc,encoding='utf8')
 sys.exit(suite(root,Path(sys.argv[2]).resolve()))
