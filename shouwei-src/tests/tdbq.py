# Batched HP bars (battery): every enemy / unit HP bar is only queued while drawing, then one flush per group
# fills each colour once (frame -> trail -> HP -> shield -> charge), boss frames/ticks in one stroke, slow drops in one fill.
# Checks: bar cost per flush is constant (5 damaged enemies and 20 damaged enemies cost the same few calls, <= 8;
# 8 units <= 8); the bar is drawn where its enemy is (pixel check on the main canvas); enemy bars are drawn after
# every enemy sprite of the frame (a neighbour's sprite never covers a bar); flushing consumes no Math.random and
# leaves no queued rects; heavy scene (8 units, auto skills, 22 enemies, all damaged) < 225 main-canvas 2D calls
# per frame with bar flushes <= 16 calls per frame, on 3 phone sizes + tablet. Screenshots /tmp/tdbq_<size>.png.
# RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__BF=0;window.__SEQ=null;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;const st=new Error().stack.split('\\n')[2]||'';const bf=/at barFlush /.test(st);if(bf)window.__BF++;if(window.__SEQ)window.__SEQ.push(bf?'B':/at ENEMY_DRAW /.test(st)?'E':'o')}return o.apply(this,arguments)}}})()"""
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;S.auto=true;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:10,pot:0};
 S.squad=['shuo','shan','yan','xuan','qing','shuang','houtu','ziwei'];__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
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
  n=await pg.evaluate(SETUP);chk(n==8,f'{name} deployed 8 ({n})')
  # constant cost per flush
  r=await pg.evaluate("""(()=>{const G=__TD.G;G.paused=true;const ops=f=>{const a=__OPS;f();return __OPS-a};const R=.3*__TD.map.T;
   const mk=k=>{G.en.length=0;for(let i=0;i<k;i++){__TD.spawnE('imp',0);const e=G.en[G.en.length-1];e.hp=e.maxHp*[.8,.4,.15][i%3];e.hpT=e.hp+e.maxHp*.1*(i%2)}return G.en.slice()};
   let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};
   const a=mk(5),o5=ops(()=>{a.forEach((e,i)=>__TD.hpBar(e,R,40+i*30,100));__TD.barFlush()});
   const b=mk(20),o20=ops(()=>{b.forEach((e,i)=>__TD.hpBar(e,R,40+i*30,100));__TD.barFlush()});
   const ou=ops(()=>{G.units.forEach((u,i)=>{u.hp=u.maxHp*[.9,.5,.2][i%3];u.hpT=u.hp+u.maxHp*.1*(i%2);u.shield=i%2?u.maxHp*.1:0;__TD.uBar(u,40+i*40,200,20,0)});__TD.barFlush()});
   const left=ops(()=>__TD.barFlush());Math.random=MR;G.en.length=0;return {o5,o20,ou,left,rc}})()""")
  chk(r['o5']==r['o20'] and r['o20']<=8,f'{name} enemy bar cost does not grow with enemies {r}')
  chk(r['ou']<=8,f'{name} 8 unit bars <= 8 calls {r}')
  chk(r['left']==0,f'{name} flush leaves nothing queued {r}')
  chk(r['rc']==0,f'{name} bars consume no Math.random {r}')
  # bar is drawn at its enemy (pixel check) and after every enemy sprite
  p=await pg.evaluate("""(async()=>{const G=__TD.G,M=__TD.map;let P=null;for(let r=0;r<G.map.length&&!P;r++)for(let c=2;c<G.map[0].length-2&&!P;c++)if(G.dist[r][c]<1e8&&G.units.every(u=>Math.hypot(u.c-c,u.r-r)>1.5))P=[c+.5,r+.5];
   G.en.length=0;G.fx.length=0;__TD.spawnE('imp',0);const e=G.en[0];e.x=P[0];e.y=P[1];e.hp=e.maxHp*.3;e.hpT=e.hp;e.ht=0;G.paused=false;G.speed=0.001;
   __TD.spawnE('imp',0);const e2=G.en[1];e2.x=P[0]+.15;e2.y=P[1]-.35;e2.hp=e2.maxHp*.5;e2.hpT=e2.hp;
   await new Promise(r=>setTimeout(r,300));window.__SEQ=[];await new Promise(r=>requestAnimationFrame(r));window.__SEQ=[];await new Promise(r=>requestAnimationFrame(r));const sq=window.__SEQ;window.__SEQ=null;
   const R=e.T.r*M.T,w=Math.max(R*2.2,M.T*.62),bx=M.OX+e.x*M.T-w*.35,by=M.OY+e.y*M.T-R*1.45+2.5;
   const cv=document.getElementById('cv'),d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height),D=cv.width/M.VW;let hit=0,best=null;
   for(let dy=-8;dy<=8;dy++)for(let dx=-8;dx<=8;dx++){const x=Math.round((bx+dx)*D),y=Math.round((by+dy)*D);if(x<0||y<0||x>=cv.width||y>=cv.height)continue;const i=(y*cv.width+x)*4,R0=d.data[i],G0=d.data[i+1],B0=d.data[i+2];if(R0>220&&G0>85&&G0<140&&B0<100){hit++;best=[R0,G0,B0]}}
   const lastE=sq.lastIndexOf('E'),firstB=sq.indexOf('B',sq.indexOf('E'));const eb=sq.slice(lastE).includes('B');
   return {hit,best,lastE,firstB,eb,len:sq.length,D}})()""")
  chk(p['hit']>0,f'{name} damaged enemy bar (orange at 30%) is drawn at the enemy {p}')
  chk(p['eb'] and p['firstB']>p['lastE'],f'{name} enemy bars drawn after every enemy sprite {p}')
  await pg.screenshot(path=f'/tmp/tdbq_{name}_close.png')
  # heavy scene, all enemies damaged
  await pg.evaluate("""(()=>{const G=__TD.G;G.en.length=0;G.paused=false;G.speed=1;for(const u of G.units)u.sp=u.spMax*(.55+.06*G.units.indexOf(u));
   const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss&&!__TD.ET[k].kid);let i=0;window.__SPI=setInterval(()=>{if(i++<22)__TD.spawnE(ty[i%ty.length],i);for(const e of __TD.G.en)if(e.hp>=e.maxHp)e.hp=e.maxHp*.7},180)})()""")
  await pg.wait_for_timeout(5000)
  await pg.evaluate("window.__OPS=0;window.__BF=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(700);await pg.screenshot(path=f'/tmp/tdbq_{name}.png');await pg.wait_for_timeout(950)
  o=await pg.evaluate("(()=>{clearInterval(window.__SPI);const G=__TD.G;return {ops:__OPS,bf:__BF,n:__N,en:G.en.length,dmg:G.en.filter(e=>e.hp<e.maxHp).length,u:G.units.length}})()")
  opf=o['ops']/max(1,o['n']);bpf=o['bf']/max(1,o['n'])
  print(name,'heavy ops/frame',round(opf),'bar flush ops/frame',round(bpf,1),o)
  chk(o['dmg']>=8,f'{name} heavy scene has many damaged enemies {o}')
  chk(opf<225,f"{name} heavy-scene ops/frame {opf:.0f} >= 225")
  chk(bpf<=16,f'{name} bar flushes {bpf:.1f} calls/frame > 16')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
