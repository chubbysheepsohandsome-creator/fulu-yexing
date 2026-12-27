# End-of-battle finale: when the last enemy falls (or ❤ hits 0) the result card does not pop at once. For ~FIN_L s of real
# time (whatever 1×/2×/3× is set) the battle runs at FIN_SIM×, a win draws a gold ring from the last kill + a warm wash
# + a "守住了" banner with this battle's stars, a loss darkens the map + "失守"; then the result card opens and the stars
# are saved exactly as before. During it: rail cards, pause, ★ pill and map deploys do nothing, no live save is written;
# a real tap on the map after 0.35 s skips straight to the result (earlier taps do nothing); hiding the page ends it at
# once; a synchronous update() loop (bot) reaches G.over; drawing consumes no Math.random; banner inside the map and
# below the HUD; < 260 main-canvas 2D calls per frame. 3 phone sizes + tablet, real touch. RESULT 0 failures.
import asyncio,os,time
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('rot',390,844),('tab',1024,768)]
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
SETUP="""(sid=>{const S=__TD.SV;S.sand=99999;S.tut=1;S.autoLay=false;S.auto=false;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:20,pot:0};
 for(let i=0;i<sid;i++)S.stars[i]=S.stars[i]||1;S.stars[sid]=0;
 S.squad=['yan','qing','shuo','xuan','ling','shan','shuang','ziwei'].filter(id=>__TD.HC[id]);document.getElementById('res').classList.add('hide');__TD.startStage(sid);const G=__TD.G;G.dp=99;
 let n=0;for(const id of ['shuo','shan','yan']){let ok=false;for(let r=0;r<G.map.length&&!ok;r++)for(let c=0;c<G.map[0].length&&!ok;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]<1e8&&G.dist[r][c]>3){__TD.deploy(id,c,r);ok=true;n++}}
 G.units.forEach(u=>u.uw=0);G.t=30;return n})"""
# leave one 1-HP enemy in the middle of the path and kill it -> win finale
KILL="""(lk=>{const G=__TD.G;G.q.forEach(w=>w.left=0);G.en.length=0;G.leak=lk;__TD.spawnE('imp',0);const e=G.en[0];
 let p=null,bd=-1;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const d=G.dist[r][c];if(d<1e8&&d>bd&&d<8){bd=d;p=[c,r]}}e.x=p[0]+.5;e.y=p[1]+.5;e.hp=1;
 __TD.hurt(e,999,G.units[0]);__TD.update(.001);return [e.x,e.y]})"""
CALLS="""(()=>{const c=document.querySelector('canvas');const x=c.getContext('2d');let n=0;const P=CanvasRenderingContext2D.prototype,orig={};
 for(const k of Object.getOwnPropertyNames(P)){const d=Object.getOwnPropertyDescriptor(P,k);if(typeof d.value==='function'&&k!=='constructor'){orig[k]=d.value;x[k]=function(){n++;return orig[k].apply(this,arguments)}}}
 return new Promise(res=>{requestAnimationFrame(()=>{n=0;requestAnimationFrame(()=>{const v=n;for(const k in orig)delete x[k];res(v)})})})})()"""
BANNER="""(()=>{const M=__TD.map,G=__TD.G,C=G.map[0].length,R=G.map.length,mw=C*M.T,mh=R*M.T,F=__TD.fin,fs=Math.max(26,Math.min(60,Math.min(mw,mh)*.16)),bw=fs*(F.win?4.6:3.6),bh=fs*(F.win?1.95:1.5);
 const cx=M.OX+mw/2,cy=M.OY+mh/2,a=__TD.toClient(cx-bw/2,cy-bh/2),b=__TD.toClient(cx+bw/2,cy+bh/2),m1=__TD.toClient(M.OX,M.OY),m2=__TD.toClient(M.OX+mw,M.OY+mh);
 const q={l:Math.min(a[0],b[0]),r:Math.max(a[0],b[0]),t:Math.min(a[1],b[1]),b:Math.max(a[1],b[1])},m={l:Math.min(m1[0],m2[0]),r:Math.max(m1[0],m2[0]),t:Math.min(m1[1],m2[1]),b:Math.max(m1[1],m2[1])};
 const hud=[...document.querySelectorAll('#hud .pill,#hud button')].filter(e=>e.offsetWidth).map(e=>e.getBoundingClientRect());
 const ov=hud.some(h=>Math.min(q.r,h.right)>Math.max(q.l,h.left)&&Math.min(q.b,h.bottom)>Math.max(q.t,h.top));
 return {inMap:q.l>=m.l-1&&q.r<=m.r+1&&q.t>=m.t-1&&q.b<=m.b+1,ov,q,m}})()"""
