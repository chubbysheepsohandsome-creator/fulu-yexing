# 角色详情：在"角色"页点任意角色立即弹出详情卡（不再藏在列表最下方）。卡片完整在屏内、按钮≥44px 互不重叠、
# 操作区不用滚动就能看到；升级后等级/星砂/数值正确变化；‹ › 和左右滑动切换角色；未获得角色显示"去祈愿"；点遮罩或 ✕ 关闭
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('promax',932,430),('portrait',390,844),('tablet',1024,768)]
GEOM="""()=>{const S=document.getElementById('hs');if(S.classList.contains('hide'))return {open:false};
 const vw=innerWidth,vh=innerHeight,c=S.querySelector('.hcard').getBoundingClientRect();
 const inside=r=>r.left>=-1&&r.top>=-1&&r.right<=vw+1&&r.bottom<=vh+1;
 const bs=[...S.querySelectorAll('button')].map(b=>b.getBoundingClientRect());let ov=0;
 for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const a=bs[i],b=bs[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)ov++}
 const small=bs.some(r=>Math.min(r.width,r.height)<43.5);const allin=bs.every(r=>r.left>=c.left-1&&r.right<=c.right+1&&r.top>=c.top-1&&r.bottom<=c.bottom+1);
 const act=S.querySelector('.act').getBoundingClientRect(),inf=S.querySelector('.inf').getBoundingClientRect();
 return {open:true,name:S.querySelector('h2').firstChild.textContent,card:inside(c),ov,small,allin,actVis:act.bottom<=inf.bottom+1&&act.top>=inf.top-1,
  lv:S.querySelector('h2 small').textContent,wish:!!document.getElementById('hsWish'),cw:Math.round(c.width),ch:Math.round(c.height)}}"""
async def tap(pg,sel):
  x,y=await pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
  await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(300)
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(URL);await pg.wait_for_timeout(800)
      await pg.evaluate("__TD.SV.sand=5000;__TD.home()")
      await tap(pg,'[data-t=roster]')
      first=await pg.evaluate("document.querySelector('.hc:not(.lock)').dataset.h")
      await tap(pg,'.hc:not(.lock)')
      g=await pg.evaluate(GEOM);ok=g['open'] and g['card'] and g['ov']==0 and not g['small'] and g['allin'] and g['actVis'] and not g['wish']
      log=[('open',json.dumps(g,ensure_ascii=False),ok)]
      await pg.screenshot(path=f'/tmp/tdhero_{name}_open.png')
      # 升级
      before=await pg.evaluate(f"[__TD.SV.owned['{first}'].lv,__TD.SV.sand]")
      await tap(pg,'#lvUp')
      after=await pg.evaluate(f"[__TD.SV.owned['{first}'].lv,__TD.SV.sand,document.querySelector('#hs h2 small').textContent,!document.getElementById('hs').classList.contains('hide')]")
      o2=after[0]==before[0]+1 and after[1]<before[1] and ('Lv.'+str(after[0])) in after[2] and after[3]
      log.append(('lvup',str(before)+'->'+str(after),o2));ok=ok and o2
      await pg.screenshot(path=f'/tmp/tdhero_{name}_lvup.png')
      # 下一位（按钮）
      await tap(pg,'#hs .nav.nx');n1=await pg.evaluate(GEOM)
      o3=n1['open'] and n1['name']!=g['name'] and n1['card'] and n1['ov']==0;log.append(('next',n1['name'],o3));ok=ok and o3
      # 左滑 = 下一位（真实触摸，旋转屏也按屏幕上的左右）
      cx,cy=await pg.evaluate("(()=>{const r=document.querySelector('#hs .inf').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
      rot=await pg.evaluate("document.body.classList.contains('rot')")
      # 屏幕上"向左"在旋转模式下是 client 坐标的 -y 方向
      s0,s1=((cx,cy+60),(cx,cy-60)) if rot else ((cx+60,cy),(cx-60,cy))
      cdp=await pg.context.new_cdp_session(pg)
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':s0[0],'y':s0[1]}]})
      for k in range(1,7):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':s0[0]+(s1[0]-s0[0])*k/6,'y':s0[1]+(s1[1]-s0[1])*k/6}]})
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
      n2=await pg.evaluate(GEOM);o4=n2['open'] and n2['name'] not in (n1['name'],)
      log.append(('swipe',n2['name'],o4));ok=ok and o4
      # 未获得角色：关掉后点一个锁定卡
      await tap(pg,'#hsX');cl=await pg.evaluate("document.getElementById('hs').classList.contains('hide')")
      log.append(('closeX',cl,cl));ok=ok and cl
      await pg.evaluate("document.querySelector('.hc.lock').scrollIntoView({block:'center'})");await pg.wait_for_timeout(200)
      await tap(pg,'.hc.lock');lk=await pg.evaluate(GEOM)
      o5=lk['open'] and lk['wish'] and lk['card'] and lk['ov']==0 and not lk['small'] and lk['actVis'];log.append(('locked',json.dumps(lk,ensure_ascii=False),o5));ok=ok and o5
      await pg.screenshot(path=f'/tmp/tdhero_{name}_locked.png')
      # 点遮罩关闭
      bx,by=await pg.evaluate("(()=>{const S=document.getElementById('hs').getBoundingClientRect(),c=document.querySelector('#hs .hcard').getBoundingClientRect();const gaps=[[c.left-S.left,(S.left+c.left)/2,(c.top+c.bottom)/2],[S.right-c.right,(c.right+S.right)/2,(c.top+c.bottom)/2],[c.top-S.top,(c.left+c.right)/2,(S.top+c.top)/2],[S.bottom-c.bottom,(c.left+c.right)/2,(c.bottom+S.bottom)/2]].sort((a,b)=>b[0]-a[0]);return [gaps[0][1],gaps[0][2]]})()")
      await pg.touchscreen.tap(bx,by);await pg.wait_for_timeout(300)
      cb=await pg.evaluate("document.getElementById('hs').classList.contains('hide')");log.append(('closeBackdrop',cb,cb));ok=ok and cb
      # 去祈愿 跳转
      await tap(pg,'.hc.lock');await tap(pg,'#hsWish')
      wj=await pg.evaluate("document.getElementById('hs').classList.contains('hide')&&!!document.querySelector('.banner')");log.append(('toWish',wj,wj));ok=ok and wj
      # 编队页点角色仍是加入/移出，不弹详情
      await tap(pg,'[data-t=squad]');await tap(pg,'.hc:not(.lock)')
      sq=await pg.evaluate("document.getElementById('hs').classList.contains('hide')");log.append(('squadNoSheet',sq,sq));ok=ok and sq
      ok=ok and not errs
      for l in log:print(name,*l)
      print(name,'ERR',errs[:2],'OK' if ok else 'FAIL');fails+=0 if ok else 1
      await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
