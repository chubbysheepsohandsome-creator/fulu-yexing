# Attack target priority: the unit status card of every non-medic unit has an 攻击目标 row 近门 / 强敌 / 残血 (>=44px,
# inside the card, never overlapping the other card buttons, card still on screen and off the HUD / rail, labels not
# clipped); medics have no row. 近门 (default) hits the enemy closest to the gate, 强敌 a boss first then the highest
# max HP, 残血 the lowest current HP; a melee unit still hits the enemy it blocks first. A real tap switches it with a
# toast, the choice is per hero and saved across reload, 近门 removes it. The selected unit's current target gets a
# rotating gold reticle; drawing consumes no Math.random, < 260 main-canvas 2D calls per frame; live save still works.
# 3 phone sizes + tablet. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('rot',390,844),('tab',1024,768)]
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
SETUP="""(()=>{const S=__TD.SV;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:1,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];S.auto=false;S.autoLay=false;S.tut=1;
 localStorage.removeItem('fltd_live');document.getElementById('res').classList.add('hide');__TD.startStage(3);const G=__TD.G;G.paused=true;G.dp=99;G.q.forEach(w=>w.left=0);G.en.length=0;
 let a=null;for(let r=0;r<G.map.length&&!a;r++)for(let c=2;c<G.map[0].length&&!a;c++){if(!__TD.canPlace('yan',c,r))continue;let n=0;for(let rr=0;rr<G.map.length;rr++)for(let cc=0;cc<G.map[0].length;cc++)if(G.dist[rr][cc]<1e8&&G.dist[rr][cc]>0&&Math.hypot(cc-c,rr-r)<=2.2)n++;if(n>=4)a=[c,r]}
 __TD.deploy('yan',a[0],a[1]);G.units.forEach(u=>u.uw=0);return {a,ctr:__TD.tileCenter(a[0],a[1])}})()"""
# put enemies on path tiles inside yan's range, sorted by distance to the gate
ENEM="""(types=>{const G=__TD.G,u=G.units.find(x=>x.id==='yan');G.en.length=0;const P=[];for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(G.dist[r][c]<1e8&&G.dist[r][c]>0&&Math.hypot(c+.5-u.x,r+.5-u.y)<=2.2)P.push([G.dist[r][c],c,r]);P.sort((p,q)=>p[0]-q[0]);
 types.forEach((t,i)=>{__TD.spawnE(t,0);const e=G.en[G.en.length-1],p=P[i];e.x=p[1]+.5;e.y=p[2]+.5;e.tgt=null;e.sp=0;e.bk=99;e.cd=99});return G.en.length})"""
PICK="""(()=>{const G=__TD.G,u=G.units.find(x=>x.id==='yan');u.cd=0;u.tE=null;G.paused=false;__TD.update(.016);G.paused=true;return u.tE?G.en.indexOf(u.tE):-1})()"""
GEO="""(()=>{const p=document.getElementById('upanel');if(p.classList.contains('hide'))return null;const P=p.getBoundingClientRect();
 const ov=(A,B)=>Math.max(0,Math.min(A.right,B.right)-Math.max(A.left,B.left))*Math.max(0,Math.min(A.bottom,B.bottom)-Math.max(A.top,B.top));
 let card=0,hud=0;document.querySelectorAll('.dc').forEach(d=>card+=ov(P,d.getBoundingClientRect()));document.querySelectorAll('#hud > *').forEach(d=>{const R=d.getBoundingClientRect();if(R.width&&R.height)hud+=ov(P,R)});
 const tb=[...p.querySelectorAll('.ut button')],bs=[...p.querySelectorAll('.ux,.uSk,.uRt')].concat(tb).map(b=>b.getBoundingClientRect());let bo=0;for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++)bo+=ov(bs[i],bs[j]);
 const inside=tb.every(b=>{const R=b.getBoundingClientRect();return R.left>=P.left-.5&&R.right<=P.right+.5&&R.top>=P.top-.5&&R.bottom<=P.bottom+.5});
 return {n:tb.length,on:tb.filter(b=>b.classList.contains('on')).map(b=>b.dataset.m),small:tb.filter(b=>{const R=b.getBoundingClientRect();return R.height<43.5||R.width<40}).length,clip:tb.some(b=>b.scrollWidth>b.clientWidth+1||b.scrollHeight>b.clientHeight+1),
  bo:Math.round(bo),card:Math.round(card),hud:Math.round(hud),inside,in:P.left>=-1&&P.top>=-1&&P.right<=innerWidth+1&&P.bottom<=innerHeight+1}})()"""
