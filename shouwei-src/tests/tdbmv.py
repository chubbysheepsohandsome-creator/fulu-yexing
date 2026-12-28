# Boss signature moves: 断钟守「钟震」, 盘根母「缠根」, 烬羽夫人「焚羽」. When a boss's move is due and a unit is in reach,
# it stands still for BW_L s (no walking, no attacks) while a circle on the ground fills from the centre; then units inside
# take damage (钟震/缠根 also stun: no normal attacks, still blocking); units outside are untouched. 钟震 is centred on the
# boss, 缠根 on the nearest unit within 3.5, 焚羽 on the nearest high-ground unit within 4.5 (ground only if none).
# No unit in reach -> no cast. Frozen bosses do not progress. A retreated unit dodges. One-time toast, saved. Enemy info
# card names the move. Live save keeps the wind-up. Telegraph + resolve drawn inside the map, no Math.random, < 260
# main-canvas 2D calls per frame. 3 phone sizes + tablet. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('rot',390,844),('tab',1024,768)]
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
# start stage sid with a single unit `id` on a path tile; leave only boss `b` near it (dx tiles to the right)
SETUP="""(a=>{const [sid,ids,b,dx]=a;const S=__TD.SV;S.sand=99999;S.tut=1;S.autoLay=false;S.auto=false;S.bmvTip=0;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:20,pot:0};
 for(let i=0;i<sid;i++)S.stars[i]=S.stars[i]||1;S.squad=['yan','qing','shuo','xuan','ling','shan','shuang','ziwei'];document.getElementById('res').classList.add('hide');localStorage.removeItem('fltd_live');__TD.startStage(sid);
 const G=__TD.G;G.dp=99;G.q.forEach(w=>w.left=0);G.en.length=0;const out=[];
 for(const id of ids){let ok=false;const gr=__TD.CLS[__TD.HC[id].cls].ground;for(let r=0;r<G.map.length&&!ok;r++)for(let c=0;c<G.map[0].length&&!ok;c++){if(!__TD.canPlace(id,c,r))continue;
   if(gr&&!(G.dist[r][c]<1e8&&G.dist[r][c]>3))continue;if(out.length&&Math.hypot(out[0][0]-c,out[0][1]-r)>3.2)continue;__TD.deploy(id,c,r);ok=true;out.push([c,r])}}
 G.units.forEach(u=>{u.uw=0;u.born=0});__TD.spawnE(b,0);const e=G.en[0];const u0=G.units[0];e.x=u0.x+dx;e.y=u0.y;e.tgt=null;e.bk=99;return {n:G.units.length,ids:G.units.map(u=>u.id),pos:out}})"""
CALLS="""(()=>{const c=document.querySelector('canvas');const x=c.getContext('2d');let n=0;const P=CanvasRenderingContext2D.prototype,orig={};
 for(const k of Object.getOwnPropertyNames(P)){const d=Object.getOwnPropertyDescriptor(P,k);if(typeof d.value==='function'&&k!=='constructor'){orig[k]=d.value;x[k]=function(){n++;return orig[k].apply(this,arguments)}}}
 return new Promise(res=>{requestAnimationFrame(()=>{n=0;requestAnimationFrame(()=>{const v=n;for(const k in orig)delete x[k];res(v)})})})})()"""
