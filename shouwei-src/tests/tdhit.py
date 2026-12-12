# Hit feel: melee strikes draw a directional swing + sparks and the unit lunges; hit enemies are knocked back and
# squashed briefly (draw only: their real position/route never changes) with a white flash that does not rely on
# ctx.filter (iOS); several hits in the same instant merge into one damage number; projectiles fly heading-first
# with a tail and burst into sparks (AoE shows its radius); killed enemies fade out as a rising spirit with motes.
# Effects use their own seeded RNG (Math.random is not consumed by them). Heavy scene stays < 260 main-canvas 2D
# calls per frame on 3 phone sizes + tablet. Screenshots saved to /tmp/tdhit_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}})()"""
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
  n=await pg.evaluate(SETUP)
  # 1 knockback / squash / flash are draw-only and decay
  r=await pg.evaluate("""(()=>{const G=__TD.G;__TD.spawnE('imp',0);const e=G.en[G.en.length-1];e.hp=e.maxHp=1e6;const u=G.units[0];const x0=e.x,y0=e.y;
   let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};__TD.hurt(e,50,u);__TD.hurt(e,60,u);__TD.hurt(e,70,u);Math.random=MR;
   const txt=G.fx.filter(f=>f.t==='txt'&&f.e===e);const kick=[e.ht>0,Math.hypot(e.kx,e.ky)>0.05,e.fl>0,e.x===x0&&e.y===y0];
   const dir=(e.kx*(e.x-u.x)+e.ky*(e.y-u.y))>0;G.paused=false;for(let i=0;i<8;i++)__TD.update(.05);
   return {kick,dir,merged:txt.length,sum:txt[0]&&txt[0].s,rc,decay:!(e.ht>0),pos:Math.hypot(e.x-x0,e.y-y0)<0.6}})()""")
  chk(all(r['kick']) and r['dir'],f'{name} knockback set away from the attacker, position unchanged {r}')
  chk(r['merged']==1 and r['sum']>0,f'{name} same-instant hits merge into one number {r}')
  chk(r['rc']==1,f'{name} hit effects do not consume Math.random (only the existing number jitter) {r}')
  chk(r['decay'],f'{name} knockback decays {r}')
  # 2 melee swing / spark / lunge, projectile tail, AoE ring, death spirit appear in real play
  await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.fx.length=0;G.shots.length=0;window.__SEEN={};
    window.__POLL=setInterval(()=>{for(const o of __TD.G.fx){window.__SEEN[o.t]=(window.__SEEN[o.t]||0)+1;if(o.t==='slash'&&typeof o.a!=='number')window.__SEEN.badslash=1}},16);
    const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss);let i=0;window.__SPI=setInterval(()=>{if(i++<22)__TD.spawnE(ty[i%ty.length],i)},180)})()""")
  await pg.wait_for_timeout(5200)
  # pause on a busy frame for the screenshot
  await pg.evaluate("clearInterval(window.__POLL);__TD.G.paused=true");await pg.wait_for_timeout(350)
  await pg.screenshot(path=f'/tmp/tdhit_{name}.png')
  seen=await pg.evaluate("(()=>{const G=__TD.G;return {seen:window.__SEEN,lunge:G.units.some(u=>u.la!=null),tail:G.shots.filter(s=>s.go>0&&s.vx!=null).length,shots:G.shots.length,en:G.en.length}})()")
  S=seen['seen']
  chk(S.get('slash',0)>0 and not S.get('badslash'),f'{name} melee swing has a direction {seen}')
  chk(S.get('spark',0)>0,f'{name} impact sparks {seen}')
  chk(S.get('die',0)>0 and S.get('pop',0)==0,f'{name} death spirit replaces flat pop {seen}')
  chk(seen['lunge'],f'{name} melee unit lunges {seen}')
  # 3 heavy scene ops/frame
  await pg.evaluate("__TD.G.paused=false");await pg.wait_for_timeout(300)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1650)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length,fx:__TD.G.fx.length,sh:__TD.G.shots.length})")
  opf=o['ops']/max(1,o['n'])
  print(name,'units',n,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  # 4 a frozen close-up: swing mid-sweep + death spirit + damage number, for looking at
  await pg.evaluate("""(()=>{clearInterval(window.__SPI);const G=__TD.G;G.en.length=0;G.fx.length=0;G.shots.length=0;let P=null;for(let r=0;r<G.map.length&&!P;r++)for(let c=1;c<G.map[0].length-1&&!P;c++)if(G.dist[r][c]<1e8&&G.dist[r][c-1]<1e8&&G.dist[r][c+1]<1e8&&!G.units.some(o=>Math.hypot(o.x-c-.5,o.y-r-.5)<2.2))P=[c+.5,r+.5];const u={x:P[0]-1,y:P[1]};__TD.spawnE('imp',0);const e=G.en[0];e.x=P[0];e.y=P[1];window.__CP=__TD.toClient(__TD.map.OX+P[0]*__TD.map.T,__TD.map.OY+P[1]*__TD.map.T);e.hp=e.maxHp=1e5;
    G.fx.push({t:'slash',x:e.x,y:e.y,a:0,c:'#ffb35c',fl:1,l:.13,L:.22});G.fx.push({t:'spark',x:e.x,y:e.y,a:0,c:'#ffb35c',n:6,sd:12345,l:.14,L:.2});
    G.fx.push({t:'die',x:u.x-.6,y:u.y,art:e.T.art,R:e.T.r,c:e.T.c,sd:777,l:.25,L:.45});G.fx.push({t:'txt',e,x:e.x,y:e.y-.4,s:'1288',crit:true,c:'#fff',l:.5,L:.62});e.ht=.1;e.kx=.09;e.ky=0;e.fl=.1;G.paused=true})()""")
  await pg.wait_for_timeout(400);cp=await pg.evaluate('window.__CP');await pg.screenshot(path=f'/tmp/tdhit_{name}_close.png',clip={'x':max(0,cp[0]-110),'y':max(0,cp[1]-80),'width':220,'height':160})
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
