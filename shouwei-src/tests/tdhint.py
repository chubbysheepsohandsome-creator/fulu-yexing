# Gate: in-battle hints (toast) must not cover the battlefield on phone sizes.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
async def main():
  bad=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in [('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]:
      for n in (4,8):
        ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
        pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_timeout(1200)
        await pg.evaluate("__TD.SV.sand=99999;__TD.doPull(10);__TD.doPull(10)");await pg.wait_for_timeout(2600);await pg.evaluate("document.getElementById('pOk').click()")
        await pg.evaluate(f"__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,{n});__TD.startStage(0)");await pg.wait_for_timeout(600)
        await pg.evaluate("__TD.G.dp=99;__TD.G.paused=true;const c=document.querySelector('.dc:not(.no)');__TD.G.pick={id:c.dataset.id};toast('点地图上发光的格子部署 · 再点一次卡片取消')")
        await pg.wait_for_timeout(400)
        r=await pg.evaluate("""(()=>{const e=document.getElementById('toast'),G=__TD.G,a=__TD.tileCenter(0,0),z=__TD.tileCenter(G.map[0].length-1,G.map.length-1);
          const R=e.getBoundingClientRect();const xs=[a[0],z[0]].sort((p,q)=>p-q),ys=[a[1],z[1]].sort((p,q)=>p-q);const o=__TD.tileCenter(1,1),ts=Math.max(Math.abs(o[0]-a[0]),Math.abs(o[1]-a[1])),hw=ts/2,hh=ts/2;
          const M={l:xs[0]-hw,r:xs[1]+hw,t:ys[0]-hh,b:ys[1]+hh};const ox=Math.max(0,Math.min(R.right,M.r)-Math.max(R.left,M.l)),oy=Math.max(0,Math.min(R.bottom,M.b)-Math.max(R.top,M.t));
          return {ov:Math.round(ox*oy),in:R.left>=-1&&R.top>=-1&&R.right<=innerWidth+1&&R.bottom<=innerHeight+1,cards:document.querySelectorAll('.dc').length,R:[R.left|0,R.top|0,R.right|0,R.bottom|0]}})()""")
        await pg.screenshot(path=f'/tmp/hint_{name}_{n}.png')
        ok=r['ov']<=40 and r['in'] and not errs
        bad+=not ok;print(name,n,'OK' if ok else 'FAIL',r,errs[:2]);await ctx.close()
    await b.close()
  print('RESULT',bad,'failures')
asyncio.run(main())
