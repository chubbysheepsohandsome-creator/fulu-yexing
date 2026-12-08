# 编队页手机化：SE / Pro Max / 竖屏(旋转) / 平板 —— 8 个编队位 + 阵容检查 + 一键编队 + 职业筛选，
# 一屏可见不出屏，按钮≥40px 互不重叠；真实触摸：点卡加入、点编队位移出、满 8 人与仅剩 1 人有提示且不改变；
# 筛选只显示该职业；一键编队含地面阻挡；列表可滚动且操作后保持位置；去祈愿跳转；开战卡栏=编队。
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('SE',667,375),('ProMax',932,430),('portrait',375,667),('tablet',1024,768)]
fails=[]
def F(m):fails.append(m);print('FAIL',m)
GEO="""()=>{const W=innerWidth,H=innerHeight,q=s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,e.dataset.sl||e.dataset.f||e.dataset.e&&'emp'||e.id||e.className]});
 const g=document.querySelector('.sqg').getBoundingClientRect();
 return {W,H,btn:q('.slot,#sqAuto,.flt .btn'),panel:q('.sqp,.sqs'),grid:[g.left,g.top,g.right,g.bottom],
  ell:[...document.querySelectorAll('.sqs div,.slot em,.sqh')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)}}"""
async def tap(pg,sel):
  r=await pg.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
  if not r:F('missing '+sel);return False
  await pg.touchscreen.tap(*r);await pg.wait_for_timeout(120);return True
