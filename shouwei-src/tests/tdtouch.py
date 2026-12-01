import asyncio,sys
from playwright.async_api import async_playwright
SRC=sys.argv[1] if len(sys.argv)>1 else ''+__import__('os').environ.get('TD','file://'+__import__('os').path.abspath('dist/index.html'))+''
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1800)
    await pg.screenshot(path=f'/tmp/tt_{name}_home.png')
    cdp=await ctx.new_cdp_session(pg)
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(60)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    async def drag(x0,y0,x1,y1):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y0}]})
        for i in range(1,13):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/12,'y':y0+(y1-y0)*i/12}]});await pg.wait_for_timeout(25)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
    # find stage button / start
    r=await pg.evaluate("(()=>{const b=document.querySelector('[data-s]');if(!b)return null;const R=b.getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2,b.textContent.slice(0,20)]})()")
    print(name,'stagebtn',r)
    if not r:
        # maybe need tab
        t=await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-t]')];return b.map(x=>{const R=x.getBoundingClientRect();return [x.dataset.t,R.left+R.width/2,R.top+R.height/2]})})()")
        print(name,'tabs',t)
        for tt in t:
            if tt[0] in ('stage','stages','battle','war','fight','map'): await tap(tt[1],tt[2]);break
        r=await pg.evaluate("(()=>{const b=document.querySelector('[data-s]');if(!b)return null;const R=b.getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
    if r: await tap(r[0],r[1])
    await pg.wait_for_timeout(800)
    st=await pg.evaluate("!!(window.__TD&&__TD.G)&&!__TD.G.over")
    print(name,'inStage',st)
    await pg.screenshot(path=f'/tmp/tt_{name}_stage.png')
    if st:
        info=await pg.evaluate("""(()=>{const G=__TD.G;const cards=[...document.querySelectorAll('.dc')].map(e=>{const R=e.getBoundingClientRect();return [e.dataset.id,R.left+R.width/2,R.top+R.height/2]});return {cards,dp:G.dp,units:G.units.length}})()""")
        print(name,'cards',len(info['cards']),'dp',info['dp'])
        # find a valid tile center in client coords for first card
        tgt=await pg.evaluate("""(id=>{const G=__TD.G;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(__TD.canPlace&&__TD.canPlace(id,c,r)){const p=__TD.tileCenter?__TD.tileCenter(c,r):null;return {c,r,p}}}return null})""",info['cards'][0][0] if info['cards'] else None)
        print(name,'tgt',tgt)
        await pg.evaluate("__TD.G.dp=99")
        if tgt and tgt.get('p'):
            px,py=tgt['p']
            await drag(info['cards'][0][1],info['cards'][0][2],px,py)
            await pg.wait_for_timeout(400)
            print(name,'units after drag',await pg.evaluate("__TD.G.units.length"))
            await pg.screenshot(path=f'/tmp/tt_{name}_drag.png')
    print(name,'ERR',errs[:4]);await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    await run(b,'land',844,390)
    await run(b,'port',390,844)
    await b.close()
asyncio.run(main())
