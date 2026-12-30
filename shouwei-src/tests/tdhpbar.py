# Enemy HP bars: full-HP normal enemies draw no bar (less clutter); damaged enemies show a framed bar whose colour
# brightens as HP drops; a pale trail marks HP just lost and slides down after a short delay (heals snap it up);
# bosses always show a wider gold-framed bar with quarter ticks; slowed enemies show a blue drop; frozen enemies
# get an ice shell and an ice-blue bar frame without using ctx.filter (iOS). Bars never consume Math.random.
# Heavy scene stays < 260 main-canvas 2D calls per frame on 3 phone sizes + tablet. Screenshots /tmp/tdhpbar_*.png.
# RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__FILT=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}
 const d=Object.getOwnPropertyDescriptor(P,'filter');if(d&&d.set)Object.defineProperty(P,'filter',{get(){return d.get.call(this)},set(v){if(this.canvas.id==='cv'&&v!=='none')window.__FILT++;d.set.call(this,v)}})})()"""
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;for(const id of ['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'])S.owned[id]=S.owned[id]||{lv:10,pot:0};
 S.squad=['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'].filter(i=>__TD.HC[i]);S.auto=true;__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
 for(const id of S.squad){let done=false;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]>2){G.dp=99;__TD.deploy(id,c,r);done=true}}
 G.speed=1;return G.units.length})()"""
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  await pg.evaluate(SETUP)
  r=await pg.evaluate("""(()=>{const G=__TD.G;G.paused=true;const ops=f=>{const a=__OPS;f();return __OPS-a};
   __TD.spawnE('imp',0);const e=G.en[G.en.length-1];e.hp=e.maxHp=1000;const R=e.T.r*__TD.map.T;
   const full=ops(()=>{__TD.hpBar(e,R);__TD.barFlush()});let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};
   __TD.hurt(e,400);const t0=e.hpT,h0=e.hp;const dmg=ops(()=>{__TD.hpBar(e,R);__TD.barFlush()});__TD.hpTrail(e,.2);const hold=e.hpT;
   for(let i=0;i<30;i++)__TD.hpTrail(e,.05);const slid=e.hpT;const after=ops(()=>{__TD.hpBar(e,R);__TD.barFlush()});Math.random=MR;
   e.hp=Math.min(e.maxHp,e.hp+200);__TD.hpTrail(e,.05);const heal=e.hpT;
   __TD.spawnE('imp',0);const s=G.en[G.en.length-1];s.sp=s.T.sp*.7;const slow=ops(()=>{__TD.hpBar(s,R);__TD.barFlush()});
   const bt=Object.keys(__TD.ET).find(k=>__TD.ET[k].boss);__TD.spawnE(bt,0);const bo=G.en[G.en.length-1];const boss=ops(()=>{__TD.hpBar(bo,__TD.ET[bt].r*__TD.map.T);__TD.barFlush()});
   return {full,dmg,after,t0,h0,hold,slid,hp:e.hp,heal,slow,boss,rc,max:e.maxHp}})()""")
  chk(r['full']==0,f'{name} full-HP normal enemy draws no bar {r}')
  chk(r['dmg']==3 and r['after']==2,f'{name} damaged bar = frame+trail+fill, trail gone after sliding {r}')
  chk(abs(r['t0']-1000)<1 and r['hold']>r['h0']+300,f'{name} trail holds lost HP for a short delay {r}')
  chk(abs(r['slid']-r['h0'])<1,f'{name} trail slides down to HP {r}')
  chk(abs(r['heal']-r['hp'])<1,f'{name} heal snaps trail up {r}')
  chk(r['slow']>=3,f'{name} slowed enemy shows a bar + blue drop at full HP {r}')
  chk(r['boss']>=3,f'{name} boss always shows framed bar {r}')
  chk(r['rc']==1,f'{name} bars do not consume Math.random (only the existing damage-number jitter) {r}')
  # real play: spawn a crowd, freeze some, check filter never used and ops budget
  await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.fx.length=0;G.shots.length=0;G.paused=false;window.__FILT=0;
    const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss);let i=0;window.__SPI=setInterval(()=>{if(i++<22){__TD.spawnE(ty[i%ty.length],i);const e=__TD.G.en[__TD.G.en.length-1];if(i%4==0)e.frz=3;if(i%3==0)e.sp*=.7}},180)})()""")
  await pg.wait_for_timeout(4500)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1650)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length,filt:__FILT,frz:__TD.G.en.filter(e=>e.frz>0).length})")
  opf=o['ops']/max(1,o['n']);print(name,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  chk(o['filt']==0,f'{name} ctx.filter used on main canvas {o}')
  await pg.evaluate("clearInterval(window.__SPI);__TD.G.paused=true");await pg.wait_for_timeout(300)
  await pg.screenshot(path=f'/tmp/tdhpbar_{name}.png')
  # close-up: normal damaged w/ trail, slowed, frozen, boss
  await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.fx.length=0;G.shots.length=0;let P=null;for(let r=0;r<G.map.length&&!P;r++)for(let c=1;c<G.map[0].length-3&&!P;c++)if([0,1,2,3].every(k=>G.dist[r][c+k]<1e8))P=[c+.5,r+.5];
    const bt=Object.keys(__TD.ET).find(k=>__TD.ET[k].boss);const mk=(t,k)=>{__TD.spawnE(t,0);const e=G.en[G.en.length-1];e.x=P[0]+k;e.y=P[1];e.ht=0;return e};
    const a=mk('imp',0);a.hp=a.maxHp*.55;a.hpT=a.maxHp*.85;const b=mk('imp',1);b.hp=b.maxHp*.2;b.hpT=b.hp;b.sp=b.T.sp*.6;const c=mk('imp',2);c.hp=c.maxHp*.7;c.hpT=c.hp;c.frz=2;const d=mk(bt,3.3);d.hp=d.maxHp*.62;d.hpT=d.maxHp*.7;
    window.__CP=__TD.toClient(__TD.map.OX+(P[0]+1.6)*__TD.map.T,__TD.map.OY+P[1]*__TD.map.T);G.paused=true})()""")
  await pg.wait_for_timeout(400);cp=await pg.evaluate('window.__CP')
  await pg.screenshot(path=f'/tmp/tdhpbar_{name}_close.png',clip={'x':max(0,cp[0]-150),'y':max(0,cp[1]-70),'width':300,'height':130})
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
