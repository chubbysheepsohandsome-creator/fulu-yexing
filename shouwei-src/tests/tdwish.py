# 祈愿页手机化：SE / Pro Max / 竖屏(旋转) / 平板 —— 横幅+两个祈愿按钮免滚动可见、按钮≥44px 不重叠、
# 横幅文字不溢出；抽卡结果卡片+按钮全在屏内不重叠；点空白跳过动画；再抽；星砂不足显示"差 N"且不开抽。
import asyncio,os,sys
from playwright.async_api import async_playwright
SIZES=[('SE',667,375),('ProMax',932,430),('portrait',375,667),('tablet',1024,768)]
fails=[]
def F(m):fails.append(m);print('FAIL',m)
async def boxes(pg,sel):
  return await pg.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent!==null).map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,e.id||e.textContent.trim().slice(0,8)]})",sel)
def inside(b,W,H,tag):
  for x0,y0,x1,y1,n in b:
    if x0<-0.5 or y0<-0.5 or x1>W+0.5 or y1>H+0.5:F(f'{tag}: {n} off screen {[round(x0),round(y0),round(x1),round(y1)]}')
def big(b,tag,m=44):
  for x0,y0,x1,y1,n in b:
    if min(x1-x0,y1-y0)<m-0.5:F(f'{tag}: {n} too small {round(x1-x0)}x{round(y1-y0)}')
def nolap(b,tag):
  for i in range(len(b)):
    for j in range(i+1,len(b)):
      a,c=b[i],b[j]
      if min(a[2],c[2])-max(a[0],c[0])>0.5 and min(a[3],c[3])-max(a[1],c[1])>0.5:F(f'{tag}: {a[4]} overlaps {c[4]}')
async def tap(pg,sel):
  r=await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
  await pg.touchscreen.tap(*r)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for nm,W,H in SIZES:
      pg=await b.new_page(viewport={'width':W,'height':H},has_touch=True,is_mobile=True,device_scale_factor=2)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
      await pg.evaluate("__TD.SV.sand=5000;__TD.home()")
      await tap(pg,'[data-t="wish"]');await pg.wait_for_timeout(400)
      await pg.screenshot(path=f'/tmp/tdwish_{nm}_tab.png')
      t=f'{nm} tab'
      pb=await boxes(pg,'.wp .pbtn');ub=await boxes(pg,'.banner .ups .btn');tb=await boxes(pg,'.tabs .btn')
      if len(pb)!=2:F(f'{t}: pull buttons {len(pb)}')
      inside(pb+ub+tb+await boxes(pg,'.banner,.wp .pity'),W,H,t);big(pb,t);big(ub,t,40);nolap(pb+ub+tb+await boxes(pg,'.wp .pity'),t)
      ov=await pg.evaluate("(()=>{const h=document.getElementById('home'),bt=document.querySelector('.banner .bt');return [h.scrollHeight-h.clientHeight,h.scrollWidth-h.clientWidth,bt.scrollHeight-bt.clientHeight]})()")
      if ov[0]>1 or ov[1]>1:F(f'{t}: home scrolls {ov}')
      if ov[2]>1:F(f'{t}: banner text clipped by {ov[2]}px')
      # UP switch
      await tap(pg,'[data-up="ziwei"]');await pg.wait_for_timeout(200)
      if await pg.evaluate("__TD.SV.up")!='ziwei':F(f'{t}: up chip tap failed')
      # ×10
      s0=await pg.evaluate("__TD.SV.sand");await tap(pg,'.pbtn[data-p="10"]');await pg.wait_for_timeout(500)
      if await pg.evaluate("document.getElementById('pull').classList.contains('hide')"):F(f'{t}: x10 did not open')
      if s0-await pg.evaluate("__TD.SV.sand")<1600-5*150:F(f'{t}: sand not spent')
      # tap blank to skip
      await pg.evaluate("document.getElementById('pull').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
      await pg.wait_for_timeout(450)
      on=await pg.evaluate("[...document.querySelectorAll('#pull .pc')].filter(e=>e.classList.contains('on')).length")
      if on!=10:F(f'{nm} pull: skip revealed {on}/10')
      await pg.screenshot(path=f'/tmp/tdwish_{nm}_pull.png')
      t=f'{nm} pull'
      cb=await boxes(pg,'#pull .pc');bb=await boxes(pg,'#pull .btn');hb=await boxes(pg,'#pull h2,#pull .pfoot small')
      inside(cb+bb+hb,W,H,t);big(bb,t);nolap(cb+bb+hb,t)
      if len(bb)!=2:F(f'{t}: expected 确定+再抽, got {len(bb)}')
      ch=cb[0][3]-cb[0][1]
      if ch<70:F(f'{t}: cards too small {ch}')
      # again
      s1=await pg.evaluate("__TD.SV.sand");await tap(pg,'#pAgain');await pg.wait_for_timeout(300)
      if s1-await pg.evaluate("__TD.SV.sand")<1600-5*150:F(f'{t}: again did not pull')
      await tap(pg,'#pOk');await pg.wait_for_timeout(300)
      if not await pg.evaluate("document.getElementById('pull').classList.contains('hide')"):F(f'{t}: ok did not close')
      if not await pg.evaluate("!!document.querySelector('.wish')"):F(f'{t}: not back on wish tab')
      # single pull: one big card
      await pg.evaluate("__TD.SV.sand=200;__TD.home()");await tap(pg,'.pbtn[data-p="1"]');await pg.wait_for_timeout(700)
      cb=await boxes(pg,'#pull .pc');bb=await boxes(pg,'#pull .btn');inside(cb+bb,W,H,f'{nm} x1');nolap(cb+bb,f'{nm} x1')
      if cb and cb[0][3]-cb[0][1]<150:F(f'{nm} x1: single card small {cb[0][3]-cb[0][1]}')
      if await pg.evaluate("!document.getElementById('pAgain').classList.contains('hide')"):F(f'{nm} x1: 再抽 shown while poor')
      await pg.screenshot(path=f'/tmp/tdwish_{nm}_one.png')
      await tap(pg,'#pOk');await pg.wait_for_timeout(300)
      # poor
      tx=await pg.evaluate("document.querySelector('.pbtn[data-p=\"10\"]').textContent")
      if '差' not in tx:F(f'{nm} poor: no 差 label ({tx})')
      await tap(pg,'.pbtn[data-p="10"]');await pg.wait_for_timeout(300)
      if not await pg.evaluate("document.getElementById('pull').classList.contains('hide')"):F(f'{nm} poor: pull opened')
      if not await pg.evaluate("document.getElementById('toast').classList.contains('on')"):F(f'{nm} poor: no toast')
      if errs:F(f'{nm} pageerror {errs[:3]}')
      await pg.close()
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
