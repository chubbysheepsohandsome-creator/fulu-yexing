# Enemy attack feel: a blocked enemy leans back (draw-only) in the 0.3 s before it strikes and lunges at the unit when it
# hits; ranged enemies jerk toward their target when they fire. A melee hit leaves three claw marks on the unit, a ranged
# hit red sparks; the hit unit shakes away from its attacker and its portrait flashes red (no ctx.filter); same-instant
# hits on one unit merge into one red number (gold when a shield absorbed all of it). Frozen enemies do not wind up.
# None of this consumes Math.random. Heavy scene with many blocked/attacking enemies stays < 260 main-canvas 2D calls per
# frame on 3 phone sizes + tablet. Screenshots /tmp/tdehit_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__FILT=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}
 const d=Object.getOwnPropertyDescriptor(P,'filter');if(d&&d.set)Object.defineProperty(P,'filter',{get:d.get,set(v){if(this.canvas.id==='cv'&&v&&v!=='none')window.__FILT++;d.set.call(this,v)}})})()"""
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;const ids=['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'];for(const id of ids)S.owned[id]=S.owned[id]||{lv:10,pot:0};
 S.squad=ids.filter(i=>__TD.HC[i]);S.auto=false;__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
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
  n=await pg.evaluate(SETUP);chk(n>=6,f'{name} deployed {n}')
  r=await pg.evaluate("""(()=>{const TD=__TD,G=TD.G;G.paused=true;let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};
   const u=G.units.find(x=>x.cls.block);u.hp=u.maxHp;u.shield=0;TD.spawnE('golem',0);const e=G.en[G.en.length-1];e.x=u.x-.62;e.y=u.y;e.blk=u;e.tgt=null;
   const dot=o=>o[0]*(u.x-e.x)+o[1]*(u.y-e.y);const o={};
   e.cd=1;o.idle=TD.eAtkOff(e);e.cd=.12;o.wind=TD.eAtkOff(e);e.frz=1;o.frz=TD.eAtkOff(e);e.frz=0;
   G.fx.length=0;e.cd=.01;G.paused=false;TD.update(.02);G.paused=true;
   o.claw=G.fx.filter(f=>f.t==='claw'&&Math.hypot(f.x-u.x,f.y-u.y)<.01).length;o.txt=G.fx.filter(f=>f.t==='txt'&&f.u===u).length;o.atkA=e.atkA;o.lunge=TD.eAtkOff(e);
   o.fl=u.fl;o.hk=u.hk;G.paused=false;TD.update(.04);G.paused=true;o.shake=TD.uHitOff(u);
   G.fx.length=0;const h0=u.hp;TD.dmgU(u,300,e,'m');TD.dmgU(u,300,e,'m');const tx=G.fx.filter(f=>f.t==='txt'&&f.u===u);o.mergeN=tx.length;o.mergeS=tx[0]&&tx[0].s;o.mergeC=tx[0]&&tx[0].c;o.lost=h0-u.hp;
   G.fx.length=0;u.shield=99999;TD.dmgU(u,300,e,'m');const g=G.fx.filter(f=>f.t==='txt'&&f.u===u)[0];o.gold=g&&g.c;u.shield=0;
   const rg=G.units.find(x=>!x.cls.ground)||u;TD.spawnE('archer',0);const a=G.en[G.en.length-1];a.x=rg.x-1.5;a.y=rg.y;a.scd=.01;a.blk=null;G.fx.length=0;
   for(let i=0;i<40&&!G.fx.some(f=>f.t==='spark');i++){G.paused=false;TD.update(.03);G.paused=true;if(i===0){o.fire=a.atkA>0?TD.eAtkOff(a):null;o.fireDot=o.fire?o.fire[0]*(a.atkU.x-a.x)+o.fire[1]*(a.atkU.y-a.y):0}}
   o.spark=G.fx.some(f=>f.t==='spark');o.rc=rc;Math.random=MR;
   o.d={idle:dot(o.idle),wind:dot(o.wind),lunge:dot(o.lunge),shake:o.shake[0]*(u.x-e.x)+o.shake[1]*(u.y-e.y)};
   G.fx.length=0;e.cd=.01;G.paused=false;TD.update(.02);TD.update(.03);G.paused=true;u.hp=Math.max(u.hp,u.maxHp*.5);
   return o})()""")
  print(name,{k:r[k] for k in ['d','claw','txt','mergeN','mergeS','lost','mergeC','gold','spark','fireDot','rc']})
  chk(r['idle'][2]==0 and r['frz'][2]==0,f'{name} no wind-up when idle / frozen {r["idle"]} {r["frz"]}')
  chk(r['d']['wind']<0 and r['wind'][2]>0.5,f'{name} wind-up leans away from unit {r["d"]}')
  chk(r['claw']==1 and r['txt']==1,f'{name} melee hit leaves claw + number {r["claw"]} {r["txt"]}')
  chk(r['atkA']>0 and r['d']['lunge']>0.01,f'{name} lunge toward unit {r["d"]}')
  chk(r['fl']>0 and r['hk']>0 and r['d']['shake']>0.01,f'{name} unit flashes + shakes away from attacker {r["d"]}')
  chk(r['mergeN']==1 and abs(r['mergeS']-r['lost'])<=1.01,f'{name} same-instant hits merge {r["mergeN"]} {r["mergeS"]} {r["lost"]}')
  chk(r['mergeC']=='#ff8f86' and r['gold']=='#ffd77a',f'{name} red number / gold when shield absorbs {r["mergeC"]} {r["gold"]}')
  chk(r['spark'] and r['fireDot']>0.01,f'{name} ranged hit sparks + fire jerk {r["spark"]} {r["fireDot"]}')
  chk(r['rc']==0,f'{name} consumes Math.random {r["rc"]}')
  await pg.wait_for_timeout(500)
  await pg.screenshot(path=f'/tmp/tdehit_{name}.png')
  # heavy scene: every ground unit blocked by enemies that strike constantly
  await pg.evaluate("""(()=>{const TD=__TD,G=TD.G;G.en.length=0;G.fx.length=0;window.__FILT=0;G.units.forEach(u=>{u.hp=u.maxHp;u.hpT=u.hp});G.paused=false;
    const ty=Object.keys(TD.ET).filter(k=>!TD.ET[k].boss&&!TD.ET[k].boom&&!TD.ET[k].fly);let i=0;
    window.__SPI=setInterval(()=>{if(i<16){TD.spawnE(ty[i%ty.length],i);i++}const bl=G.units.filter(u=>u.cls.block);G.en.forEach((e,j)=>{const u=bl[j%bl.length];if(u&&!e.blk&&e.hp>0){e.blk=u;e.x=u.x-.6;e.y=u.y+((j%3)-1)*.2}e.hp=Math.max(e.hp,e.maxHp*.5)});G.units.forEach(u=>{u.hp=Math.max(u.hp,u.maxHp*.6)})},120)})()""")
  await pg.wait_for_timeout(3000)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1650)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length,u:__TD.G.units.length,claw:__TD.G.fx.filter(f=>f.t==='claw').length,filt:__FILT})")
  opf=o['ops']/max(1,o['n']);print(name,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  chk(o['filt']==0,f'{name} ctx.filter used {o["filt"]}')
  await pg.evaluate("clearInterval(window.__SPI)")
  await pg.wait_for_function("__TD.G.fx.some(f=>f.t==='claw'&&f.l>.15)",timeout=4000)
  await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(300)
  await pg.screenshot(path=f'/tmp/tdehit_{name}_heavy.png')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