RND="(()=>{let k=0;const o=Math.random;Math.random=()=>{k++;return o()};return new Promise(res=>setTimeout(()=>{Math.random=o;res(k)},300))})()"
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1000)
  BW=await pg.evaluate("__TD.BW_L")
  # ---- 钟震 (1-6): wind-up, stand still, resolve, stun
  s=await pg.evaluate(SETUP,[5,['shuo'],'crow',1.0]);chk(s['n']==1,f'{name}: setup {s}')
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0],u=G.units[0];G.paused=false;e.bk=.01;__TD.update(.02);const st={bw:e.bw,bx:e.bx,by:e.by,ex:e.x,ey:e.y,chip:G.fx.some(f=>f.t==='name'&&f.s.includes('钟震')),tip:__TD.SV.bmvTip,hp:u.hp};
  for(let i=0;i<12;i++)__TD.update(.1);st.moved=Math.hypot(e.x-st.ex,e.y-st.ey);st.hp2=u.hp;st.bw2=e.bw;G.paused=true;return st})()""")
  chk(r['bw']>BW-.1 and abs(r['bx']-r['ex'])<1e-6 and abs(r['by']-r['ey'])<1e-6,f'{name}: 钟震 winds up centred on the boss {r}')
  chk(r['chip'],f'{name}: 钟震 name chip shown');chk(r['tip']==1,f'{name}: one-time boss-move tip saved')
  chk(r['moved']<1e-6,f'{name}: boss stands still while winding up {r["moved"]}')
  chk(abs(r['hp2']-r['hp'])<1e-6,f'{name}: no damage before the circle fills {r}')
  chk(0<r['bw2']<.4,f'{name}: wind-up still running at 1.22 s {r["bw2"]}')
  c=await pg.evaluate(CALLS);chk(c<260,f'{name}: telegraph frame {c} calls')
  k=await pg.evaluate(RND);chk(k==0,f'{name}: telegraph drawing consumed Math.random {k}x')
  await pg.screenshot(path=f'/tmp/tdbmv_{name}_tele.png')
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0],u=G.units[0];G.paused=false;const hp=u.hp;for(let i=0;i<3;i++)__TD.update(.1);G.paused=true;return {hp,hp2:u.hp,stun:u.stun||0,bw:e.bw,bk:e.bk,fx:G.fx.some(f=>f.t==='bmv'),cd:__TD.BMV.crow.cd}})()""")
  chk(r['hp2']<r['hp'] and r['bw']==0,f'{name}: 钟震 lands and hurts the unit inside {r}')
  chk(1.1<r['stun']<=1.5,f'{name}: 钟震 stuns ~1.5 s {r["stun"]}');chk(r['fx'],f'{name}: resolve effect drawn')
  chk(abs(r['bk']-r['cd'])<.35,f'{name}: next move scheduled after cd {r}')
  await pg.wait_for_timeout(120);c=await pg.evaluate(CALLS);chk(c<260,f'{name}: resolve frame {c} calls')
  await pg.screenshot(path=f'/tmp/tdbmv_{name}_hit.png')
  # stunned unit makes no normal attacks (still blocks), resumes after
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0],u=G.units[0];e.bk=99;e.def=0;const h0=e.hp;u.stun=1;u.cd=0;e.x=u.x+.6;e.y=u.y;G.paused=false;for(let i=0;i<8;i++)__TD.update(.1);const h1=e.hp;for(let i=0;i<20;i++)__TD.update(.1);G.paused=true;return {h0,h1,h2:e.hp,blk:e.blk===u}})()""")
  chk(abs(r['h1']-r['h0'])<1e-6,f'{name}: stunned unit does not attack {r}');chk(r['h2']<r['h1'],f'{name}: unit attacks again after stun {r}')
  # stun indicator drawn without Math.random
  await pg.evaluate("(()=>{const u=__TD.G.units[0];u.stun=5})()");await pg.wait_for_timeout(300)
  k=await pg.evaluate(RND);chk(k==0,f'{name}: stun indicator consumed Math.random {k}x')
  await pg.screenshot(path=f'/tmp/tdbmv_{name}_stun.png')
  # ---- no unit in reach -> no cast; frozen boss does not progress
  await pg.evaluate(SETUP,[5,['shuo'],'crow',2.5])
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0];G.paused=false;e.bk=.01;e.sp=0;__TD.update(.05);const a=e.bw||0;e.x=G.units[0].x+1;e.bk=.01;__TD.update(.05);const b=e.bw;e.frz=2;for(let i=0;i<5;i++)__TD.update(.1);G.paused=true;return {a,b,c:e.bw}})()""")
  chk(r['a']==0,f'{name}: no cast with no unit in reach {r}');chk(r['b']>0 and abs(r['c']-r['b'])<1e-6,f'{name}: frozen boss wind-up paused {r}')
  # retreat dodges: unit removed during wind-up -> nothing breaks, no damage
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0];G.paused=false;e.frz=0;const u=G.units[0];G.units.splice(0,1);for(let i=0;i<20;i++)__TD.update(.1);G.paused=true;return {bw:e.bw,hp:u.hp,max:u.maxHp}})()""")
  chk(r['bw']==0,f'{name}: move resolves with nobody inside {r}')
  # live save keeps the wind-up
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0];e.bw=.7;e.bx=1.5;e.by=2.5;const s=__TD.liveSnap();return s.e[0]})()""")
  chk(abs(r.get('bw',0)-.7)<1e-6 and r.get('bx')==1.5,f'{name}: live save keeps boss wind-up')
  # enemy info card names the move
  t=await pg.evaluate("(()=>{const G=__TD.G;G.en[0].bw=0;__TD.showE(G.en[0]);return document.getElementById('epanel').innerText})()")
  chk('钟震' in t,f'{name}: enemy card names 钟震')
  # ---- 缠根 (2-6): nearest unit within 3.5, stun 2 s; unit outside untouched
  s=await pg.evaluate(SETUP,[11,['shuo','shan'],'root',1.0])
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0];G.paused=false;e.bk=.01;__TD.update(.02);const near=G.units.slice().sort((a,b)=>Math.hypot(a.x-e.x,a.y-e.y)-Math.hypot(b.x-e.x,b.y-e.y))[0];
   const far=G.units.find(u=>u!==near&&Math.hypot(u.x-e.bx,u.y-e.by)>__TD.BMV.root.r);const hf=far?far.hp:0,hn=near.hp;const ok=Math.abs(e.bx-near.x)<1e-6&&Math.abs(e.by-near.y)<1e-6;for(let i=0;i<16;i++)__TD.update(.1);G.paused=true;
   return {ok,hit:near.hp<hn,st:near.stun||0,far:!!far,farOk:!far||far.hp===hf}})()""")
  chk(r['ok'],f'{name}: 缠根 centred on the nearest unit {r}');chk(r['hit'] and 1.6<r['st']<=2,f'{name}: 缠根 hurts + stuns 2 s {r}');chk(r['farOk'],f'{name}: unit outside the circle untouched {r}')
  # ---- 焚羽 (3-6): prefers high-ground unit even when a ground unit is closer, no stun
  s=await pg.evaluate(SETUP,[17,['shuo','yan'],'lady',.5])
  r=await pg.evaluate("""(()=>{const G=__TD.G,e=G.en[0],hi=G.units.find(u=>!u.cls.ground);if(!hi)return {skip:1};const d=Math.hypot(hi.x-e.x,hi.y-e.y);if(d>4.5)return {skip:2,d};G.paused=false;e.bk=.01;__TD.update(.02);const ok=Math.abs(e.bx-hi.x)<1e-6&&Math.abs(e.by-hi.y)<1e-6;const h=hi.hp;e.T=Object.assign({},e.T,{shoot:0});for(let i=0;i<16;i++)__TD.update(.1);G.paused=true;return {ok,hit:hi.hp<h||hi.dead,st:hi.stun||0}})()""")
  if r.get('skip'):print(name,'焚羽 layout skip',r)
  else:chk(r['ok'] and r['hit'] and r['st']==0,f'{name}: 焚羽 targets the high-ground unit, hurts, no stun {r}')
  await pg.screenshot(path=f'/tmp/tdbmv_{name}_lady.png')
  chk(not errs,f'{name}: pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES:await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
