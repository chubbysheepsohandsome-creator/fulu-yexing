# Bomb (魇火) fuse warning: a bomb within 2.6 tiles of any deployed unit shows a dashed red blast-radius ring on the
# ground; once a ground unit blocks it the ring turns solid, a wedge fills with the remaining fuse (0 -> 1 as cd runs
# out), the bomb swells; a one-time toast explains it (saved, never again after reload). The explosion draws a
# 'blast' effect (flash + sparks + shock ring, no plain red ring) and hurts only units within BOOM_R; a bomb killed
# from range also blasts where it died. Far bombs show nothing. Drawing does not consume Math.random. Heavy scene with
# many fusing/near bombs < 260 main-canvas 2D calls per frame on 3 phone sizes + tablet. No pageerror.
# Screenshots /tmp/tdboom_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}})()"""
# deploy one guard on the route, a ranged unit on high ground far from it; return the route chain
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;delete S.bmTip;const HC=__TD.HC;const ids=Object.keys(HC);const gd=ids.find(i=>HC[i].cls==='guard'),rg=ids.find(i=>HC[i].cls==='snipe'||HC[i].cls==='caster');
 for(const id of [gd,rg])S.owned[id]=S.owned[id]||{lv:10,pot:0};S.squad=[gd,rg];__TD.save&&__TD.save();__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
 let s=G.spawns[0],ch=[[s[0],s[1]]],c=s[0],r=s[1];for(let i=0;i<60;i++){const n=__TD.G.dist[r][c]<1e8&&(()=>{let best=null,bd=G.dist[r][c];for(const[dc,dr]of[[1,0],[-1,0],[0,1],[0,-1]]){const nc=c+dc,nr=r+dr;if(G.map[nr]&&G.map[nr][nc]!=null&&G.dist[nr][nc]<bd){bd=G.dist[nr][nc];best=[nc,nr]}}return best})();if(!n)break;c=n[0];r=n[1];ch.push([c,r])}
 let gi=-1;for(let i=4;i<ch.length-2;i++)if(__TD.canPlace(gd,ch[i][0],ch[i][1])){gi=i;break}G.dp=99;__TD.deploy(gd,ch[gi][0],ch[gi][1]);
 const g=G.units[0];let far=null;for(let rr=0;rr<G.map.length&&!far;rr++)for(let cc=0;cc<G.map[0].length&&!far;cc++)if(__TD.canPlace(rg,cc,rr)&&Math.hypot(cc+.5-g.x,rr+.5-g.y)>3.2)far=[cc,rr];
 if(far){G.dp=99;__TD.deploy(rg,far[0],far[1])}G.speed=1;window.__CH=ch;window.__GI=gi;return {gi,n:G.units.length,ch:ch.length}})()"""
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  st=await pg.evaluate(SETUP);await pg.wait_for_timeout(200)
  chk(st['gi']>0 and st['n']==2,f'{name} setup {st}')
  # 1 near ring / far bomb nothing
  r=await pg.evaluate("""(async()=>{const G=__TD.G,ch=__CH,gi=__GI;G.paused=true;
    __TD.spawnE('bomb',0);const near=G.en[G.en.length-1];near.x=ch[gi-2][0]+.5;near.y=ch[gi-2][1]+.5;near.tgt=ch[gi-1];near.hp=near.maxHp=1e6;
    __TD.spawnE('bomb',0);const far=G.en[G.en.length-1];far.x=ch[0][0]+.5;far.y=ch[0][1]+.5;far.tgt=ch[1];far.hp=far.maxHp=1e6;
    const dfar=Math.min(...G.units.map(u=>Math.hypot(u.x-far.x,u.y-far.y)));
    await new Promise(r=>setTimeout(r,500));const B=__TD.bombs;return {B,dfar,ni:G.en.indexOf(near),fi:G.en.indexOf(far)}})()""")
  B=r['B'];chk(any(x['i']==r['ni'] and x['m']=='near' for x in B),f'{name} near bomb shows dashed ring {r}')
  if r['dfar']>=2.6: chk(not any(x['i']==r['fi'] for x in B),f'{name} far bomb shows nothing {r}')
  await pg.screenshot(path=f'/tmp/tdboom_{name}_near.png')
  # 2 walk into the guard -> fuse, k rises, toast once
  r=await pg.evaluate("""(async()=>{const G=__TD.G;const e=G.en[0];const g=G.units[0];G.paused=false;G.speed=1;let n=0;
    while(!(e.blk)&&n<400){__TD.update(.02);n++}const blk=!!e.blk&&e.blk===g;const k0=__TD.bombFuse(e);__TD.update(.25);const k1=__TD.bombFuse(e),cd1=e.cd;
    await new Promise(r=>setTimeout(r,120));const B=__TD.bombs;const tst=document.getElementById('toast');return {blk,n,k0,k1,cd:cd1,B,toast:tst.classList.contains('on')?tst.textContent:'',tip:__TD.SV.bmTip}})()""")
  chk(r['blk'],f'{name} guard blocks the bomb {r}')
  chk(0<=r['k0']<r['k1']<1 and abs(r['k1']-(1-r['cd']))<1e-6,f'{name} fuse rises with cd {r}')
  chk(any(x['m']=='fuse' for x in r['B']),f'{name} blocked bomb shows fuse {r}')
  chk('魇火' in r['toast'] and r['tip']==1,f'{name} one-time tip toast {r}')
  await pg.evaluate("__TD.update(.4);__TD.G.paused=true");await pg.wait_for_timeout(350)
  await pg.screenshot(path=f'/tmp/tdboom_{name}_fuse.png')
  cp=await pg.evaluate("(()=>{const e=__TD.G.en[0];return __TD.toClient(__TD.map.OX+e.x*__TD.map.T,__TD.map.OY+e.y*__TD.map.T)})()")
  await pg.screenshot(path=f'/tmp/tdboom_{name}_fuseclose.png',clip={'x':max(0,cp[0]-120),'y':max(0,cp[1]-90),'width':240,'height':180})
  # 3 Math.random not consumed while drawing a fusing bomb (paused)
  rc=await pg.evaluate("""(async()=>{let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};await new Promise(r=>setTimeout(r,900));Math.random=MR;return rc})()""")
  chk(rc==0,f'{name} draw consumes no Math.random ({rc})')
  # 4 explosion: blast fx, only units in radius hurt
  r=await pg.evaluate("""(async()=>{const G=__TD.G;const e=G.en[0];G.paused=false;G.fx.length=0;const hp0=G.units.map(u=>[u,u.hp,Math.hypot(u.x-e.x,u.y-e.y)]);let n=0;while(!e.dead&&n<200){__TD.update(.02);n++}
    const fx=G.fx.filter(f=>f.t==='blast'),rings=G.fx.filter(f=>f.t==='ring'&&f.c==='#ff4a3a').length;const hurt=hp0.map(([u,h,d])=>({d,dh:h-u.hp,dead:u.dead}));G.paused=true;return {dead:e.dead,fx:fx.length,rings,hurt,R:__TD.BOOM_R}})()""")
  chk(r['dead'] and r['fx']==1 and r['rings']==0,f'{name} explosion draws blast fx {r}')
  chk(all((x['dh']>0 or x['dead']) if x['d']<r['R'] else x['dh']<=0.001 for x in r['hurt']) and any(x['d']<r['R'] for x in r['hurt']),f'{name} blast hurts only units in radius {r}')
  await pg.wait_for_timeout(50);await pg.evaluate("__TD.G.fx.forEach(f=>{if(f.t==='blast')f.l=.36})");await pg.wait_for_timeout(300)
  await pg.screenshot(path=f'/tmp/tdboom_{name}_blast.png',clip={'x':max(0,cp[0]-120),'y':max(0,cp[1]-90),'width':240,'height':180})
  # 5 ranged kill blasts where it died
  r=await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.fx.length=0;__TD.spawnE('bomb',0);const e=G.en[0];const x=e.x,y=e.y;e.hp=1;__TD.hurt(e,999,G.units[G.units.length-1]);G.paused=false;__TD.update(.01);G.paused=true;const f=G.fx.find(f=>f.t==='blast');return {ok:!!f&&Math.abs(f.x-x)<.01&&Math.abs(f.y-y)<.01}})()""")
  chk(r['ok'],f'{name} ranged kill blasts at its spot {r}')
  # 6 heavy scene ops/frame: 6 fusing (frozen so they stay) + 6 near + damage everywhere
  await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.fx.length=0;const ch=__CH,gi=__GI;const g=G.units[0];
    for(let i=0;i<6;i++){__TD.spawnE('bomb',0);const e=G.en[G.en.length-1];e.x=g.x+(i%3-1)*.25;e.y=g.y+(i<3?-.2:.2);e.blk=g;e.cd=.4;e.frz=999;e.hp=e.maxHp*.5}
    for(let i=0;i<6;i++){__TD.spawnE('bomb',0);const e=G.en[G.en.length-1];const p=ch[Math.max(0,gi-1-i%3)];e.x=p[0]+.5+(i%2)*.2;e.y=p[1]+.5;e.tgt=p;e.frz=999;e.hp=e.maxHp*.7}
    const ty=['imp','fox','golem','bat','archer','serpent','echo'];for(let i=0;i<10;i++){__TD.spawnE(ty[i%ty.length],i);G.en[G.en.length-1].hp*=.6}
    for(let i=0;i<4;i++)G.fx.push({t:'blast',x:g.x+i-2,y:g.y,R:1.3,sd:100+i,l:.3,L:.5});G.paused=false;G.speed=1})()""")
  await pg.wait_for_timeout(150)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1200)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1350)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length,b:__TD.bombs.length})")
  opf=o['ops']/max(1,o['n']);print(name,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  chk(o['b']>=10,f'{name} heavy scene bombs flagged {o}')
  await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/tdboom_{name}_heavy.png')
  # 7 tip never again after reload
  await pg.reload();await pg.wait_for_timeout(1200)
  r=await pg.evaluate("""(async()=>{const G0=__TD.SV;const ids=G0.squad;__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;return {tip:G0.bmTip}})()""")
  chk(r['tip']==1,f'{name} tip saved across reload {r}')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  src=open('src.html').read()
  chk('shadowBlur' not in src.split('function drawBombWarn')[1].split('\n')[0:6].__str__(),'no shadowBlur in bomb warning')
  print('RESULT',len(fails),'failures')
asyncio.run(main())