BTN="""(m=>{const R=document.querySelector('#upanel .ut button[data-m='+m+']').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})"""
CALLS="""(()=>{const c=document.querySelector('canvas');const x=c.getContext('2d');let n=0;const P=CanvasRenderingContext2D.prototype,orig={};
 for(const k of Object.getOwnPropertyNames(P)){const d=Object.getOwnPropertyDescriptor(P,k);if(typeof d.value==='function'&&k!=='constructor'){orig[k]=d.value;x[k]=function(){n++;return orig[k].apply(this,arguments)}}}
 return new Promise(res=>{requestAnimationFrame(()=>{n=0;requestAnimationFrame(()=>{const v=n;for(const k in orig)delete x[k];res(v)})})})})()"""
RND="(()=>{let k=0;const o=Math.random;Math.random=()=>{k++;return o()};return new Promise(res=>setTimeout(()=>{Math.random=o;res(k)},300))})()"
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1000)
  s=await pg.evaluate(SETUP)
  # ---- target choice by mode
  await pg.evaluate(ENEM,['imp','golem','fox','serpent'])
  await pg.evaluate("(()=>{const E=__TD.G.en;E[2].hp=40;})()")
  r={}
  for m in ['near','strong','weak']:
    await pg.evaluate(f"(()=>{{__TD.SV.tgm={{yan:'{m}'}}}})()");r[m]=await pg.evaluate(PICK)
  chk(r['near']==0,f'{name}: 近门 hits the enemy closest to the gate {r}')
  chk(r['strong']==1,f'{name}: 强敌 hits the highest max-HP enemy {r}')
  chk(r['weak']==2,f'{name}: 残血 hits the lowest-HP enemy {r}')
  await pg.evaluate(ENEM,['imp','golem','crow'])
  await pg.evaluate("(()=>{__TD.SV.tgm={yan:'strong'}})()");rb=await pg.evaluate(PICK)
  chk(rb==2,f'{name}: 强敌 hits the boss first {rb}')
  await pg.evaluate("(()=>{__TD.SV.tgm={}})()");rn=await pg.evaluate(PICK)
  chk(rn==0,f'{name}: default (no saved choice) is 近门 {rn}')
  # pure ordering checks of tgPick
  q=await pg.evaluate("""(()=>{const mk=(hp,maxHp,boss,d)=>({hp,maxHp,T:{boss},_d:d});const G=__TD.G;const L=[mk(100,900,0,5),mk(30,300,0,7),mk(500,500,1,9),mk(30,300,0,3)];
   const o=__TD.tgPick;return [o(L.map(e=>e),'strong')===L[2],o([L[0],L[1],L[3]].map(e=>e),'strong')===L[0],o([],'near')===null]})()""")
  chk(all(q),f'{name}: tgPick ordering {q}')
  # melee: a blocked enemy still comes first
  rbk=await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;let g=null;for(let r=0;r<G.map.length&&!g;r++)for(let c=0;c<G.map[0].length&&!g;c++)if(__TD.canPlace('shuo',c,r)&&G.dist[r][c]>2&&G.dist[r][c]<1e8)g=[c,r];__TD.deploy('shuo',g[0],g[1]);const u=G.units.find(x=>x.id==='shuo');u.uw=0;
   __TD.spawnE('golem',0);__TD.spawnE('fox',0);const a=G.en[0],f=G.en[1];a.x=u.x;a.y=u.y;f.x=u.x+.3;f.y=u.y;f.hp=10;[a,f].forEach(e=>{e.sp=0;e.cd=99;e.tgt=null});a.blk=u;__TD.SV.tgm={shuo:'weak'};u.cd=0;G.paused=false;__TD.update(.016);G.paused=true;const ok=u.tE===a;__TD.removeUnit?0:0;return ok})()""")
  chk(rbk,f'{name}: a blocked enemy is still hit first by the blocker')
  await pg.evaluate("(()=>{const G=__TD.G;G.en.length=0;const i=G.units.findIndex(x=>x.id==='shuo');if(i>=0)G.units.splice(i,1);__TD.SV.tgm={};__TD.renderBar()})()")
  # ---- card UI by real touch
  await pg.evaluate(ENEM,['imp','golem','fox'])
  await pg.wait_for_timeout(300)
  await pg.touchscreen.tap(*s['ctr']);await pg.wait_for_timeout(450)
  g=await pg.evaluate(GEO)
  chk(g is not None,f'{name}: tapping yan opens the card')
  if g:
    chk(g['n']==3 and g['on']==['near'],f'{name}: 3 target buttons, 近门 on {g}')
    chk(g['small']==0 and not g['clip'],f'{name}: target buttons >=44px, not clipped {g}')
    chk(g['bo']==0 and g['inside'],f'{name}: target buttons inside card, never overlapping {g}')
    chk(g['in'] and g['card']==0 and g['hud']==0,f'{name}: card on screen, off rail and HUD {g}')
  await pg.evaluate("(()=>{const G=__TD.G,u=G.selU;u.cd=0;G.paused=false;__TD.update(.016);G.paused=true})()")
  await pg.wait_for_timeout(250);await pg.screenshot(path=f'/tmp/tdtgt_{name}_card.png')
  p=await pg.evaluate(BTN+"('strong')");await pg.touchscreen.tap(*p);await pg.wait_for_timeout(350)
  st=await pg.evaluate("[JSON.parse(localStorage.getItem('fltd_save')).tgm,[...document.querySelectorAll('#upanel .ut button.on')].map(b=>b.dataset.m),document.getElementById('toast').textContent,document.getElementById('upanel').classList.contains('hide')]")
  chk(st[0]=={'yan':'strong'} and st[1]==['strong'] and '强敌' in st[2] and not st[3],f'{name}: real tap on 强敌 switches, saves, toasts, keeps card {st}')
  tE=await pg.evaluate("(()=>{const G=__TD.G,u=G.selU;u.cd=0;G.paused=false;__TD.update(.016);G.paused=true;return G.en.indexOf(u.tE)})()")
  chk(tE==1,f'{name}: after switching the unit hits 强敌 {tE}')
  await pg.wait_for_timeout(250)
  c=await pg.evaluate(CALLS);chk(c<260,f'{name}: reticle frame {c} calls')
  k=await pg.evaluate(RND);chk(k==0,f'{name}: reticle drawing consumed Math.random {k}x')
  await pg.screenshot(path=f'/tmp/tdtgt_{name}_strong.png')
  lv=await pg.evaluate("(()=>{try{JSON.stringify(__TD.liveSnap());return true}catch(e){return String(e)}})()")
  chk(lv is True,f'{name}: live save serialises with a target set {lv}')
  # ---- medic card has no row
  await pg.evaluate("(()=>{const G=__TD.G;G.dp=99;let a=null;for(let r=0;r<G.map.length&&!a;r++)for(let c=0;c<G.map[0].length&&!a;c++)if(__TD.canPlace('qing',c,r))a=[c,r];__TD.deploy('qing',a[0],a[1]);G.units.forEach(u=>u.uw=0);__TD.showUnitPanel(G.units.find(u=>u.id==='qing'))})()")
  await pg.wait_for_timeout(200)
  mn=await pg.evaluate("document.querySelectorAll('#upanel .ut').length");chk(mn==0,f'{name}: medic card has no target row {mn}')
  # ---- saved across reload, per hero; 近门 clears
  await pg.reload();await pg.wait_for_timeout(1000)
  sv=await pg.evaluate("__TD.SV.tgm");chk(sv=={'yan':'strong'},f'{name}: choice saved across reload {sv}')
  s=await pg.evaluate(SETUP);await pg.evaluate(ENEM,['imp','golem']);await pg.wait_for_timeout(300)
  on=await pg.evaluate("(()=>{__TD.showUnitPanel(__TD.G.units.find(u=>u.id==='yan'));return [...document.querySelectorAll('#upanel .ut button.on')].map(b=>b.dataset.m)})()")
  chk(on==['strong'],f'{name}: card shows the saved choice in the next battle {on}')
  await pg.wait_for_timeout(200)
  p=await pg.evaluate(BTN+"('near')");await pg.touchscreen.tap(*p);await pg.wait_for_timeout(300)
  sv=await pg.evaluate("JSON.parse(localStorage.getItem('fltd_save')).tgm");chk(sv=={},f'{name}: 近门 removes the saved choice {sv}')
  chk(not errs,f'{name}: pageerror {errs}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for n,w,h in SIZES: await run(b,n,w,h);print(n,'done')
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
