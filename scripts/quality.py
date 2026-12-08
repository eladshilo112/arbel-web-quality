import argparse,datetime,tempfile,html,sys,traceback,os
from engine import *
from playwright.sync_api import sync_playwright
def output(base):
 base.mkdir(parents=True,exist_ok=True)
 return Path(tempfile.mkdtemp(dir=base,prefix=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-')))
def verdict(rows):
 if not rows or any(r['unknown'] for r in rows):return 2
 if any(r['fail'] for r in rows):return 1
 return 3 if any(r['review'] for r in rows) else 0

def audit_run(d):
 sums=load(d/'hashes.json')
 if not isinstance(sums,dict) or not {'report.html','run.json'}<=sums.keys():raise ValueError('missing manifest entries')
 if any(p.is_symlink() for p in d.rglob('*')):raise ValueError('linked evidence')
 actual=inventory(d)
 actual.pop('hashes.json',None)
 if actual!=sums:raise ValueError('incomplete or changed evidence')
 meta=load(d/'run.json')
 rows=meta['rows']
 if not isinstance(rows,list) or any(not isinstance(r.get(k),list) for r in rows for k in ('unknown','fail','review')):raise ValueError('invalid findings')
 if verdict(rows)!=meta['code']:raise ValueError('verdict contradicts findings')
 for r in rows:
  for name in r.get('images',{}).values():
   if name not in sums or Path(name).name!=name or not name.endswith('.png'):raise ValueError('missing image evidence')
 if meta.get('command') in ('baseline','check','retest') and meta['code']!=2:
  captures=meta['captures']
  if len(captures)!=len(rows) or not {'375','390','768','1440'}<=captures.keys():raise ValueError('incomplete viewport coverage')
  for w,x in captures.items():
   if x['initial'] not in sums or (x.get('action')=='ok' and x.get('opened') not in sums):raise ValueError('incomplete state evidence')
   if meta['command']!='baseline' and w+'-initial-craft.json' not in sums:raise ValueError('missing pixel comparison')
 return meta

def report(d,meta):
 rows=meta['rows']
 code=verdict(rows)
 meta['code']=code
 dump(d/'run.json',meta)
 e=html.escape
 title=['עבר בתחום שנבדק','נדרש תיקון','חסרות ראיות','נדרשת בחינה חזותית'][code]
 body=['<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><title>איכות האתר</title><style>body{max-width:1000px;margin:3vh auto;padding:18px;background:#f1f5f7;color:#142d46;font:21px David,Arial}article,header{background:white;padding:18px;margin:12px 0;border-inline-start:5px solid #197260;border-radius:8px}article.bad{border-color:#aa3820}article.warn{border-color:#bd8100}summary,button{cursor:pointer}a{color:#075887}img{width:100%;height:auto}figure{margin:5px;flex:1;min-width:0}aside{display:flex;flex-wrap:wrap}bdi{overflow-wrap:anywhere}button{padding:10px 16px;font:inherit}</style><header><h1>בדיקת איכות האתר</h1><h2>'+title+'</h2><p>מספר בדיקות '+str(len(rows))+' · <a href="run.json">נתונים וראיות</a></p><button onclick="for(let a of document.querySelectorAll(\'.good\'))a.hidden=!a.hidden">הסתרה והצגה של בדיקות שעברו</button></header>']
 for r in rows:
  cls='bad' if r['fail'] else 'warn' if r['unknown'] or r['review'] else 'good'
  body.append('<article class="'+cls+'"><bdi>'+e(str(r['name']))+'</bdi>')
  if cls=='good':body.append(' · עבר')
  for k,t in [('fail','חוסם מסירה'),('unknown','לא אומת'),('review','לבחינה')]:
   if r[k]:body.append('<p>'+t+' · <bdi>'+e(', '.join(map(str,r[k])))+'</bdi></p>')
  if r.get('images'):
   body.append('<details><summary>צילומי הבדיקה ומפת ההבדלים</summary><aside>')
   for label,name in r['images'].items():
    body.append(f'<figure><figcaption>{e(label)}</figcaption><a href="{e(name)}"><img loading="lazy" alt="{e(label)}" src="{e(name)}"></a></figure>')
   body.append('</aside></details>')
  body.append('</article>')
 (d/'report.html').write_text(''.join(body)+'</html>',encoding='utf8')
 sums=inventory(d);sums.pop('hashes.json',None);dump(d/'hashes.json',sums)
 audit_run(d)
 return code
def capture(b,root,entry,sel,ws,d,prefix):
 app=Local(b,root,entry)
 try:
  app.go();ws=sorted(set(ws)|widths(app.p))
  results={}
  for w in ws:
   p=app.go(w,{375:812,768:1024,1440:900}.get(w,820))
   x=observe(p,sel,d,prefix+str(w));x.update(errors=list(app.errors),blocked=list(app.blocked))
   results[str(w)]=x;app.errors.clear();app.blocked.clear()
  return results
 finally:app.close()
def execute(args):
 if args.command=='report':
  m=audit_run(args.run.resolve());print(args.run/'report.html');return m['code']
 root=args.root.resolve(strict=True)
 if not root.is_dir() or not safe(root,args.entry).is_file():raise ValueError('Supply dedicated local web export root and entry')
 if args.out.resolve().is_relative_to(root):raise ValueError('Reports must be outside input')
 if any(p.is_symlink() for p in root.rglob('*')):raise ValueError('Use an export without symbolic links')
 if args.command=='inspect':
  print(json.dumps(dict(files=len(inventory(root)),cli=cli(),entry=args.entry,selector=args.selector)));return 0
 d=output(args.out.resolve());print(d,flush=True)
 meta=dict(command=args.command,root=str(root),entry=args.entry,selector=args.selector,inputs=inventory(root),rows=[],attempt=0,engine=digest(Path(__file__).with_name('engine.py')),runner=digest(Path(__file__)))
 try:
  if args.command=='retest':
   old=audit_run(args.previous.resolve())
   if old['command'] not in ['check','retest'] or old['attempt']>=2:raise ValueError('Two retries exhausted or invalid predecessor')
   if (old['selector'],old['entry'],old['baseline'])!=(args.selector,args.entry,str(args.baseline.resolve())):raise ValueError('Retest contract mismatch')
   meta.update(previous=str(args.previous.resolve()),attempt=old['attempt']+1)
  ws=[]
  if args.command!='baseline':
   base=args.baseline.resolve();ref=audit_run(base)
   if ref['command']!='baseline' or ref['code']!=0 or any(ref[k]!=meta[k] for k in ['selector','engine','runner']):raise ValueError('Invalid baseline or engine mismatch')
   ws=list(map(int,ref['captures']));meta['baseline']=str(base);meta['baseline_hash']=digest(base/'hashes.json')
   if args.command=='retest' and old.get('baseline_hash')!=meta['baseline_hash']:raise ValueError('Baseline changed between attempts')
  budget()
  with sync_playwright() as pw:
   b=pw.chromium.launch()
   try:
    meta['browser']=b.version
    if ws and ref['browser']!=b.version:raise ValueError('Browser changed')
    cap=capture(b,root,args.entry,args.selector,ws,d,'candidate-')
    meta['captures']=cap
    if ws and set(cap)!=set(ref['captures']):
     rr=Path(ref['root'])
     if inventory(rr)!=ref['inputs']:raise ValueError('Need unchanged reference for new widths')
     extra=capture(b,rr,ref['entry'],args.selector,list(map(int,cap)),d,'extra-')
    for w,x in cap.items():
     isextra=bool(ws and w not in ref['captures'])
     original=(extra[w] if isextra else ref['captures'][w]) if ws else x
     row=dict(name=w+' px',images={'תוצאה':x['initial']},**assess(original,x))
     if isextra:
      v=assess(original,original)
      if any(v.values()):row['unknown'].append('invalid additional baseline')
     if ws:
      for state,caption in [('initial','לפני פתיחה'),('opened','אחרי פתיחה')]:
       if state not in original or state not in x:continue
       orig=(d if isextra else base)/original[state]
       copy=d/('ref-'+w+state+'.png');shutil.copyfile(orig,copy)
       key=w+'-'+state;count=compare(copy,d/x[state],d,key)
       row[state+'_pixels']=count
       row['images']['מקור '+caption]=copy.name
       if state=='opened':row['images']['תוצאה '+caption]=x[state]
       if count:row['review'].append(caption+' '+str(count));row['images']['הבדל '+caption]=key+'-diff.png'
     meta['rows'].append(row);dump(d/'progress.json',meta)
   finally:b.close()
  if inventory(root)!=meta['inputs']:raise ValueError('Inputs changed mid-run')
 except Exception as err:
  meta['rows'].append(dict(name='בדיקה חלקית',fail=[],review=[],unknown=[str(err)[:280]]));traceback.print_exc()
 return report(d,meta)
if __name__=='__main__':
 c=argparse.ArgumentParser();s=c.add_subparsers(dest='command',required=True)
 for k in ['inspect','baseline','check','retest','report']:
  p=s.add_parser(k)
  if k=='report':p.add_argument('run',type=Path);continue
  p.add_argument('root',type=Path);p.add_argument('--entry',default='index.html');p.add_argument('--selector',default='#contact');p.add_argument('--out',type=Path,default=Path.cwd()/'qa-runs')
  if k in ['check','retest']:p.add_argument('--baseline',required=True,type=Path)
  if k=='retest':p.add_argument('--previous',required=True,type=Path)
 try:sys.exit(execute(c.parse_args()))
 except Exception as err:print(err,file=sys.stderr);sys.exit(2)
