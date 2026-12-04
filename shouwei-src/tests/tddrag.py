# Drag-to-deploy on real touch: the dragged hero is lifted above the finger (never under it, never off-screen,
# never in the HUD), a finger slightly off a valid tile snaps to it, an invalid tile shows a red label and deploys
# nothing, dragging back to the rail cancels. RESULT line must report 0 failures.
import asyncio,os,sys
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1500)
    await pg.evaluate("__TD.SV.sand=99999;__TD.doPull(10)");await pg.wait_for_timeout(2600);await pg.evaluate("document.getElementById('pOk').click()")
    await pg.evaluate("__TD.SV.squad=Object.keys(__TD.SV.owned).slice(0,8);__TD.SV.auto=false;__TD.startStage(0)");await pg.wait_for_timeout(500)
    cdp=await ctx.new_cdp_session(pg)
    async def press(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    async def move(x0,y0,x1,y1,n=10):
        for i in range(1,n+1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/n,'y':y0+(y1-y0)*i/n}]});await pg.wait_for_timeout(20)
    async def release(): await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    async def card(cls_ground):
        return await pg.evaluate("""(g=>{for(const e of document.querySelectorAll('.dc:not(.no)')){const h=__TD.HC[e.dataset.id];const cg=['sword','guard'].includes(h.cls);if(cg===g){const R=e.getBoundingClientRect();return [e.dataset.id,R.left+R.width/2,R.top+R.height/2]}}return null})""",cls_ground)
    for g in (True,False):
        await pg.evaluate("__TD.G.dp=99;__TD.G.speed=1;__TD.G.paused=true")
        cd=await card(g)
        if not cd: print(name,'no card ground=',g);continue
        cid,cx0,cy0=cd
        # 1) off-centre finger: inside an invalid neighbour tile, 0.7 tile from a valid tile centre -> snaps
        plan=await pg.evaluate("""(id=>{const G=__TD.G,M=__TD.map,T=M.T;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(!__TD.canPlace(id,c,r))continue;for(const[dc,dr]of[[0,-1],[0,1],[-1,0],[1,0]]){const nc=c+dc,nr=r+dr;if(G.map[nr]&&G.map[nr][nc]!=null&&!__TD.canPlace(id,nc,nr)){const ax=M.OX+(c+.5+dc*.7)*T,ay=M.OY+(r+.5+dr*.7)*T;const s=__TD.snapTile(id,ax,ay);if(s&&s[0]===c&&s[1]===r)return {c,r,p:__TD.toClient(ax,ay)}}}}return null})""",cid)
        chk(plan is not None,f'{name} g={g} no snap test tile')
        if plan:
            px,py=plan['p']
            await press(cx0,cy0);await move(cx0,cy0,px,py)
            await pg.wait_for_timeout(120)
            d=await pg.evaluate("__TD.drag")
            M=await pg.evaluate("__TD.map")
            chk(d is not None and d['msg'].startswith('部署'),f'{name} g={g} snap label {d and d["msg"]}')
            if d:
                # ghost must not sit under the finger, must be on screen and below the HUD
                fx,fy=await pg.evaluate("(p=>{const M=__TD.map;return M.ROT?[p[1],innerWidth-p[0]]:p})",[px,py])
                chk(((d['gx']-fx)**2+(d['gy']-fy)**2)**.5>=d['r']*1.4,f'{name} g={g} ghost under finger')
                for k,(x,y,ww,hh) in {'ghost':(d['gx']-d['r'],d['gy']-d['r'],2*d['r'],2*d['r']),'label':(d['x'],d['y'],d['w'],d['h'])}.items():
                    chk(x>=0 and y>=46 and x+ww<=M['VW']+.5 and y+hh<=M['VH']+.5,f'{name} g={g} {k} off-screen {x,y,ww,hh}')
            await pg.screenshot(path=f'/tmp/dg_{name}_{"g" if g else "h"}_snap.png')
            await release()
            ok=await pg.evaluate("(([id,c,r])=>__TD.G.units.some(u=>u.id===id&&u.c===c&&u.r===r))",[cid,plan['c'],plan['r']])
            chk(ok,f'{name} g={g} snapped deploy missing')
        # 2) invalid tile far from any valid one -> red label, nothing deployed
        await pg.evaluate("__TD.G.dp=99")
        cd=await card(g)
        if not cd: continue
        cid,cx0,cy0=cd
        bad=await pg.evaluate("""(id=>{const G=__TD.G,M=__TD.map,T=M.T;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const ax=M.OX+(c+.5)*T,ay=M.OY+(r+.5)*T;if(!__TD.snapTile(id,ax,ay))return __TD.toClient(ax,ay)}return null})""",cid)
        if bad:
            n0=await pg.evaluate("__TD.G.units.length")
            await press(cx0,cy0);await move(cx0,cy0,bad[0],bad[1]);await pg.wait_for_timeout(120)
            d=await pg.evaluate("__TD.drag")
            chk(d is not None and ('需' in d['msg']),f'{name} g={g} invalid label {d and d["msg"]}')
            await pg.screenshot(path=f'/tmp/dg_{name}_{"g" if g else "h"}_bad.png')
            await release()
            chk(await pg.evaluate("__TD.G.units.length")==n0,f'{name} g={g} deployed on invalid tile')
        # 3) drag out and back to the rail -> cancel
        n0=await pg.evaluate("__TD.G.units.length")
        mid=await pg.evaluate("(()=>{const M=__TD.map;return __TD.toClient(M.OX+M.T*2,M.OY+M.T*2)})()")
        await press(cx0,cy0);await move(cx0,cy0,mid[0],mid[1],6);await move(mid[0],mid[1],cx0,cy0,6);await pg.wait_for_timeout(100)
        d=await pg.evaluate("__TD.drag")
        chk(d is not None and d['msg']=='松手取消',f'{name} g={g} cancel label {d and d["msg"]}')
        await release()
        chk(await pg.evaluate("__TD.G.units.length")==n0,f'{name} g={g} cancel deployed')
        chk(await pg.evaluate("!__TD.G.drag"),f'{name} g={g} drag stuck')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'done',errs[:2]);await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
