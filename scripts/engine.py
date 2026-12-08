"""Local, trusted test pages only. No external route is continued."""
import json,hashlib,statistics,subprocess,re,os,shutil,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,unquote
from PIL import Image,ImageChops
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def inventory(d):
 return {str(p.relative_to(d)).replace('\\','/'):digest(p) for p in sorted(d.rglob('*')) if p.is_file() and not p.is_symlink()}
def safe(root,name):
 p=(root/name.lstrip('/')).resolve()
 if not p.is_relative_to(root.resolve()):raise ValueError('outside test root')
 return p
def budget():
 import psutil
 v=psutil.virtual_memory()
 if v.available/v.total<=.12:raise RuntimeError('RAM >=88%: browser deferred')
def cli():
 ex=os.environ.get('CRAFT_CLI') or shutil.which('craft-anything-cli')
 if not ex:raise RuntimeError('Set CRAFT_CLI to a verified local CLI')
 return str(ex)
def compare(a,b,d,key):
 a,b=Path(a).resolve(strict=True),Path(b).resolve(strict=True)
 args=dict(before={'path':str(a)},after={'path':str(b)},tolerance=0)
 ev=json.loads(subprocess.check_output([cli(),'--clean-room','web-pixels-compare','--json',json.dumps(args)],timeout=25))
 r=ev['result']
 if not r['comparable']:raise ValueError('dimensions differ')
 with Image.open(a) as x,Image.open(b) as y:
  diff=ImageChops.difference(x.convert('RGB'),y.convert('RGB'))
  l,m,n=diff.split(); mask=ImageChops.lighter(l,ImageChops.lighter(m,n)).point(lambda v:255 if v else 0)
  count=mask.histogram()[255]
  if ev['params']['before_sha256']!=digest(a) or ev['params']['after_sha256']!=digest(b):raise ValueError('image identity mismatch')
  if count!=r['differing_pixels']:raise ValueError('pixel engines disagree')
  if count:
   view=y.convert('RGB');view.paste((221,31,92),mask=mask);view.save(d/(key+'-diff.png'))
 dump(d/(key+'-craft.json'),ev)
 return count
class Local:
 def __init__(self,browser,root,entry,transform=None):
  self.root=root;self.entry=entry;self.transform=transform;self.blocked=[];self.errors=[];self.calls=[]
  self.ctx=browser.new_context(service_workers='block',locale='he-IL',timezone_id='Asia/Jerusalem',reduced_motion='reduce')
  self.ctx.route('**/*',self.route)
  self.ctx.route_web_socket('**/*',lambda ws:ws.close())
  self.p=self.ctx.new_page();self.p.set_default_timeout(4000)
  self.p.on('pageerror',lambda err:self.errors.append(str(err)[:160]))
 def route(self,r):
  q=r.request;u=urlsplit(q.url)
  if u.netloc!='qa.invalid' or u.scheme!='https':
   self.blocked.append(u.hostname or 'unknown');return r.abort()
  if q.method!='GET':
   self.blocked.append(q.method);return r.abort()
  name=unquote(u.path)
  if name=='/he':name=self.entry
  if name=='/favicon.ico':return r.fulfill(status=204)
  path=safe(self.root,name)
  if not path.is_file():
   self.errors.append('missing '+name[:100]);return r.fulfill(status=404,body='')
  if name==self.entry and self.transform:return r.fulfill(content_type='text/html; charset=utf-8',body=self.transform(path.read_text(encoding='utf-8-sig')))
  return r.fulfill(path=str(path),headers={'Content-Type':'text/html; charset=utf-8'} if path.suffix=='.html' else {})
 def go(self,w=390,h=844,query=''):
  p=self.p;p.set_viewport_size({'width':w,'height':h})
  p.goto('https://qa.invalid/he'+query,wait_until='load',timeout=15000)
  p.evaluate('document.fonts.ready')
  return p
 def close(self):self.ctx.close()
