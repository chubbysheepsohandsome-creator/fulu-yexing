# Safe-area (notch / Dynamic Island / home indicator): on notched iPhones in landscape the battle map, the card rail,
# the HUD and every battle card stay out of the safe-area insets (emulated with CDP Emulation.setSafeAreaInsetsOverride):
# map inside the safe rect and never under the rail, rail cards all visible (no hidden overflow), inside the safe rect,
# never overlapping each other or the HUD; HUD buttons inside the safe rect; home top bar inside it; real touch
# tap-to-deploy lands on the tapped tile; unit card, enemy card, pause menu, briefing and result card inside the safe
# rect; with no insets the layout is exactly the old one (667x375, 932x430, 1024x768, rotated 390x844).
# iPhone 15 Pro / 15 Pro Max / 13 mini landscape, rotated portrait with insets, tablet with a home indicator.
# Screenshots /tmp/tdsafe_<name>_*.png. RESULT 0 failures.
import asyncio,os,json
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
CFG=[('i15p',852,393,dict(left=59,right=59,top=0,bottom=21)),('i15pm',932,430,dict(left=59,right=59,top=0,bottom=21)),
     ('mini',812,375,dict(left=50,right=50,top=0,bottom=21)),('port',393,852,dict(left=0,right=0,top=59,bottom=34)),
     ('pad',1024,768,dict(left=0,right=0,top=24,bottom=20))]
PLAIN=[('se',667,375),('pm',932,430),('tab',1024,768),('rot',390,844)]
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
SAFE="""(ins=>{const W=innerWidth,H=innerHeight,s={l:ins.left,t:ins.top,r:W-ins.right,b:H-ins.bottom};
 const R=e=>{const q=e.getBoundingClientRect();return {l:q.left,t:q.top,r:q.right,b:q.bottom,w:q.width,h:q.height,id:e.id||e.className}};
 const inS=q=>q.l>=s.l-1&&q.t>=s.t-1&&q.r<=s.r+1&&q.b<=s.b+1;const ov=(a,b)=>Math.max(0,Math.min(a.r,b.r)-Math.max(a.l,b.l))*Math.max(0,Math.min(a.b,b.b)-Math.max(a.t,b.t));
 window.__S={s,R,inS,ov};return s})"""
BATTLE="""(()=>{const S=__TD.SV;S.sand=99999;S.auto=false;S.autoLay=false;S.tut=1;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:20,pot:0};
 S.squad=['yan','qing','shuo','xuan','ling','shan','shuang','ziwei'].filter(id=>__TD.HC[id]);__TD.startStage(8);const G=__TD.G;G.paused=true;G.dp=99;return S.squad.length})()"""
GEO="""(()=>{const {s,R,inS,ov}=window.__S,M=__TD.map,G=__TD.G,SA=__TD.SA,C=G.map[0].length,Rw=G.map.length;
 const a=__TD.toClient(M.OX,M.OY),b=__TD.toClient(M.OX+M.T*C,M.OY+M.T*Rw);const mp={l:Math.min(a[0],b[0]),t:Math.min(a[1],b[1]),r:Math.max(a[0],b[0]),b:Math.max(a[1],b[1])};
 const cards=[...document.querySelectorAll('#bar .dc')].map(R),hud=[...document.querySelectorAll('#hud button,#hud .pill,#hud > div > *')].filter(e=>{const q=e.getBoundingClientRect();return q.width>0&&q.height>0&&getComputedStyle(e).visibility!=='hidden'}).map(R);
 let co=0,ch=0,cm=0;for(let i=0;i<cards.length;i++){for(let j=i+1;j<cards.length;j++)co+=ov(cards[i],cards[j]);for(const h of hud)ch+=ov(cards[i],h);cm+=ov(cards[i],mp)}
 const bar=document.getElementById('bar');
 return {mapIn:inS(mp),mp,cardsIn:cards.every(inS),nc:cards.length,co:Math.round(co),ch:Math.round(ch),cm:Math.round(cm),hudIn:hud.every(inS),badHud:hud.filter(q=>!inS(q)).map(q=>q.id).slice(0,3),
   ovf:bar.scrollHeight>bar.clientHeight+1||bar.scrollWidth>bar.clientWidth+1,T:M.T,SA}})()"""