def ctr(sel):return f"(()=>{{const R=document.querySelector('{sel}').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]}})()"
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1000)
  FL=await pg.evaluate("__TD.FIN_L")
  # ---- win, 3x speed: finale lasts FIN_L real seconds, result after it
  n=await pg.evaluate(SETUP,3);chk(n>=2,f'{name}: setup deployed {n}')
  await pg.evaluate("(()=>{__TD.G.speed=3;localStorage.removeItem('fltd_live')})()")
  pos=await pg.evaluate(KILL,0);t0=time.time()
  f=await pg.evaluate("__TD.fin");st=await pg.evaluate("[__TD.G.over,document.getElementById('res').classList.contains('hide'),__TD.SV.stars[3]||0]")
  chk(f and f['win'] and f['n']==3,f'{name}: last kill starts a win finale with 3 stars {f}')
  chk(st==[False,True,0],f'{name}: result card not shown yet and stars not saved yet {st}')
  chk(f and abs(f['x']-pos[0])<.6 and abs(f['y']-pos[1])<.6,f'{name}: gold ring starts at the last kill {f} {pos}')
  await pg.wait_for_timeout(500)
  # inputs do nothing during the finale
  await pg.touchscreen.tap(*(await pg.evaluate(ctr('.dc[data-id=xuan]'))));await pg.wait_for_timeout(150)
  r=await pg.evaluate("[!!__TD.G.pick,!!__TD.G.drag,__TD.G.units.some(u=>u.id==='xuan')]");chk(r==[False,False,False],f'{name}: rail card does nothing during finale {r}')
  await pg.touchscreen.tap(*(await pg.evaluate(ctr('#bPause'))));await pg.wait_for_timeout(150)
  r=await pg.evaluate("[__TD.G.paused,document.getElementById('pm').classList.contains('hide')]");chk(r==[False,True],f'{name}: pause does nothing during finale {r}')
  r=await pg.evaluate("localStorage.getItem('fltd_live')");chk(r is None,f'{name}: no live save during finale')
  bn=await pg.evaluate(BANNER);chk(bn['inMap'] and not bn['ov'],f'{name}: win banner inside the map and off the HUD {bn}')
  c=await pg.evaluate(CALLS);chk(c<260,f'{name}: finale frame {c} main-canvas calls')
  await pg.screenshot(path=f'/tmp/tdfin_{name}_win.png')
  # Math.random untouched by drawing
  r=await pg.evaluate("(()=>{let k=0;const o=Math.random;Math.random=()=>{k++;return o()};const G=__TD.G;G.paused=true;return new Promise(res=>setTimeout(()=>{Math.random=o;G.paused=false;res(k)},300))})()")
  chk(r==0,f'{name}: finale drawing consumed Math.random {r}x')
  await pg.wait_for_function("__TD.G.over",timeout=4000);dt=time.time()-t0
  chk(FL-.5<=dt<=FL+1.2,f'{name}: finale lasts ~{FL}s real time at 3x ({dt:.2f}s)')
  await pg.wait_for_timeout(500)
  st=await pg.evaluate("[!document.getElementById('res').classList.contains('hide'),__TD.SV.stars[3]||0,__TD.fin===null||__TD.G.over]")
  chk(st[0] and st[1]==3,f'{name}: result card + 3 stars saved after the finale {st}')
  await pg.screenshot(path=f'/tmp/tdfin_{name}_res.png')
  # ---- skip: early tap ignored, tap after 0.35 s ends it
  await pg.evaluate(SETUP,4);await pg.evaluate(KILL,1)
  mc=await pg.evaluate("__TD.toClient(__TD.map.OX+3,__TD.map.OY+3)")
  await pg.touchscreen.tap(*mc);await pg.wait_for_timeout(60)
  r=await pg.evaluate("__TD.G.over");chk(not r,f'{name}: tap in the first 0.35 s does not skip')
  await pg.wait_for_function("__TD.fin&&__TD.fin.t>=.4",timeout=3000)
  await pg.touchscreen.tap(*mc);await pg.wait_for_timeout(150)
  r=await pg.evaluate("[__TD.G.over,!document.getElementById('res').classList.contains('hide'),__TD.SV.stars[4]||0]")
  chk(r==[True,True,2],f'{name}: real tap skips to the result (1 leak -> 2 stars) {r}')
  # ---- loss finale
  await pg.evaluate(SETUP,5)
  await pg.evaluate("(()=>{const G=__TD.G;G.leakX=G.exits[0][0]+.5;G.leakY=G.exits[0][1]+.5;G.life=0;G.leak=10;__TD.update(.001)})()")
  f=await pg.evaluate("__TD.fin");chk(f and not f['win'],f'{name}: ❤ 0 starts a loss finale {f}')
  await pg.wait_for_timeout(600);bn=await pg.evaluate(BANNER);chk(bn['inMap'] and not bn['ov'],f'{name}: loss banner inside the map {bn}')
  await pg.screenshot(path=f'/tmp/tdfin_{name}_lose.png')
  await pg.wait_for_function("__TD.G.over",timeout=4000);await pg.wait_for_timeout(300)
  r=await pg.evaluate("[!document.getElementById('res').classList.contains('hide'),__TD.SV.stars[5]||0]");chk(r==[True,0],f'{name}: defeat result after the finale, no stars {r}')
  # ---- hidden page ends the finale at once
  await pg.evaluate(SETUP,6);await pg.evaluate(KILL,0)
  r=await pg.evaluate("(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));const v=[__TD.G.over,__TD.SV.stars[6]||0,__TD.G.paused];delete document.hidden;return v})()")
  chk(r[0] and r[1]==3,f'{name}: hiding the page ends the finale and saves the stars {r}')
  # ---- synchronous loop (bot) reaches G.over
  await pg.evaluate(SETUP,7);await pg.evaluate(KILL,0)
  r=await pg.evaluate("(()=>{let i=0;for(;i<200&&!__TD.G.over;i++)__TD.update(.05);return i})()")
  chk(r<60,f'{name}: update() loop reaches G.over after the finale ({r} steps)')
  chk(not errs,f'{name}: pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