DOM="""sel=>{let el=document.querySelector(sel),q=s=>[...document.querySelectorAll(s)],s=el&&getComputedStyle(el),r=el&&el.getBoundingClientRect();
return {dir:getComputedStyle(document.documentElement).direction,lang:document.documentElement.lang,
overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),
head:q('h1,h2,h3').map(e=>e.innerText),structure:q('main,header,footer,nav,form,button').map(e=>e.tagName),
copy:document.body.innerText.replace(/\\s+/g,' ').trim(),links:q('a').map(a=>a.getAttribute('href')),
broken:q('img').filter(i=>!i.naturalWidth).map(i=>i.getAttribute('src')),alt:q('img:not([alt])').length,
label:el&&(el.getAttribute('aria-label')||el.innerText),font:s&&[s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight],
colors:s&&[s.color,s.backgroundColor],spacing:s&&[s.padding,s.margin,s.gap],
box:r&&[r.x,r.y,r.width,r.height].map(x=>Math.round(x*10)/10),
reachable:!!(r&&r.width&&r.height&&r.left>=-0.1&&r.right<=innerWidth+.1&&!el.disabled&&s.visibility!='hidden'&&s.opacity!='0'),
keyboard:!!el&&el.tabIndex>=0,fragments:q('a[href^="#"]').filter(a=>a.hash&&!document.getElementById(decodeURIComponent(a.hash.slice(1)))).length}}"""
def widths(p):
 css=p.evaluate("""()=>{let a=[];function scan(rs){for(const r of rs){if(r.media)a.push(r.media.mediaText);if(r.cssRules)scan(r.cssRules)}}for(const s of document.styleSheets) scan(s.cssRules);return a.join(' ')}""")
 values={375,390,768,1440}
 for n,unit in re.findall(r'(\d+(?:\.\d+)?)(px|rem|em)\b',css):
  k=round(float(n)*(1 if unit=='px' else 16))
  values.update(x for x in [k-1,k,k+1] if 320<=x<=1920)
 return values
def observe(p,sel,folder,key,interaction=True):
 p.evaluate("()=>{for(let i of document.images)i.loading='eager'}")
 p.wait_for_function('Array.from(document.images).every(i=>i.complete)',timeout=6000)
 data=p.evaluate(DOM,sel)
 data['initial']=key+'.png';p.screenshot(path=folder/data['initial'],animations='disabled',caret='hide')
 if not interaction:return data
 e=p.locator(sel)
 if e.count()!=1 or not data['reachable']:data['action']='missing';return data
 target=e.get_attribute('aria-controls')
 if not target or len(target.split())!=1:data['action']='unknown';return data
 panel=p.locator('[id='+json.dumps(target)+']')
 if panel.count()!=1 or panel.is_visible() or e.get_attribute('aria-expanded')!='false':data['action']='unknown';return data
 def check(on):
  panel.wait_for(state='visible' if on else 'hidden',timeout=1600)
  p.wait_for_function("([s,v])=>document.querySelector(s)?.getAttribute('aria-expanded')===v",arg=[sel,str(on).lower()],timeout=1600)
 try:
  e.click(timeout=1600);check(True)
  data['content']=panel.inner_text()
  data['opened']=key+'-open.png';p.screenshot(path=folder/data['opened'],animations='disabled')
  data['openOverflow']=p.evaluate('Math.max(0,document.documentElement.scrollWidth-innerWidth)')
  e.click(timeout=1600);check(False)
  e.evaluate('e=>e.blur()')
  for _ in range(60):
   p.keyboard.press('Tab')
   if e.evaluate('e=>e===document.activeElement'):break
  else:data['action']='unknown';return data
  p.keyboard.press('Enter');check(True)
  if panel.inner_text()!=data['content']:data['action']='inconsistent';return data
  p.keyboard.press('Space');check(False);data['action']='ok'
 except Exception as exc:data['action']='failed';data['reason']=str(exc)[:140]
 return data
def assess(ref,x):
 fail=[];review=[];unknown=[]
 for k in ('dir','lang','head','structure','copy','links','label','content'):
  if ref.get(k)!=x.get(k):fail.append(k)
 for k in ('font','colors','spacing','box'):
  if ref.get(k)!=x.get(k):review.append(k)
 for k in ('overflow','openOverflow','broken','alt','fragments','errors','blocked'):
  if x.get(k):fail.append(k)
 if not x['keyboard'] or not x['reachable']:fail.append('reachability')
 if x.get('action')=='unknown':unknown.append('action')
 elif x.get('action')!='ok':fail.append('action')
 if x.get('action')=='unknown' and 'content' in fail:fail.remove('content')
 return dict(fail=fail,review=review,unknown=unknown)
