# 结算界面手机化：SE / Pro Max / 竖屏(旋转) / 平板 —— 胜利与失败结算卡整卡在屏内、不滚动不裁切；
# 星级与达成条件一致；战斗数据（部署角色的伤害/治疗/承伤、MVP）有数据；失败时有击退进度和提示；
# 按钮≥44px 不重叠，下一关/再来一次/升级角色/返回 真实触摸可用。
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('SE',667,375),('ProMax',932,430),('portrait',375,667),('tablet',1024,768)]
fails=[]
def F(m):fails.append(m);print('FAIL',m)
DEP="""(()=>{const G=__TD.G;G.dp=99;const ids=__TD.SV.squad;let k=0;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const id=ids[k];if(!id)return;const g=['sword','guard'].includes(__TD.HC[id].cls);if(__TD.canPlace&&__TD.canPlace(id,c,r)&&!G.units.some(u=>u.c===c&&u.r===r)){__TD.deploy(id,c,r);k++}}})()"""
CHK="""()=>{const r=document.getElementById('res'),c=r.querySelector('.rc'),R=c.getBoundingClientRect(),W=innerWidth,H=innerHeight;
 const bs=[...r.querySelectorAll('.btn')].map(b=>{const q=b.getBoundingClientRect();return [q.left,q.top,q.right,q.bottom,b.id]});
 const rr=r.querySelector('.rr').getBoundingClientRect();let clip=0;r.querySelectorAll('.rr>*').forEach(e=>{const q=e.getBoundingClientRect();if(q.bottom>rr.bottom+1&&q.right>rr.right+1||q.bottom>rr.bottom+1&&!(window.__ROT))clip++});
 const rl=r.querySelector('.rl');
 return {card:[R.left,R.top,R.right,R.bottom],W,H,bs,clip,sc:[c.scrollHeight-c.clientHeight,rl.scrollHeight-rl.clientHeight,r.querySelector('.rr').scrollHeight-r.querySelector('.rr').clientHeight],
  stars:r.querySelectorAll('.rs i.on').length,ok:r.querySelectorAll('.rq li.ok').length,rows:r.querySelectorAll('.rh').length,mvp:r.querySelectorAll('.rh em').length,tips:r.querySelectorAll('.tip p').length,
  txt:[...r.querySelectorAll('.ri small')].map(e=>e.textContent),ell:[...r.querySelectorAll('.ri small,.tip p,.rq li')].filter(e=>e.scrollWidth>e.clientWidth+1).length}}"""
async def tap(pg,sel):
  r=await pg.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
  if not r:F('missing '+sel);return
  await pg.touchscreen.tap(*r)
def check(d,tag):
  x0,y0,x1,y1=d['card']
  if x0<-.5 or y0<-.5 or x1>d['W']+.5 or y1>d['H']+.5:F(f'{tag}: card off screen {[round(v) for v in d["card"]]}')
  if max(d['sc'])>1:F(f'{tag}: scroll/clip {d["sc"]}')
  for b in d['bs']:
    if min(b[2]-b[0],b[3]-b[1])<43.5:F(f'{tag}: {b[4]} small {round(b[2]-b[0])}x{round(b[3]-b[1])}')
    if b[0]<-.5 or b[1]<-.5 or b[2]>d['W']+.5 or b[3]>d['H']+.5:F(f'{tag}: {b[4]} off screen')
  bs=d['bs']
  for i in range(len(bs)):
    for j in range(i+1,len(bs)):
      a,c=bs[i],bs[j]
      if min(a[2],c[2])-max(a[0],c[0])>.5 and min(a[3],c[3])-max(a[1],c[1])>.5:F(f'{tag}: {a[4]} overlaps {c[4]}')
async def battle(pg,sid,win,leaks=0):
  await pg.evaluate(f"__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,8);__TD.startStage({sid})");await pg.wait_for_timeout(200)
  await pg.evaluate(DEP)
  await pg.evaluate("(()=>{for(let i=0;i<500&&!__TD.G.over;i++)__TD.update(.05)})()")
  if win:await pg.evaluate(f"(()=>{{const G=__TD.G;if(G.over)return;G.leak={leaks};G.q.forEach(w=>w.left=0);G.en=[];__TD.update(.01)}})()")
  else:await pg.evaluate("(()=>{const G=__TD.G;if(G.over)return;G.life=0;G.leak=Math.max(G.leak,3);G.leakT.bat=(G.leakT.bat||0)+2;__TD.update(.01)})()")
  # end-of-battle finale (~1.4 s) runs before the result card
  await pg.wait_for_function("__TD.G&&__TD.G.over",timeout=5000);await pg.wait_for_timeout(1000)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for nm,W,H in SIZES:
      pg=await b.new_page(viewport={'width':W,'height':H},has_touch=True,is_mobile=True,device_scale_factor=2)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
      await pg.evaluate("__TD.SV.sand=99999;__TD.doPull(10)");await pg.wait_for_timeout(300);await pg.evaluate("document.getElementById('pOk')&&document.getElementById('pOk').click()")
      for leaks,stars in ((0,3),(2,2),(4,1)):
        await battle(pg,0,True,leaks);d=await pg.evaluate(CHK);t=f'{nm} win{stars}'
        await pg.screenshot(path=f'/tmp/shots/tdres_{nm}_win{stars}.png')
        check(d,t)
        if d['stars']!=stars or d['ok']!=stars:F(f'{t}: stars {d["stars"]} ok {d["ok"]}')
        if d['rows']<1 or d['mvp']!=1:F(f'{t}: rows {d["rows"]} mvp {d["mvp"]}')
        if not any('伤害' in s and not s.startswith('伤害 0') for s in d['txt']):F(f'{t}: no damage recorded {d["txt"]}')
        if d['ell']:F(f'{t}: {d["ell"]} text lines clipped')
        if stars<3 and d['tips']<1:F(f'{t}: no tip')
      # 下一关
      await tap(pg,'#rA');await pg.wait_for_timeout(300)
      if await pg.evaluate("__TD.G&&__TD.G.st.id")!=1:F(f'{nm}: 下一关 did not start 1-2')
      # lose
      await battle(pg,1,False);d=await pg.evaluate(CHK);t=f'{nm} lose'
      await pg.screenshot(path=f'/tmp/shots/tdres_{nm}_lose.png');check(d,t)
      if d['stars']!=0 or d['tips']<1:F(f'{t}: stars {d["stars"]} tips {d["tips"]}')
      if d['ell']:F(f'{t}: {d["ell"]} text lines clipped')
      ids=[x[4] for x in d['bs']]
      if 'rU' not in ids:F(f'{t}: no 升级角色 button {ids}')
      await tap(pg,'#rA');await pg.wait_for_timeout(300)
      if await pg.evaluate("__TD.G&&__TD.G.st.id")!=1:F(f'{nm}: 再来一次 wrong stage')
      await battle(pg,1,False)
      await tap(pg,'#rU');await pg.wait_for_timeout(400)
      if await pg.evaluate("document.getElementById('hs').classList.contains('hide')||!!__TD.G"):F(f'{nm}: 升级角色 did not open hero sheet')
      await pg.screenshot(path=f'/tmp/shots/tdres_{nm}_up.png')
      await pg.evaluate("document.getElementById('hs').classList.add('hide')")
      await battle(pg,0,True,0);await tap(pg,'#rB');await pg.wait_for_timeout(300)
      if await pg.evaluate("!!__TD.G||document.getElementById('home').classList.contains('hide')"):F(f'{nm}: 返回 did not go home')
      if errs:F(f'{nm}: pageerror {errs[:3]}')
      await pg.close()
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
