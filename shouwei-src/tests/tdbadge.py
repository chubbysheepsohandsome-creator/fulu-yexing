# Enemy trait badges: every normal enemy with a special trait carries one small round badge at its lower left
# (飞 flying / 疗 heals / 射 ranged / 爆 self-destruct / 裂 splits / 甲 heavy armour / 疾 fast), plain enemies, 镜影 shards and bosses none;
# blocked enemies hide it (so it never covers the blocker's block counter); the badge matches the enemy's trait list; it is a pre-rendered sprite (one drawImage per badged enemy per frame,
# device-pixel sized, >= 14 css px), drawn inside the map and on screen, follows the enemy; no Math.random in the
# badge code; the enemy info card shows the same coloured badge chip inside the card; the pre-battle briefing shows
# it on the enemy portrait, inside its row and never over the name; heavy scene < 260 main-canvas 2D calls per
# frame; 3 phone sizes + tablet (rotated portrait included). Screenshots /tmp/tdbadge_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
EXP={'imp':None,'serpent':None,'echo':'裂','shard':None,'fox':'疾','golem':'甲','bat':'飞','shaman':'疗','archer':'射','bomb':'爆'}
TRW={'裂':'碎裂','疾':'速度快','甲':'重甲','飞':'飞行','疗':'治疗','射':'远程','爆':'自爆'}
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__BD=[];window.__REC=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;
  if(k==='drawImage'&&window.__REC&&arguments[0]&&arguments[0].__bdg){const m=this.getTransform(),x=+arguments[1],y=+arguments[2],w=+arguments[3],h=+arguments[4];
   window.__BD.push({g:arguments[0].__bdg,x:(m.a*x+m.c*y+m.e),y:(m.b*x+m.d*y+m.f),w:w*Math.hypot(m.a,m.b),h:h*Math.hypot(m.c,m.d),sw:arguments[0].width})}}
  return o.apply(this,arguments)}}})()"""
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;for(const id of ['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'])S.owned[id]=S.owned[id]||{lv:10,pot:0};
 S.squad=['shuo','shan','yan','ling','qing','jinyuan','xuan','xiuning'].filter(i=>__TD.HC[i]);S.auto=true;S.tut=1;__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
 for(const id of S.squad){let done=false;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]>2){G.dp=99;__TD.deploy(id,c,r);done=true}}
 G.speed=1;G.paused=false;return G.units.length})()"""
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
def inside(a,b,m=0.5):
  return a['x']>=b['x']-m and a['y']>=b['y']-m and a['x']+a['w']<=b['x']+b['w']+m and a['y']+a['h']<=b['y']+b['h']+m
def over(a,b):
  return a['x']<b['x']+b['w']-0.5 and b['x']<a['x']+a['w']-0.5 and a['y']<b['y']+b['h']-0.5 and b['y']<a['y']+a['h']-0.5
