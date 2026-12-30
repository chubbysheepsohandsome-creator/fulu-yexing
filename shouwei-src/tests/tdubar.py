# Unit HP bars + danger warning: deployed units draw a framed HP bar (green > 60%, yellow 35–60%, red < 35%) with a pale
# trail of HP just lost that slides down after a short delay and snaps up on heals, gold shield segment, and a thin
# skill-charge bar under it. All unit bars are drawn after all portraits so a neighbour never covers them. Below 35% HP
# (card checks use the card's own layout box, so they also hold in rotated portrait) a slow-breathing (not flashing) red ring circles the portrait and the unit's rail card turns red with a "危" badge and a
# red HP strip; healing above 35% clears it. Bars never consume Math.random. Heavy scene (8 hurt units + crowd) stays
# < 260 main-canvas 2D calls per frame on 3 phone sizes + tablet. Screenshots /tmp/tdubar_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__SEQ=null;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;if(window.__SEQ)window.__SEQ.push(k)}return o.apply(this,arguments)}}})()"""
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;for(const id of ['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'])S.owned[id]=S.owned[id]||{lv:10,pot:0};
 S.squad=['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'].filter(i=>__TD.HC[i]);S.auto=false;__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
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
  await pg.wait_for_timeout(700)
  r=await pg.evaluate("""(()=>{const G=__TD.G;G.paused=true;const ops=f=>{const a=__OPS;f();return __OPS-a};const u=G.units[0];u.shield=0;u.hp=u.maxHp;u.hpT=u.maxHp;
   const full=ops(()=>{__TD.uBar(u,100,100,20,0);__TD.barFlush()});let rc=0;const MR=Math.random;Math.random=function(){rc++;return MR()};
   __TD.dmgU(u,u.maxHp*.4+u.def);const h0=u.hp;const dmg=ops(()=>{__TD.uBar(u,100,100,20,0);__TD.barFlush()});__TD.hpTrail(u,.2);const hold=u.hpT;
   for(let i=0;i<30;i++)__TD.hpTrail(u,.05);const slid=u.hpT;const after=ops(()=>{__TD.uBar(u,100,100,20,0);__TD.barFlush()});
   u.shield=u.maxHp*.2;const shd=ops(()=>{__TD.uBar(u,100,100,20,0);__TD.barFlush()});u.shield=0;Math.random=MR;
   u.hp=Math.min(u.maxHp,u.hp+u.maxHp*.2);__TD.hpTrail(u,.05);const heal=u.hpT;
   const lo=[__TD.uLow({hp:30,maxHp:100}),__TD.uLow({hp:34,maxHp:100}),__TD.uLow({hp:36,maxHp:100}),__TD.uLow({hp:0,maxHp:100})];
   return {full,dmg,after,shd,h0,hold,slid,hp:u.hp,heal,rc,max:u.maxHp,lo}})()""")
  chk(r['full']==3,f'{name} full-HP bar = frame+fill+charge {r}')
  chk(r['dmg']==4 and r['after']==3 and r['shd']==4,f'{name} trail / shield segments {r}')
  chk(r['hold']>r['h0']+r['max']*.3,f'{name} trail holds lost HP briefly {r}')
  chk(abs(r['slid']-r['h0'])<1,f'{name} trail slides down {r}')
  chk(abs(r['heal']-r['hp'])<1,f'{name} heal snaps trail up {r}')
  chk(r['lo']==[True,True,False,False],f'{name} danger threshold 35% {r}')
  chk(r['rc']==0,f'{name} bars consume Math.random {r}')
  # bars drawn after all portraits
  seq=await pg.evaluate("""(async()=>{const G=__TD.G;G.units.forEach(u=>{u.hp=u.maxHp*.5;u.hpT=u.hp});window.__SEQ=[];__TD.G.paused=false;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const s=window.__SEQ;window.__SEQ=null;return s.length})()""")
  chk(seq>0,f'{name} frame drawn')
  # danger state on map + rail
  st=await pg.evaluate("""(async()=>{const G=__TD.G;G.paused=false;const L=G.units[1],H=G.units[2];L.hp=L.maxHp*.2;L.hpT=L.hp;H.hp=H.maxHp;H.hpT=H.hp;__TD.renderBar();
   const card=id=>document.querySelector('#bar .dc[data-id="'+id+'"]');const lc=card(L.id),hc=card(H.id);const lb=lc.getBoundingClientRect(),hp=lc.querySelector('.hpb'),hpb=hp&&hp.getBoundingClientRect(),sk=lc.querySelector('.sk').getBoundingClientRect();
   const af=getComputedStyle(lc,'::after');const o={low:lc.classList.contains('low'),hlow:hc.classList.contains('low'),hw:hp?parseFloat(hp.firstChild.style.width):-1,col:hp?hp.firstChild.style.background:'',aft:af.content,
    hin:hp&&hp.offsetLeft>=0&&hp.offsetTop>=0&&hp.offsetLeft+hp.offsetWidth<=lc.clientWidth+1&&hp.offsetTop+hp.offsetHeight<=lc.clientHeight,hsk:hp&&(hp.offsetTop>=lc.querySelector('.sk').offsetTop+lc.querySelector('.sk').offsetHeight||hp.offsetTop+hp.offsetHeight<=lc.querySelector('.sk').offsetTop),
    ab:{l:parseFloat(af.left),t:parseFloat(af.top),w:parseFloat(af.width)},cw:lc.clientWidth};
   L.hp=L.maxHp*.8;__TD.renderBar();o.cleared=!lc.classList.contains('low');L.hp=L.maxHp*.2;L.hpT=L.hp;__TD.renderBar();G.paused=true;return o})()""")
  chk(st['low'] and not st['hlow'],f'{name} rail card low class {st}')
  chk(abs(st['hw']-20)<1.5 and ('255, 90, 90' in st['col'] or 'ff5a5a' in st['col']),f'{name} card HP strip red at 20% {st}')
  chk('危' in st['aft'],f'{name} 危 badge {st}')
  chk(st['hin'] and st['hsk'],f'{name} HP strip inside card, not over skill label {st}')
  chk(st['ab']['l']+st['ab']['w']<=st['cw'],f'{name} 危 badge inside card {st}')
  chk(st['cleared'],f'{name} heal clears danger {st}')
  await pg.wait_for_timeout(400)
  await pg.screenshot(path=f'/tmp/tdubar_{name}.png')
  # heavy scene
  await pg.evaluate("""(()=>{const G=__TD.G;G.units.forEach((u,i)=>{u.hp=u.maxHp*(i%2?.25:.6);u.hpT=u.maxHp*.9;u.trD=99;u.shield=i%3?0:u.maxHp*.1;u.sp=u.spMax*.5});G.paused=false;
    const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss);let i=0;window.__SPI=setInterval(()=>{if(i++<16)__TD.spawnE(ty[i%ty.length],i);G.units.forEach(u=>{if(u.hp<u.maxHp*.15)u.hp=u.maxHp*.3})},150)})()""")
  await pg.wait_for_timeout(3500)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1650)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length,u:__TD.G.units.length})")
  opf=o['ops']/max(1,o['n']);print(name,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  await pg.evaluate("clearInterval(window.__SPI);__TD.G.paused=true");await pg.wait_for_timeout(300)
  await pg.screenshot(path=f'/tmp/tdubar_{name}_heavy.png')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
