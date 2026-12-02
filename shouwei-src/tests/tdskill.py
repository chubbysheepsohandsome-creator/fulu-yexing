# Deployed cards act as skill buttons: tap (charging) -> unit panel next to the rail, never over cards;
# tap again -> closes; tap when ready -> skill fires. Real touch taps on 3 phone sizes + tablet.
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
      await pg.evaluate("""(()=>{const S=__TD.SV;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:1,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];S.auto=false;__TD.startStage(0);const G=__TD.G;G.paused=true;G.dp=99;
        let a=null,g=null;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(!a&&r===0&&__TD.canPlace('yan',c,r))a=[c,r];if(!g&&__TD.canPlace('shuo',c,r))g=[c,r]}
        __TD.deploy('yan',a[0],a[1]);__TD.deploy('shuo',g[0],g[1])})()""")
      await pg.wait_for_timeout(500)
      card=lambda id: pg.evaluate(f"(()=>{{const e=document.querySelector('.dc[data-id={id}]');const R=e.getBoundingClientRect();return {{x:R.left+R.width/2,y:R.top+R.height/2,cls:e.className,sk:(e.querySelector('.sk')||{{}}).textContent||''}}}})()")
      c=await card('yan')
      ok1='dep' in c['cls'] and '蓄力' in c['sk']
      await pg.touchscreen.tap(c['x'],c['y']);await pg.wait_for_timeout(250)
      pan=await pg.evaluate("""(()=>{const p=document.getElementById('upanel');if(p.classList.contains('hide'))return null;const P=p.getBoundingClientRect();let ov=0;
        document.querySelectorAll('.dc').forEach(d=>{const R=d.getBoundingClientRect();ov+=Math.max(0,Math.min(P.right,R.right)-Math.max(P.left,R.left))*Math.max(0,Math.min(P.bottom,R.bottom)-Math.max(P.top,R.top))});
        const hud=document.getElementById('hud').getBoundingClientRect();return {ov:Math.round(ov),in:P.left>=-1&&P.top>=-1&&P.right<=innerWidth+1&&P.bottom<=innerHeight+1,sel:__TD.G.selU&&__TD.G.selU.id}})()""")
      await pg.screenshot(path=f'/tmp/tdskill_{name}_panel.png')
      ok2=bool(pan) and pan['ov']==0 and pan['in'] and pan['sel']=='yan'
      await pg.touchscreen.tap(c['x'],c['y']);await pg.wait_for_timeout(250)
      ok3=await pg.evaluate("document.getElementById('upanel').classList.contains('hide')")
      await pg.evaluate("__TD.G.units.forEach(u=>u.sp=u.spMax)");await pg.wait_for_timeout(450)
      c=await card('yan');ok4='rdy' in c['cls'] and c['sk']=='释放'
      await pg.screenshot(path=f'/tmp/tdskill_{name}_ready.png')
      await pg.touchscreen.tap(c['x'],c['y']);await pg.wait_for_timeout(100)
      st=await pg.evaluate("(()=>{const u=__TD.G.units.find(u=>u.id==='yan');return {sp:u.sp,fx:__TD.G.fx.filter(f=>f.t==='name').length,panel:!document.getElementById('upanel').classList.contains('hide')}})()")
      ok5=st['sp']==0 and st['fx']>=1 and not st['panel']
      await pg.evaluate("__TD.G.paused=false");await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/tdskill_{name}_cast.png')
      # fresh cards still deploy by tap after all this (no state left behind)
      n0=await pg.evaluate("__TD.G.units.length");c=await card('ling')
      await pg.touchscreen.tap(c['x'],c['y']);await pg.wait_for_timeout(150)
      t=await pg.evaluate("(()=>{const G=__TD.G;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace('ling',c,r))return __TD.tileCenter(c,r)})()")
      await pg.touchscreen.tap(t[0],t[1]);await pg.wait_for_timeout(150)
      ok6=await pg.evaluate("__TD.G.units.length")==n0+1
      oks=[ok1,ok2,ok3,ok4,ok5,ok6]
      good=all(oks) and not errs
      fails+=0 if good else 1
      print(name,'OK' if good else 'FAIL',oks,pan,st,errs[:3])
      await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
