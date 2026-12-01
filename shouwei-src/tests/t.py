import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg=await b.new_page(viewport={'width':844,'height':390},has_touch=True,device_scale_factor=2)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(''+__import__('os').environ.get('TD','file://'+__import__('os').path.abspath('dist/index.html'))+'');await pg.wait_for_timeout(1500)
    await pg.screenshot(path='/tmp/td1.png')
    await pg.evaluate("__TD.SV.sand=99999;__TD.doPull(10)");await pg.wait_for_timeout(2600);await pg.screenshot(path='/tmp/td2.png')
    await pg.evaluate("document.getElementById('pOk').click()")
    await pg.evaluate("__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,8);__TD.startStage(0)")
    await pg.wait_for_timeout(500)
    # auto deploy: place units on valid tiles
    await pg.evaluate("""(()=>{const G=__TD.G;G.dp=99;const ids=__TD.SV.squad;let k=0;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const id=ids[k];if(!id)return;const ch=G.map[r][c];const g=['sword','guard'].includes(HC[id].cls);if((g&&ch==='.'&&c>2&&c<8)||(!g&&ch==='#')){if(!G.units.some(u=>u.c===c&&u.r===r)){__TD.deploy(id,c,r);k++}}}})()""")
    await pg.evaluate("__TD.G.speed=2");await pg.wait_for_timeout(9000);await pg.screenshot(path='/tmp/td3.png')
    await pg.evaluate("__TD.G.units.forEach(u=>{u.sp=u.spMax;__TD.castSkill(u)})");await pg.wait_for_timeout(600);await pg.screenshot(path='/tmp/td4.png')
    for i in range(20):
      over=await pg.evaluate("__TD.G.over");
      if over:break
      await pg.wait_for_timeout(3000)
    await pg.screenshot(path='/tmp/td5.png');print('over',await pg.evaluate("JSON.stringify({life:__TD.G.life,k:__TD.G.killed,t:__TD.G.total,stars:__TD.SV.stars})"))
    print('ERR',errs[:5]);await b.close()
asyncio.run(main())