def ov(a,b):return min(a[2],b[2])-max(a[0],b[0])>1 and min(a[3],b[3])-max(a[1],b[1])>1
async def run(b,tag,w,h):
  pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto('file://'+os.path.abspath('dist/index.html'));await pg.wait_for_timeout(900)
  # own every hero so the list scrolls
  await pg.evaluate("""(()=>{const S=__TD.SV;Object.keys(__TD.HC).forEach((id,i)=>{S.owned[id]=S.owned[id]||{lv:1+i%5,pot:0}});S.squad=['yan','qing','shuo'];__TD.home()})()""")
  await tap(pg,'[data-t="squad"]');await pg.wait_for_timeout(300)
  d=await pg.evaluate(GEO)
  for x in d['btn']+d['panel']:
    if x[0]<-.5 or x[1]<-.5 or x[2]>d['W']+.5 or x[3]>d['H']+.5:F(f'{tag}: off screen {x[4]} {[round(v) for v in x[:4]]}')
  for x in d['btn']:
    if min(x[2]-x[0],x[3]-x[1])<39.5:F(f'{tag}: small {x[4]} {round(x[2]-x[0])}x{round(x[3]-x[1])}')
  bs=d['btn']
  for i in range(len(bs)):
    for j in range(i+1,len(bs)):
      if ov(bs[i],bs[j]):F(f'{tag}: overlap {bs[i][4]} / {bs[j][4]}')
  g=d['grid']
  if g[3]-g[1]<120:F(f'{tag}: grid too short {g}')
  if g[3]>d['H']+.5 or g[2]>d['W']+.5:F(f'{tag}: grid off screen')
  if d['ell']:F(f'{tag}: clipped text {d["ell"]}')
  await pg.screenshot(path=f'/tmp/sq_{tag}.png')
  # scrollable list
  sc=await pg.evaluate("(()=>{const g=document.querySelector('.sqg');return [g.scrollHeight,g.clientHeight]})()")
  if sc[0]<=sc[1]+1:
    vis=await pg.evaluate("(()=>{const g=document.querySelector('.sqg').getBoundingClientRect(),c=[...document.querySelectorAll('.sqg>*')];const r=c[c.length-1].getBoundingClientRect();return r.bottom<=g.bottom+1})()")
    if not vis:F(f'{tag}: grid neither scrollable nor fully visible {sc}')
  elif tag=='tablet':pass
  # add by touch: first non-squad card
  sel=await pg.evaluate("(()=>{const e=document.querySelector('.sqg .hc:not(.in)');e.scrollIntoView({block:'nearest'});return e.dataset.q})()")
  await tap(pg,f'[data-q="{sel}"]')
  sq=await pg.evaluate("__TD.SV.squad")
  if sel not in sq or len(sq)!=4:F(f'{tag}: tap card did not add {sel} {sq}')
  if not await pg.evaluate(f"!!document.querySelector('[data-sl=\"{sel}\"]')"):F(f'{tag}: slot not shown for {sel}')
  if not await pg.evaluate(f"!!document.querySelector('[data-q=\"{sel}\"] .ck')"):F(f'{tag}: check badge missing')
  # remove via slot
  await tap(pg,f'[data-sl="{sel}"]')
  sq=await pg.evaluate("__TD.SV.squad")
  if sel in sq:F(f'{tag}: tap slot did not remove')
  # scroll keeps position
  await pg.evaluate("document.querySelector('.sqg').scrollTop=9999");await pg.wait_for_timeout(100)
  st=await pg.evaluate("document.querySelector('.sqg').scrollTop")
  bot=await pg.evaluate("(()=>{const g=document.querySelector('.sqg').getBoundingClientRect();const c=[...document.querySelectorAll('.sqg .hc:not(.in)')].filter(e=>{const r=e.getBoundingClientRect();return r.top>=g.top&&r.bottom<=g.bottom+1});return c.length?c[c.length-1].dataset.q:null})()")
  if bot:
    await tap(pg,f'[data-q="{bot}"]')
    st2=await pg.evaluate("document.querySelector('.sqg').scrollTop")
    if abs(st2-st)>130:F(f'{tag}: scroll position lost {st}->{st2}')
    await tap(pg,f'[data-sl="{bot}"]')
  # fill to 8 and try a 9th
  await pg.evaluate("__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,8);__TD.home()")
  n9=await pg.evaluate("(()=>{const e=document.querySelector('.sqg .hc:not(.in)');e.scrollIntoView({block:'nearest'});return e.dataset.q})()")
  await tap(pg,f'[data-q="{n9}"]')
  t=await pg.evaluate("[__TD.SV.squad.length,document.getElementById('toast').textContent,document.getElementById('toast').classList.contains('on')]")
  if t[0]!=8 or '已满' not in t[1] or not t[2]:F(f'{tag}: full squad handling {t}')
  if await pg.evaluate("document.querySelectorAll('.slot.emp').length")!=0:F(f'{tag}: empty slot at 8')
  # last one cannot be removed
  await pg.evaluate("__TD.SV.squad=['yan'];__TD.home()")
  await tap(pg,'[data-sl="yan"]')
  t=await pg.evaluate("[__TD.SV.squad.length,document.getElementById('toast').textContent]")
  if t[0]!=1 or '至少' not in t[1]:F(f'{tag}: last member handling {t}')
  if 'wn' not in await pg.evaluate("document.querySelector('.sqs').innerHTML"):F(f'{tag}: no warning for 1-hero squad')
  # filter
  await tap(pg,'[data-f="guard"]')
  cl=await pg.evaluate("[...document.querySelectorAll('.sqg .hc')].map(e=>__TD.HC[e.dataset.q].cls)")
  if not cl or any(c!='guard' for c in cl):F(f'{tag}: filter guard shows {cl}')
  await pg.screenshot(path=f'/tmp/sq_{tag}_f.png')
  await tap(pg,'[data-f="all"]')
  # auto squad
  await tap(pg,'#sqAuto')
  r=await pg.evaluate("(()=>{const s=__TD.SV.squad,c=__TD.sqCheck(s);return [s.length,c.gr,c.n('medic'),new Set(s).size,document.querySelectorAll('.slot:not(.emp)').length]})()")
  if r[0]!=8 or r[1]<2 or r[2]<1 or r[3]!=8 or r[4]!=8:F(f'{tag}: auto squad {r}')
  await pg.screenshot(path=f'/tmp/sq_{tag}_auto.png')
  # only 3 owned: wish tile works
  await pg.evaluate("(()=>{const S=__TD.SV;S.owned={yan:{lv:1,pot:0},qing:{lv:1,pot:0},shuo:{lv:1,pot:0}};S.squad=['yan'];__TD.home()})()")
  await tap(pg,'#sqAuto')
  if await pg.evaluate("__TD.SV.squad.length")!=3:F(f'{tag}: auto with 3 owned')
  await tap(pg,'#sqWish');await pg.wait_for_timeout(200)
  if not await pg.evaluate("!!document.querySelector('.wish')"):F(f'{tag}: 去祈愿 did not open wish')
  # battle bar matches squad
  await pg.evaluate("__TD.startStage(0)");await pg.wait_for_timeout(400)
  bar=await pg.evaluate("[...document.querySelectorAll('#bar .dc')].map(e=>e.dataset.id)")
  sq=await pg.evaluate("__TD.SV.squad")
  if bar!=sq:F(f'{tag}: bar {bar} != squad {sq}')
  if errs:F(f'{tag}: pageerror {errs[:3]}')
  await pg.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES:await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
