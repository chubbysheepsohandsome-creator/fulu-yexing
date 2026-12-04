# Skill-name chips: when many heroes cast at once their name chips must not overlap each other,
# must stay inside the map (never under the HUD / off screen). Boss banner too. 3 phone sizes + tablet.
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      for stg in (0,5):
        pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
        await pg.evaluate("""(stg)=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();
          S.squad=Object.keys(S.owned).slice(0,8);S.auto=false;__TD.startStage(stg);const G=__TD.G;G.dp=99;let k=0;
          for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const id=S.squad[k];if(!id)return;if(__TD.canPlace(id,c,r)){__TD.deploy(id,c,r);k++}}}""",stg)
        await pg.wait_for_timeout(700)
        await pg.evaluate("__TD.G.units.forEach(u=>{u.sp=u.spMax;__TD.castSkill(u)})")
        await pg.wait_for_timeout(250)
        r=await pg.evaluate("""(()=>{const N=__TD.names,M=__TD.map,G=__TD.G;let ov=0,out=0;const mw=G.map[0].length*M.T,mh=G.map.length*M.T;
          for(let i=0;i<N.length;i++){const a=N[i];if(a.x<Math.max(4,M.OX)-1||a.x+a.w>Math.min(M.VW-4,M.OX+mw)+1||a.y<Math.max(50,M.OY)-1||a.y+a.h>M.OY+mh+1)out++;
            for(const b of __TD.warns)if(a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y)ov++;
            for(let j=0;j<i;j++){const b=N[j];if(a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y)ov++}}
          return {warn:__TD.warns.length,n:N.length,units:G.units.length,ov,out}})()""")
        await pg.screenshot(path=f'/tmp/tdname_{name}_{stg}.png')
        ok=r['n']>=r['units']>=3 and r['ov']==0 and r['out']==0 and not errs
        if not ok: fails+=1
        print(name,stg,r,'ERR',errs[:2],'OK' if ok else 'FAIL')
        await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
