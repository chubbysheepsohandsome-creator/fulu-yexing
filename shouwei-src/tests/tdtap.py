import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in [('se',667,375),('pm',932,430),('port',390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=3,is_mobile=True,has_touch=True)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(''+__import__('os').environ.get('TD','file://'+__import__('os').path.abspath('dist/index.html'))+'');await pg.wait_for_timeout(1500)
      await pg.evaluate("__TD.SV.sand=99999;__TD.doPull(10)");await pg.wait_for_timeout(2600);await pg.evaluate("document.getElementById('pOk').click()")
      await pg.evaluate("__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,8);__TD.startStage(0)");await pg.wait_for_timeout(600)
      cdp=await ctx.new_cdp_session(pg)
      async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(50)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(200)
      await pg.evaluate("__TD.G.dp=99")
      ok=0
      for k in range(4):
        cards=await pg.evaluate("[...document.querySelectorAll('.dc:not(.no)')].map(e=>{const R=e.getBoundingClientRect();return [e.dataset.id,R.left+R.width/2,R.top+R.height/2]})")
        if not cards: break
        cid,cx,cy=cards[0]
        await tap(cx,cy)
        t=await pg.evaluate("(id=>{const G=__TD.G;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r))return __TD.tileCenter(c,r);return null})",cid)
        if t: await tap(t[0],t[1])
        ok=await pg.evaluate("__TD.G.units.length")
      await pg.screenshot(path=f'/tmp/tap_{name}.png')
      # bar overlap with map?
      ov=await pg.evaluate("(()=>{const b=document.getElementById('bar').getBoundingClientRect();const L=__TD.tileCenter(0,0),G=__TD.G;const E=__TD.tileCenter(G.map[0].length-1,G.map.length-1);return JSON.stringify({bar:[b.left|0,b.top|0,b.right|0,b.bottom|0],t0:L.map(x=>x|0),tN:E.map(x=>x|0)})})()")
      print(name,'units',ok,ov,errs[:3]);await ctx.close()
    await b.close()
asyncio.run(main())