PANEL="""(sel=>{const {inS,R}=window.__S;const p=document.querySelector(sel);if(!p||p.classList.contains('hide')||!p.getBoundingClientRect().width)return null;
 const inner=p.querySelector('.bc,.rc,.pc')||p;const bs=[...p.querySelectorAll('button')].filter(b=>b.getBoundingClientRect().width>0).map(R);
 const box=(p.id==='upanel'||p.id==='epanel')?R(p):R(inner);return {in:inS(box),btn:bs.every(inS),bad:bs.filter(b=>!inS(b)).map(b=>b.id).slice(0,3),box}})"""
async def setins(ctx,pg,ins):
  cdp=await ctx.new_cdp_session(pg);await cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':ins});return cdp
async def run(b,name,w,h,ins):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await setins(ctx,pg,ins);await pg.goto(SRC);await pg.wait_for_timeout(1200)
  await pg.evaluate(SAFE,ins)
  # home top bar
  r=await pg.evaluate("""(()=>{const {inS,R,s}=window.__S;const bs=[...document.querySelectorAll('#home .top button')].map(R).filter(q=>q.w>0);return {n:bs.length,ok:bs.every(inS),bad:bs.filter(q=>!inS(q)).map(q=>q.id+'@'+Math.round(q.l)+','+Math.round(q.t))}})()""")
  chk(r['n']>=5 and r['ok'],f'{name}: home top bar inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_home.png')
  n=await pg.evaluate(BATTLE);await pg.wait_for_timeout(500)
  sa=(await pg.evaluate("__TD.SA")) or {}
  chk(sum(sa.values())>0,f'{name}: game reads the insets {sa}')
  g=await pg.evaluate(GEO);await pg.screenshot(path=f'/tmp/tdsafe_{name}_battle.png')
  chk(g['mapIn'],f'{name}: map inside the safe area {g["mp"]} {g["SA"]}')
  chk(g['nc']==n and g['cardsIn'] and not g['ovf'],f'{name}: all {n} rail cards visible and inside the safe area {g}')
  chk(g['co']==0 and g['ch']==0 and g['cm']==0,f'{name}: rail cards never overlap each other / HUD / map {g}')
  chk(g['hudIn'],f'{name}: HUD inside the safe area {g["badHud"]}')
  chk(g['T']>=24,f'{name}: tiles still big enough to tap ({g["T"]})')
  # real touch tap-to-deploy on a tile near the left edge (closest to the notch)
  tile=await pg.evaluate("""(()=>{const G=__TD.G;let best=null;for(let c=0;c<G.map[0].length&&!best;c++)for(let r=0;r<G.map.length&&!best;r++)if(__TD.canPlace('shuo',c,r))best=[c,r];return {t:best,p:__TD.tileCenter(best[0],best[1])}})()""")
  cc=await pg.evaluate("(()=>{const R=document.querySelector('.dc[data-id=shuo]').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
  await pg.touchscreen.tap(*cc);await pg.wait_for_timeout(300);await pg.touchscreen.tap(*tile['p']);await pg.wait_for_timeout(400)
  u=await pg.evaluate("(()=>{const u=__TD.G.units.find(u=>u.id==='shuo');return u?[u.c,u.r]:null})()")
  chk(u==tile['t'],f'{name}: real tap-to-deploy lands on the tapped tile {u} vs {tile["t"]}')
  await pg.evaluate("__TD.G.units.forEach(u=>u.uw=0)")
  # unit card
  await pg.touchscreen.tap(*tile['p']);await pg.wait_for_timeout(450)
  r=await pg.evaluate(PANEL,'#upanel');chk(r and r['in'] and r['btn'],f'{name}: unit card inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_unit.png')
  await pg.touchscreen.tap(*tile['p']);await pg.wait_for_timeout(300)
  # enemy card
  ep=await pg.evaluate("""(()=>{const G=__TD.G;__TD.spawnE('golem',0);const e=G.en[G.en.length-1];let p=null;for(let r=0;r<G.map.length&&!p;r++)for(let c=0;c<G.map[0].length&&!p;c++)if(G.dist[r][c]<1e8&&G.dist[r][c]>2&&!G.units.some(u=>Math.abs(u.c-c)+Math.abs(u.r-r)<2))p=[c,r];e.x=p[0]+.5;e.y=p[1]+.5;e.hp=e.maxHp=1e6;return __TD.toClient(...__TD.eScreen(e))})()""")
  await pg.wait_for_timeout(300);await pg.touchscreen.tap(*ep);await pg.wait_for_timeout(450)
  r=await pg.evaluate(PANEL,'#epanel');chk(r and r['in'] and r['btn'],f'{name}: enemy card inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_enemy.png')
  await pg.evaluate("(()=>{__TD.G.en.length=0;__TD.G.selE=null})()");await pg.wait_for_timeout(300)
  # pause menu by touch
  await pg.evaluate("__TD.G.paused=false")
  bp=await pg.evaluate("(()=>{const R=document.getElementById('bPause').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
  await pg.touchscreen.tap(*bp);await pg.wait_for_timeout(400)
  r=await pg.evaluate(PANEL,'#pm');chk(r and r['btn'],f'{name}: pause menu buttons inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_pause.png')
  gp=await pg.evaluate("(()=>{const R=document.getElementById('pmGo').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
  await pg.touchscreen.tap(*gp);await pg.wait_for_timeout(300)
  # briefing
  await pg.evaluate("__TD.showBrief()");await pg.wait_for_timeout(400)
  r=await pg.evaluate(PANEL,'#brf');chk(r and r['in'] and r['btn'],f'{name}: briefing inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_brief.png')
  gp=await pg.evaluate("(()=>{const R=document.getElementById('brGo').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
  await pg.touchscreen.tap(*gp);await pg.wait_for_timeout(300)
  # result card
  await pg.evaluate("(()=>{const G=__TD.G;G.paused=false;G.leak=0;G.q.forEach(w=>w.left=0);G.en=[];__TD.update(.01)})()");await pg.wait_for_function("__TD.G.over",timeout=5000);await pg.wait_for_timeout(900)
  r=await pg.evaluate(PANEL,'#res');chk(r and r['in'] and r['btn'],f'{name}: result card inside the safe area {r}')
  await pg.screenshot(path=f'/tmp/tdsafe_{name}_res.png')
  chk(not errs,f'{name}: pageerror {errs[:2]}')
  await ctx.close()
async def plain(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200);await pg.evaluate(BATTLE);await pg.wait_for_timeout(300)
  r=await pg.evaluate("""(()=>{const G=__TD.G,M=__TD.map,R=G.map.length,C=G.map[0].length,VW=M.VW,VH=M.VH;const side=document.body.classList.contains('side');
   const SW=side?Math.ceil(Math.min(__TD.SV.squad.length,2)*70+16):0,BOT=side?10:96,T=Math.floor(Math.min((VW-24-SW)/C,(VH-48-BOT)/R));
   return {now:[M.OX,M.OY,M.T],old:[Math.round((VW-SW-T*C)/2),Math.round(48+Math.max(0,(VH-48-BOT-T*R)/2)),T],SA:__TD.SA,bw:document.getElementById('bar').offsetWidth,side}})()""")
  chk(r['now']==r['old'],f'{name}: no insets -> layout unchanged {r}')
  chk((not r['side']) or abs(r['bw']-146)<1,f'{name}: no insets -> side rail width unchanged {r}')
  chk(not errs,f'{name}: pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for c in CFG: await run(b,*c)
    for c in PLAIN: await plain(b,*c)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
