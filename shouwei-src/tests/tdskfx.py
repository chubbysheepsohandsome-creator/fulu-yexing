# Skill VFX by kind: every skill cast draws its own effect instead of one plain ring — fire skills a spreading
# fire wave + flames rising on each hit enemy, ice a frost ring + an ice crystal on each enemy, heals a green dome
# + rising "+" motes over allies, shields a gold hexagon over each shielded ally, the bell three sound rings,
# strikes a cross slash + light column on the target, bursts a lightning bolt from above onto the target.
# The fx carries the right kind / radius / targets (the same enemies/allies the skill really affects, max 12),
# lasts SK_L s, never consumes Math.random (seeded with frnd; drawing checked), leaves no plain 'ring' fx, game numbers unchanged,
# heavy scene (8 units, auto skills, 22 enemies) < 260 main-canvas 2D calls per frame on 3 phone sizes + tablet.
# Screenshots /tmp/tdskfx_<size>_<kind>.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__SKOPS=0;window.__SKON=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;if(window.__SKON&&/at drawSk /.test(new Error().stack.split('\\n')[2]))window.__SKOPS++}return o.apply(this,arguments)}}})()"""
KINDS={'fire':'yan','ice':'xuan','heal':'qing','shield':'shan','bell':'houtu','strike':'shuo','bolt':'shuang'}
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
SETUP="""(id=>{const S=__TD.SV;S.sand=99999;S.auto=false;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:10,pot:0};S.squad=[id,'shan','qing','shuo'].filter((x,i,a)=>a.indexOf(x)===i);__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;G.dp=99;
 let P=null;for(let r=0;r<G.map.length&&!P;r++)for(let c=0;c<G.map[0].length&&!P;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]>3&&G.dist[r][c]<1e8||(!__TD.CLS[__TD.HC[id].cls].ground&&__TD.canPlace(id,c,r)&&c>2&&c<G.map[0].length-3&&r>0))P=[c,r];
 __TD.deploy(id,P[0],P[1]);const u=G.units[G.units.length-1];
 // allies around for heal/shield; enemies around for damage
 for(const o of S.squad)if(o!==id){let done=0;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(o,c,r)&&Math.hypot(c+.5-u.x,r+.5-u.y)<2.5){G.dp=99;__TD.deploy(o,c,r);done=1}}
 const road=[];for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(G.dist[r][c]<1e8&&Math.hypot(c+.5-u.x,r+.5-u.y)<=u.cls.range+.4)road.push([c+.5,r+.5]);
 for(let i=0;i<Math.min(5,road.length);i++){__TD.spawnE('golem',0);const e=G.en[G.en.length-1];e.x=road[i][0];e.y=road[i][1];e.hp=e.maxHp=1e6}
 for(const o of G.units){o.hp=o.maxHp*.5}G.paused=true;return {n:G.units.length,e:G.en.length,uid:G.units.indexOf(u)}})"""
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  for kind,hid in KINDS.items():
    s=await pg.evaluate(SETUP,hid)
    r=await pg.evaluate("""(([ui,kind])=>{const G=__TD.G,u=G.units[ui];G.fx.length=0;u.sp=u.spMax;
      const hp0=G.en.map(e=>e.hp),uh0=G.units.map(o=>o.hp+o.shield);let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};
      __TD.castSkill(u);Math.random=MR;const sk=G.fx.filter(f=>f.t==='sk'),rings=G.fx.filter(f=>f.t==='ring').length;const f=sk[0]||{};
      const hitE=G.en.filter((e,i)=>e.hp<hp0[i]||e.frz>0||e.burn>0),gotU=G.units.filter((o,i)=>o.hp+o.shield>uh0[i]+1);
      const tg=(f.tg||[]).map(q=>q.o);const R=__TD.CLS[u.h.cls].range+.6;
      return {n:sk.length,k:f.k,L:f.L,l:f.l,R:f.R,R0:R,tg:tg.length,rings,rc,hitE:hitE.length,gotU:gotU.length,
        tgOk:['heal','shield','bell'].includes(f.k)?tg.every(o=>gotU.includes(o)||o.hp>=o.maxHp)&&gotU.every(o=>tg.includes(o)):['strike','bolt'].includes(f.k)?tg.length===1&&hitE.includes(tg[0]):tg.every(o=>hitE.includes(o))&&hitE.length===tg.length}})""",[s['uid'],kind])
    chk(r['n']==1 and r['k']==kind,f'{name} {kind}: one sk fx of the right kind {r}')
    chk(r['rings']==0,f'{name} {kind}: no plain ring fx {r}')
    chk(r['rc']<=r['hitE']+1,f'{name} {kind}: the effect adds no Math.random (only existing damage-number jitter) {r}')
    chk(r['tg']>0 and r['tgOk'],f'{name} {kind}: targets match what the skill affected {r}')
    chk(abs(r['L']-0.9)<1e-6,f'{name} {kind}: lasts SK_L {r}')
    # draw several moments, no Math.random during drawing, screenshot mid-effect
    shot=None
    for t in [0.12,0.3,0.55]:
      rc=await pg.evaluate("""(t=>{const G=__TD.G;const f=G.fx.find(o=>o.t==='sk');if(!f)return -1;f.l=f.L*(1-t);window.__RC=0;if(!window.__MR0){window.__MR0=Math.random;}const MR=window.__MR0;Math.random=function(){window.__RC++;return MR()};return 0})""",t)
      await pg.wait_for_timeout(450)
      rc=await pg.evaluate("(()=>{const n=window.__RC;Math.random=window.__MR0;return n})()")
      chk(rc==0,f'{name} {kind}: drawing at k={t} consumes no Math.random ({rc})')
      if t==0.3: await pg.screenshot(path=f'/tmp/tdskfx_{name}_{kind}.png')
    # it expires in real play
    await pg.evaluate("(()=>{const G=__TD.G;G.paused=false;for(let i=0;i<20;i++)__TD.update(.06);G.paused=true})()")
    left=await pg.evaluate("__TD.G.fx.filter(f=>f.t==='sk').length")
    chk(left==0,f'{name} {kind}: effect expires ({left})')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  await pg.evaluate("(()=>{const S=__TD.SV;S.sand=99999;S.auto=false;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:10,pot:0}})()")
  # heavy scene (same as tdhit): 8 units with auto skills, 22 enemies walking in; skill effects fire as skills charge
  await pg.evaluate("""(()=>{const S=__TD.SV;S.auto=true;S.squad=['shuo','shan','yan','xuan','qing','shuang','houtu','ziwei'];__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
   for(const id of S.squad){let done=false;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]>2){G.dp=99;__TD.deploy(id,c,r);done=true}}
   G.speed=1;for(const u of G.units)u.sp=u.spMax*(.55+.06*G.units.indexOf(u));window.__SKN=0;window.__SKP=setInterval(()=>{window.__SKN=Math.max(window.__SKN,__TD.G.fx.filter(f=>f.t==='sk').length)},16);
   const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss);let i=0;window.__SPI=setInterval(()=>{if(i++<22)__TD.spawnE(ty[i%ty.length],i)},180)})()""")
  await pg.wait_for_timeout(5200)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__SKN=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(700);await pg.screenshot(path=f'/tmp/tdskfx_{name}_heavy.png');await pg.wait_for_timeout(950)
  o=await pg.evaluate("(()=>{clearInterval(window.__SKP);clearInterval(window.__SPI);return {ops:__OPS,n:__N,sk:window.__SKN,casts:__TD.G.qs.cast,en:__TD.G.en.length,u:__TD.G.units.length}})()")
  opf=o['ops']/max(1,o['n'])
  print(name,'heavy ops/frame',round(opf),o)
  chk(o['sk']>=1,f'{name} heavy scene has skill effects running {o}')
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  # cost of the effects themselves: 8 skills at once, ops issued from drawSk per frame
  await pg.evaluate("(()=>{const G=__TD.G;G.paused=false;G.speed=0.001;G.fx.length=0;for(const u of G.units){u.sp=u.spMax;__TD.castSkill(u)}for(const f of G.fx)if(f.t!=='txt')f.l=f.L?f.L*.7:f.l})()")
  await pg.evaluate("window.__SKOPS=0;window.__SKON=1;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<300)requestAnimationFrame(f);else window.__SKON=0})()")
  await pg.wait_for_timeout(450)
  c=await pg.evaluate("({ops:__SKOPS,n:__N,sk:__TD.G.fx.filter(f=>f.t==='sk').length})");await pg.evaluate("__TD.G.speed=1")
  per=c['ops']/max(1,c['n'])/max(1,c['sk'])
  print(name,'effect cost per skill',round(per,1),c)
  chk(c['sk']>=7 and per<=7,f'{name} each skill effect costs <= 7 main-canvas calls per frame ({per:.1f}) {c}')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
