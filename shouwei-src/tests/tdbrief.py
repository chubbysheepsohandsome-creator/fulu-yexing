# 战前情报：从关卡页进入先弹出情报卡（本关全部妖物 ×数量 + 特性、❤/批次/入口出口/三星条件、应对与编队提醒），
# 卡片在 3 种手机尺寸 + 平板上完整可见、不滚动、名字不截断，按钮 ≥44px 不重叠；情报期间战斗暂停、HUD 点不到；
# 真实触摸点「出战」开始计时；「调整编队」回编队页；重新开始/直接 startStage 不弹；新存档 1-1 走新手引导不弹
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('promax',932,430),('portrait',390,844),('tablet',1024,768)]
fails=[]
def chk(c,m):
  if not c: fails.append(m);print('FAIL',m)
GEOM="""()=>{const b=document.getElementById('brf');if(!b||b.classList.contains('hide'))return null;const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};
 const c=b.querySelector('.bc');const btn=[...b.querySelectorAll('.btn')].map(R);const names=[...b.querySelectorAll('.be b')];
 const clip=names.some(n=>n.scrollWidth>n.clientWidth+1)||[...b.querySelectorAll('.bt p,.bh h2')].some(n=>n.scrollWidth>n.clientWidth+1);
 const p=document.getElementById('bPause').getBoundingClientRect();const top=document.elementFromPoint(p.left+p.width/2,p.top+p.height/2);
 return {card:R(c),scroll:c.scrollHeight>c.clientHeight+1,list:(()=>{const l=b.querySelector('.bl');return l.scrollHeight>l.clientHeight+1})(),btn,clip,n:names.length,hudBlocked:b.contains(top),vw:innerWidth,vh:innerHeight}}"""
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  cdp=await ctx.new_cdp_session(pg)
  async def tap(x,y):
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(60)
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
  async def tapSel(sel):
    r=await pg.evaluate(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}})()");await tap(*r)
  await pg.goto(URL);await pg.wait_for_timeout(800)
  for sid in (1,5,10,17):
    await pg.evaluate("(n)=>{const S=__TD.SV;S.tut=1;S.stars={};for(let i=0;i<n;i++)S.stars[i]=2;__TD.home()}",sid);await pg.wait_for_timeout(250)
    await tapSel('.stg.cur');await pg.wait_for_timeout(400)
    g=await pg.evaluate(GEOM);tag=f'{name} stage{sid}'
    chk(g is not None,tag+': no briefing');
    if not g: continue
    exp=await pg.evaluate("(id)=>new Set(__TD.G.st.waves.map(w=>w.type)).size",sid)
    vw,vh=g['vw'],g['vh'];rot=vh>vw*1.1
    W,H=(vh,vw) if rot else (vw,vh)
    c=g['card']
    on=c[0]>=-1 and c[1]>=-1 and c[2]<=vw+1 and c[3]<=vh+1
    chk(on,f'{tag}: card off screen {c}')
    chk(not g['scroll'] and not g['list'],f'{tag}: needs scrolling')
    chk(not g['clip'],f'{tag}: text clipped')
    chk(g['n']==exp,f'{tag}: enemy types {g["n"]}!={exp}')
    B=g['btn'];chk(all(min(x[2]-x[0],x[3]-x[1])>=44 for x in B),f'{tag}: small button {B}')
    chk(not(B[0][0]<B[1][2] and B[1][0]<B[0][2] and B[0][1]<B[1][3] and B[1][1]<B[0][3]),f'{tag}: buttons overlap')
    chk(g['hudBlocked'],f'{tag}: HUD tappable under briefing')
    t0=await pg.evaluate("__TD.G.t");await pg.wait_for_timeout(1200);t1=await pg.evaluate("[__TD.G.t,__TD.G.paused,__TD.G.en.length]")
    chk(t1[0]==t0 and t1[1] and t1[2]==0,f'{tag}: battle ran during briefing {t0} {t1}')
    await pg.screenshot(path=f'/tmp/tdbrief_{name}_{sid}.png')
    await tapSel('#brGo');await pg.wait_for_timeout(900)
    r=await pg.evaluate("[document.getElementById('brf').classList.contains('hide'),__TD.G.paused,__TD.G.t]")
    chk(r[0] and not r[1] and r[2]>0.3,f'{tag}: 出战 did not start {r}')
  # 调整编队
  await pg.evaluate("__TD.home()");await pg.wait_for_timeout(200);await tapSel('.stg.cur');await pg.wait_for_timeout(300)
  await tapSel('#brSq');await pg.wait_for_timeout(300)
  r=await pg.evaluate("[!!__TD.G,!!document.querySelector('.sqT'),document.getElementById('brf').classList.contains('hide')]")
  chk(not r[0] and r[1] and r[2],f'{name}: 调整编队 failed {r}')
  # restart / direct startStage: no briefing
  await pg.evaluate("__TD.startStage(3)");await pg.wait_for_timeout(300)
  chk(await pg.evaluate("document.getElementById('brf').classList.contains('hide')&&!__TD.G.paused"),f'{name}: briefing on direct start')
  # fresh save 1-1: tutorial, no briefing
  await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1000)
  await pg.evaluate("__TD.home()");await pg.wait_for_timeout(200);await tapSel('.stg.cur');await pg.wait_for_timeout(400)
  r=await pg.evaluate("[document.getElementById('brf').classList.contains('hide'),__TD.tut!==null]")
  chk(r[0] and r[1],f'{name}: fresh 1-1 should show tutorial not briefing {r}')
  chk(not errs,f'{name} pageerror {errs[:3]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for n,w,h in SIZES: await run(b,n,w,h)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