async def run(b,name,w,h,first):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  # 1 mapping (once)
  if first:
    m=await pg.evaluate("""(()=>{const o={};for(const k in __TD.ET){const T0=__TD.ET[k],b=__TD.eBadge(T0);o[k]={b:b&&b[1],boss:!!T0.boss,tr:__TD.eTraits?__TD.eTraits(T0):null}}return o})()""")
    for k,v in m.items():
      if v['boss']: chk(v['b'] is None,f'boss {k} has no map badge {v}')
      else:
        chk(k in EXP,f'new enemy type {k} not covered by the test')
        chk(v['b']==EXP.get(k),f'{k} badge {v["b"]} expected {EXP.get(k)}')
        if v['b'] and v['tr'] is not None: chk(any(TRW[v['b']] in t for t in v['tr']),f'{k} badge {v["b"]} matches a listed trait {v["tr"]}')
    src=await pg.evaluate("__TD.eBadge.toString()+__TD.badgeSpr.toString()")
    chk('Math.random' not in src,'badge code uses no Math.random')
  n=await pg.evaluate(SETUP)
  # 2 one of each normal type on the field
  await pg.evaluate("""(()=>{const ty=['imp','fox','golem','bat','shaman','archer','bomb','serpent','echo'];let i=0;window.__SPI=setInterval(()=>{if(i<ty.length){__TD.spawnE(ty[i],i);const e=__TD.G.en[__TD.G.en.length-1];e.hp=e.maxHp=1e6;e.atk=0}i++},260)})()""")
  await pg.wait_for_timeout(3600)
  await pg.evaluate("""(()=>{for(const s of Object.values(__TD.BSPR||{}))s.c.__bdg=s.b[1]})()""")
  # mark sprite canvases: badgeSpr caches canvases; expose via calling it for every badge
  await pg.evaluate("""(()=>{for(const b of __TD.EBG){const o=__TD.badgeSpr(b);o.c.__bdg=b[1]}})()""")
  await pg.evaluate("for(const e of __TD.G.en)e.sp=0");await pg.wait_for_timeout(2600)
  w0=await pg.evaluate("__TD.G.en.filter(e=>!e.dead&&!(e.blk&&!e.blk.dead)&&__TD.eBadge(e.T)).map(e=>__TD.eBadge(e.T)[1]).sort()")
  await pg.evaluate("window.__BD=[];window.__REC=1;window.__N=0;(function f(){window.__N++;if(window.__N<6)requestAnimationFrame(f);else window.__REC=0})()")
  await pg.wait_for_timeout(400)
  r=await pg.evaluate("""(()=>{const G=__TD.G,M=__TD.map,D=__TD.G&&window.devicePixelRatio;const live=G.en.filter(e=>!e.dead);const want=live.filter(e=>!(e.blk&&!e.blk.dead)&&__TD.eBadge(e.T)).map(e=>__TD.eBadge(e.T)[1]).sort();
   return {N:window.__N,bd:window.__BD,want,nb:live.filter(e=>e.blk&&!e.blk.dead&&__TD.eBadge(e.T)).length,live:live.length,M,mw:G.map[0].length*M.T,mh:G.map.length*M.T,dpr:Math.min(2.5,devicePixelRatio)}})()""")
  chk(w0==r['want'],f'{name} field unchanged while recording {w0} {r["want"]}');chk(len(r['want'])>=3 and r['nb']>=1,f'{name} badged enemies on field {r["want"]}, blocked badged (no badge) {r["nb"]}')
  frames=max(1,r['N'])
  per=len(r['bd'])/frames
  chk(r['live']>=8,f'{name} enemies on field {r["live"]}')
  nw=len(r['want']);chk(nw>0 and len(r['bd'])%nw==0 and len(r['bd'])>=nw*3,f'{name} badge draws per frame {per} == badged enemies {len(r["want"])} ({r["want"]})')
  last=r['bd'][-len(r['want']):] if r['want'] else []
  chk(sorted(x['g'] for x in last)==r['want'],f'{name} badge glyphs {[x["g"] for x in last]} vs {r["want"]}')
  M=r['M'];dpr=r['dpr']
  mapr={'x':M['OX'],'y':M['OY'],'w':r['mw'],'h':r['mh']};scr={'x':0,'y':0,'w':M['VW'],'h':M['VH']}
  for x in last:
    a={'x':x['x']/dpr,'y':x['y']/dpr,'w':x['w']/dpr,'h':x['h']/dpr}
    chk(a['w']>=13.9,f'{name} badge {x["g"]} size {a["w"]:.1f} css px >= 14')
    chk(x['sw']>=a['w']*dpr-1,f'{name} badge sprite at device-pixel resolution {x["sw"]} vs {a["w"]*dpr:.0f}')
    chk(inside(a,mapr,2) and inside(a,scr),f'{name} badge {x["g"]} inside map / screen {a} {mapr}')
  # follows the enemy: badge moves with it
  mv=await pg.evaluate("""(async()=>{const G=__TD.G,e=G.en.find(e=>!e.dead&&__TD.eBadge(e.T)&&!e.blk);if(!e)return null;const g=__TD.eBadge(e.T)[1];const rec=()=>new Promise(res=>{window.__BD=[];window.__REC=1;requestAnimationFrame(()=>requestAnimationFrame(()=>{window.__REC=0;res(window.__BD.filter(b=>b.g===g).map(b=>b.x))}))});
   const x0=e.x;const a=await rec();e.x+=1;const b=await rec();e.x=x0;return {a,b,T:__TD.map.T*Math.min(2.5,devicePixelRatio)}})()""")
  if mv:
    import statistics
    d=[bb-aa for aa,bb in zip(sorted(mv['a']),sorted(mv['b']))]
    chk(any(abs(x-mv['T'])<mv['T']*.25 for x in d),f'{name} badge follows its enemy {d} T={mv["T"]}')
  await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(300)
  await pg.screenshot(path=f'/tmp/tdbadge_{name}.png')
  # 3 heavy scene
  await pg.evaluate("""(()=>{const G=__TD.G;G.paused=false;const ty=Object.keys(__TD.ET).filter(k=>!__TD.ET[k].boss);let i=0;window.__SP2=setInterval(()=>{if(i++<22)__TD.spawnE(ty[i%ty.length],i)},150)})()""")
  await pg.wait_for_timeout(4200)
  await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1500)requestAnimationFrame(f)})()")
  await pg.wait_for_timeout(1650)
  o=await pg.evaluate("({ops:__OPS,n:__N,en:__TD.G.en.length})")
  opf=o['ops']/max(1,o['n']);print(name,'units',n,'heavy ops/frame',round(opf),o)
  chk(opf<260,f'{name} heavy-scene ops/frame {opf:.0f} >= 260')
  # 4 enemy card chip
  for k,g in [('golem','甲'),('imp',None),('bat','飞')]:
    c=await pg.evaluate("""(k)=>{const G=__TD.G;let e=G.en.find(e=>!e.dead&&e.T===__TD.ET[k]);if(!e){__TD.spawnE(k,0);e=G.en[G.en.length-1]}__TD.showE(e);const p=document.getElementById('epanel'),q=p.getBoundingClientRect(),c=p.querySelector('.tr .bdg');
     const R=x=>{const r=x.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};return {g:c&&c.textContent,c:c&&R(c),p:R(p),vis:!p.classList.contains('hide'),bg:c&&getComputedStyle(c).backgroundColor}}""",k)
    chk(c['vis'],f'{name} enemy card opens for {k}')
    chk(c['g']==g,f'{name} card chip for {k}: {c["g"]} expected {g}')
    if g: chk(inside(c['c'],c['p']) and c['c']['w']>=14,f'{name} card chip inside card {c}')
  await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(250)
  await pg.screenshot(path=f'/tmp/tdbadge_{name}_card.png')
  await pg.evaluate("clearInterval(window.__SPI);clearInterval(window.__SP2)")
  # 5 briefing: stage with the most badged types
  bf=await pg.evaluate("""(()=>{const S=__TD.STAGES;let best=0,bn=-1;S.forEach((s,i)=>{const t=new Set(s.waves.map(w=>w.type).filter(k=>__TD.eBadge(__TD.ET[k])));if(t.size>bn){bn=t.size;best=i}});
   __TD.startStage(best);__TD.showBrief();const b=document.getElementById('brf');const R=x=>{const r=x.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};
   const rows=[...b.querySelectorAll('.be')].map(e=>{const d=e.querySelector('em.bdg');return {row:R(e),img:R(e.querySelector('img')),name:R(e.querySelector('b')),d:d&&R(d),g:d&&d.textContent}});
   const st=S[best];const want=[...new Set(st.waves.map(w=>w.type))].filter(k=>__TD.eBadge(__TD.ET[k])).length;return {best,want,rows,vis:getComputedStyle(b).display!=='none'}})()""")
  got=[x for x in bf['rows'] if x['d']]
  chk(len(got)==bf['want'] and bf['want']>=3,f'{name} briefing badges {len(got)} == badged types {bf["want"]} (stage {bf["best"]})')
  for x in got:
    chk(inside(x['d'],x['row']),f'{name} briefing badge {x["g"]} inside its row {x}')
    chk(over(x['d'],x['img']),f'{name} briefing badge {x["g"]} sits on the portrait')
    chk(not over(x['d'],x['name']),f'{name} briefing badge {x["g"]} never covers the name')
    chk(x['d']['w']>=12,f'{name} briefing badge size {x["d"]["w"]}')
  await pg.screenshot(path=f'/tmp/tdbadge_{name}_brief.png')
  chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for i,s in enumerate(SIZES): await run(b,*s,i==0)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
