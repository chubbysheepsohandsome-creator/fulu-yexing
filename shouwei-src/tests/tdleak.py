# Leak warning: an unblocked enemy within 3 path tiles of the exit gets a red ground ring + "!" marker, the exit
# glows and shows a "⚠ N" badge (inside the map, below the HUD, not on wave badges or skill-name chips). Blocked
# enemies are never flagged. A leak bumps the ❤ HUD pill and fades a soft red glow at the gate (no full-screen flash).
# 3 phone sizes + tablet. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
OV="(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y"
async def run(b,name,w,h):
    pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false;__TD.startStage(0);__TD.G.speed=3}""")
    seen=None
    for i in range(120):
        await pg.wait_for_timeout(100)
        r=await pg.evaluate("""(()=>{const D=__TD.danger,G=__TD.G,M=__TD.map;const ov=%s;if(G.en[0])window._T0=G.en[0].T;
          const exp=G.en.filter(e=>!e.dead&&!(e.blk&&!e.blk.dead)&&(e.ghost?99:G.dist[Math.floor(e.y)][Math.floor(e.x)])<=3).length;
          const mw=G.map[0].length*M.T,mh=G.map.length*M.T;let out=0,hit=0;
          for(const b of D.badges){if(b.x<M.OX-1||b.y<Math.max(46,M.OY)-1||b.x+b.w>M.OX+mw+1||b.y+b.h>M.OY+mh+1||b.x+b.w>M.VW||b.y+b.h>M.VH)out++;for(const q of __TD.warns.concat(__TD.names))if(ov(b,q))hit++}
          return {n:D.n,exp,badges:D.badges.length,out,hit,leak:G.leak}})()"""%OV)
        if r['n']>0 and seen is None:
            seen=r;await pg.wait_for_timeout(60);await pg.screenshot(path=f'/tmp/lk_{name}_warn.png')
        if r['n']!=r['exp'] and abs(r['n']-r['exp'])>1: chk(False,f'{name} danger count {r}')
        chk(r['out']==0 and r['hit']==0,f'{name} badge placement {r}') if r['badges'] else None
        if r['leak']>0: break
    chk(seen is not None and seen['badges']>=1,f'{name} no danger warning before leak {seen}')
    await pg.wait_for_timeout(120)
    st=await pg.evaluate("(()=>{const e=document.getElementById('hLife');return {hit:e.classList.contains('hit'),txt:e.textContent,life:__TD.G.life,age:performance.now()-__TD.G.leakAt}})()")
    chk(st['hit'] and st['txt'].endswith(str(st['life'])) and st['age']<900,f'{name} leak feedback {st}')
    await pg.screenshot(path=f'/tmp/lk_{name}_leak.png')
    # blocked enemies never flagged: put a guard on every free ground tile near the exit and freeze enemies there
    r=await pg.evaluate("""(()=>{const G=__TD.G;G.paused=true;G.en=[];if(!window._T0)return {skip:3};
       const id=Object.keys(__TD.SV.owned).find(k=>__TD.HC[k].cls==='guard'||__TD.HC[k].cls==='sword');if(!id)return {skip:1};
       let tile=null;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]<=2&&G.dist[r][c]>=1)tile=[c,r];if(!tile)return {skip:2};
       G.dp=99;__TD.deploy(id,tile[0],tile[1]);const u=G.units.find(u=>u.c===tile[0]&&u.r===tile[1]);
       G.en.push({x:tile[0]+.5,y:tile[1]+.5,hp:10,maxHp:10,T:window._T0,blk:u,dead:false});return {ok:1}})()""")
    chk(r.get('ok'),f'{name} blocked check skipped {r}')
    if r.get('ok'):
        await pg.wait_for_timeout(100)
        n=await pg.evaluate("__TD.danger.n")
        chk(n==0,f'{name} blocked enemy flagged n={n}');print(name,'blocked check n=',n)
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'warn',seen,'leak',st)
    await pg.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
