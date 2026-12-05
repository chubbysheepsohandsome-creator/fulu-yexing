# Wave route preview: while a wave's warning badge is up (5 s before it spawns) a flowing band is drawn along the
# exact path that wave will walk, from its spawn to an exit. Checks: route starts at the wave's spawn, ends on an exit,
# every step is one walkable tile, enemies of that wave really walk only route tiles, the band fades after spawn,
# and going to the background auto-pauses the battle with the pause menu shown.
# 3 phone sizes + tablet, single-spawn stage and a two-spawn stage. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
async def run(b,name,w,h):
    pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    # find a stage with 2+ spawns
    multi=await pg.evaluate("""(()=>{for(const s of __TD.STAGES){let n=0;for(const row of s.map)for(const ch of row)if(ch==='E')n++;if(n>=2)return s.id}return -1})()""")
    for sid in [0]+([multi] if multi>=0 else []):
        await pg.evaluate(f"__TD.startStage({sid})")
        await pg.wait_for_timeout(150)
        waves=await pg.evaluate("__TD.G.q.map((w,i)=>({i,t:w.t,sp:w.sp})).sort((a,b)=>a.t-b.t)")
        spawns_checked=set()
        for wv in waves:
            r=await pg.evaluate("""(i)=>{const G=__TD.G,w=G.q[i];G.paused=true;G.t=w.t-2.5;return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
               const sp=G.spawns[w.sp%G.spawns.length],R=__TD.routes,rt=R.find(q=>q.spawn[0]===sp[0]&&q.spawn[1]===sp[1]);if(!rt)return res({none:1,sp,n:R.length});
               const p=rt.pts,walk=(c,r)=>{const ch=G.map[r]&&G.map[r][c];return ch==='.'||ch==='E'||ch==='S'};let bad=0;
               for(let k=1;k<p.length;k++){if(Math.abs(p[k][0]-p[k-1][0])+Math.abs(p[k][1]-p[k-1][1])!==1||!walk(p[k][0],p[k][1]))bad++}
               const end=p[p.length-1],onExit=G.exits.some(([c,r])=>c===end[0]&&r===end[1]),start=p[0][0]===sp[0]&&p[0][1]===sp[1];
               res({bad,onExit,start,len:p.length,a:rt.a,key:sp.join(',')})})))}""",wv['i'])
            if r.get('key') in spawns_checked: continue
            chk(not r.get('none'),f'{name} s{sid} wave {wv} no route shown {r}')
            if r.get('none'): continue
            spawns_checked.add(r['key'])
            chk(r['bad']==0 and r['onExit'] and r['start'] and r['a']>.9,f'{name} s{sid} route invalid {r}')
            await pg.screenshot(path=f'/tmp/rt_{name}_s{sid}_{r["key"].replace(",","_")}.png')
            # enemies of this wave walk only route tiles
            r2=await pg.evaluate("""(i)=>{const G=__TD.G,w=G.q[i];const sp=G.spawns[w.sp%G.spawns.length];const set=new Set(__TD.routeOf(sp).map(p=>p.join(',')));
               G.units.length=0;G.en=[];G.t=w.t-.01;G.paused=false;G.speed=1;let off=0,steps=0;for(let k=0;k<400;k++){__TD.update(.05);for(const e of G.en){if(e._mine===undefined)e._mine=Math.floor(e.x)===sp[0]&&Math.floor(e.y)===sp[1];if(!e._mine||e.ghost||e.T.fly)continue;steps++;if(!set.has(Math.floor(e.x)+','+Math.floor(e.y)))off++}}
               G.paused=true;return {off,steps}}""",wv['i'])
            chk(r2['off']==0,f'{name} s{sid} enemies left route {r2}')
        # fades: long after the last wave nothing is drawn
        r3=await pg.evaluate("""(()=>{const G=__TD.G;G.t=Math.max(...G.q.map(w=>w.t))+3;return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>res(__TD.routes.length))))})()""")
        chk(r3==0,f'{name} s{sid} route not faded n={r3}')
    # background → auto-pause
    await pg.evaluate("__TD.startStage(0)");await pg.wait_for_timeout(200)
    r4=await pg.evaluate("""(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));
        const p=__TD.G.paused,m=!document.getElementById('pm').classList.contains('hide');delete document.hidden;return {p,m}})()""")
    chk(r4['p'] and r4['m'],f'{name} background did not pause {r4}')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'ok multi=',multi)
    await pg.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
