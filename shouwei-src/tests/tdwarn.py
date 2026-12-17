# Wave warning badges vs. deployed units: units are packed around every entrance (and heavily on the stage),
# then each wave's 5-second warning is shown. A badge must never cover a deployed unit's portrait/HP bar while a
# free spot exists (above stacked, below, left, right); badges never overlap each other, stay below the HUD
# (y >= 50) and inside the screen; when no free spot exists it is drawn half-transparent (flag uov).
# Also: with no units near the entrance the badge stays in its old place directly above the entrance (or below
# when the entrance is at the top). 3 phone sizes + tablet, every stage. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
CHECK="""(i)=>{const G=__TD.G,w=G.q[i],M=__TD.map;G.paused=true;G.t=w.t-2.5;return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
  const W=__TD.warns,T=M.T,ov=(a,b)=>a.x<b.x+b.w-.5&&a.x+a.w>b.x+.5&&a.y<b.y+b.h-.5&&a.y+a.h>b.y+.5;
  const UR=G.units.map(u=>{const X=M.OX+u.x*T,Y=M.OY+u.y*T-(G.map[u.r][u.c]==='#'?T*.14:0),r=T*.42;return {x:X-r,y:Y-r,w:r*2,h:r*2+10}});
  let cover=0,flag=0,self=0,out=0;
  for(let a=0;a<W.length;a++){const b=W[a];const hit=UR.some(r=>ov(b,r));if(hit&&!b.uov)cover++;if(b.uov)flag++;
    if(b.y<49.5||b.x<-.5||b.x+b.w>M.VW+.5||b.y+b.h>M.VH+.5)out++;for(let c=0;c<a;c++)if(ov(b,W[c]))self++}
  res({n:W.length,units:G.units.length,cover,flag,self,out})})))}"""
async def run(b,name,w,h):
    pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    nst=await pg.evaluate("__TD.STAGES.length")
    tot_flag=0;shots=0
    for sid in range(nst):
        # 1) empty field: badge sits directly above (or below) the entrance, centred on it
        await pg.evaluate(f"__TD.startStage({sid})");await pg.wait_for_timeout(120)
        waves=await pg.evaluate("__TD.G.q.map((w,i)=>({i,t:w.t})).sort((a,b)=>a.t-b.t).map(x=>x.i)")
        r0=await pg.evaluate("""(i)=>{const G=__TD.G,w=G.q[i],M=__TD.map;G.paused=true;G.t=w.t-2.5;return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
           const b=__TD.warns[0],sp=G.spawns[w.sp%G.spawns.length],X=M.OX+(sp[0]+.5)*M.T,Y=M.OY+(sp[1]+.5)*M.T;res(b?{vert:b.x<=X&&b.x+b.w>=X||Math.abs(b.x+b.w/2-X)<M.T*2,dy:b.y+b.h<Y?'above':'below',uov:b.uov}:{none:1})})))}""",waves[0])
        chk(not r0.get('none') and r0['vert'] and not r0['uov'],f'{name} s{sid} empty-field badge misplaced {r0}')
        # 2) pack units around every entrance, then everywhere else
        await pg.evaluate("""()=>{const G=__TD.G,S=__TD.SV;G.dp=999;const ids=S.squad.slice();const cells=[];
          for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){let d=1e9;for(const sp of G.spawns)d=Math.min(d,Math.abs(sp[0]-c)+Math.abs(sp[1]-r));cells.push([d,c,r])}
          cells.sort((a,b)=>a[0]-b[0]);for(const id of ids){for(const [d,c,r] of cells){if(__TD.canPlace(id,c,r)){__TD.deploy(id,c,r);break}}}}""")
        seen=0
        for i in waves:
            r=await pg.evaluate(CHECK,i)
            if r['n']==0: continue
            seen+=1;tot_flag+=r['flag']
            chk(r['cover']==0 and r['self']==0 and r['out']==0,f'{name} s{sid} wave{i} {r}')
            if shots<3 and r['units']>=4 and r['n']>=1 and sid in (0,6,12):
                await pg.screenshot(path=f'/tmp/tdwarn_{name}_s{sid}.png');shots+=1
            if seen>=6: break
        chk(seen>0,f'{name} s{sid} no warning seen')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'stages',nst,'half-transparent fallbacks',tot_flag)
    await pg.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
