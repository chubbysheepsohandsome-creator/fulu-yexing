# Deploy slow-motion (bullet time): while a card is dragged or picked for tap-to-deploy, or a unit / enemy card is
# open, the battle runs at 0.25x whatever the 1x/2x/3x setting, and returns to that setting when it ends. The speed
# button shows "慢放" (blue, same width, never overlapping the HUD) and the map gets a blue frame. Real touch on 3
# phone sizes + tablet. The tutorial and paused / finished battles never slow. Pause menu "部署慢放 开/关" row:
# buttons >=44px, on screen, never overlapping the other pause buttons; 关 turns it off and is saved across reload.
# RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
R="e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}}"
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def press(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(30)
    async def move(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(30)
    async def release(): await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(120)
    async def tap(x,y): await press(x,y);await release()
    async def rate(ms=900):
        await pg.wait_for_timeout(250)  # let the ramp settle
        t0=await pg.evaluate("[__TD.G.t,performance.now()]");await pg.wait_for_timeout(ms);t1=await pg.evaluate("[__TD.G.t,performance.now()]")
        return (t1[0]-t0[0])/((t1[1]-t0[1])/1000)
    async def card():
        return await pg.evaluate("(()=>{for(const e of document.querySelectorAll('.dc:not(.no)')){const R=e.getBoundingClientRect();return [e.dataset.id,R.left+R.width/2,R.top+R.height/2]}return null})()")
    async def btn(): return await pg.evaluate(f"(()=>{{const r={R};const B=document.getElementById('bSpd');return {{t:B.textContent,slow:B.classList.contains('slow'),r:r(B),o:[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(e=>e!==B&&e.offsetParent).map(r),iw:innerWidth,ih:innerHeight}}}})()")
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;S.slow=1;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    await pg.evaluate("()=>{__TD.startStage(1);__TD.G.speed=1;__TD.G.life=999;__TD.G.dp=99}");await pg.wait_for_timeout(400)
    w0=(await btn())['r']['w']
    r=await rate();chk(.8<r<1.2,f'{name} 1x rate {r:.2f}')
    for sp in (1,3):
        await pg.evaluate(f"__TD.G.speed={sp};__TD.G.dp=99");await pg.wait_for_timeout(100)
        r=await rate();chk(sp*.8<r<sp*1.2,f'{name} {sp}x rate {r:.2f}')
        # 1) drag a card: slow while held, normal after release back on the rail (cancel)
        cd=await card();chk(cd is not None,f'{name} no deployable card')
        if not cd: break
        _,x0,y0=cd;await press(x0,y0);M=await pg.evaluate("__TD.map");mx,my=await pg.evaluate(f"__TD.toClient({M['OX']}+{M['T']}*2,{M['OY']}+{M['T']}*2)")
        for i in range(1,6): await move(x0+(mx-x0)*i/6,y0+(my-y0)*i/6)
        r=await rate();chk(.15<r<.36,f'{name} {sp}x dragging rate {r:.2f}')
        B=await btn();chk(B['t']=='慢放' and B['slow'],f'{name} {sp}x speed button during drag {B["t"]}')
        chk(abs(B['r']['w']-w0)<1,f'{name} speed button width changed {w0}->{B["r"]["w"]}')
        P=B['r'];chk(P['x']>=0 and P['y']>=0 and P['x']+P['w']<=B['iw'] and P['y']+P['h']<=B['ih'],f'{name} speed button off screen')
        for q in B['o']: chk(not ov(P,q),f'{name} speed button overlaps HUD {P} {q}')
        if sp==1: await pg.screenshot(path=f'/tmp/tdslow_{name}_drag.png')
        for i in range(1,6): await move(mx+(x0-mx)*i/5,my+(y0-my)*i/5)
        await release();await pg.wait_for_timeout(100)
        st=await pg.evaluate("[!!__TD.G.drag,!!__TD.G.pick,__TD.G.units.length]")
        await pg.evaluate("__TD.G.pick=null")  # a cancelled drag may leave nothing picked; make sure
        r=await rate();chk(sp*.8<r<sp*1.2,f'{name} {sp}x rate after drag cancel {r:.2f} {st}')
        B=await btn();chk(B['t']==f'{sp}×' and not B['slow'],f'{name} speed button after drag {B["t"]}')
        # 2) tap a card = pick for tap-to-deploy: slow until tapped again
        cd=await card();_,x0,y0=cd;await tap(x0,y0)
        chk(await pg.evaluate("!!__TD.G.pick"),f'{name} {sp}x tap did not pick')
        r=await rate();chk(.15<r<.36,f'{name} {sp}x picked rate {r:.2f}')
        await tap(x0,y0);chk(not await pg.evaluate("!!__TD.G.pick"),f'{name} {sp}x second tap did not unpick')
        r=await rate();chk(sp*.8<r<sp*1.2,f'{name} {sp}x rate after unpick {r:.2f}')
    # 3) tap-to-deploy actually deploys, then the unit card / enemy card slow the battle
    await pg.evaluate("__TD.G.speed=2;__TD.G.dp=99")
    cid=await pg.evaluate("(()=>{for(const e of document.querySelectorAll('.dc:not(.no)'))return e.dataset.id})()")
    tile=await pg.evaluate("(id)=>{const G=__TD.G;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r))return [c,r]}",cid)
    cd=await card();await tap(cd[1],cd[2]);x,y=await pg.evaluate(f"__TD.tileCenter({tile[0]},{tile[1]})");await tap(x,y)
    n=await pg.evaluate("__TD.G.units.length");chk(n==1,f'{name} tap-to-deploy failed {n}')
    await pg.evaluate("__TD.G.selU=null");r=await rate();chk(1.6<r<2.4,f'{name} 2x rate after deploy {r:.2f}')
    await pg.evaluate("__TD.showUnitPanel(__TD.G.units[0])");r=await rate();chk(.15<r<.36,f'{name} unit card rate {r:.2f}')
    await pg.evaluate("document.getElementById('upanel').classList.add('hide');__TD.G.selU=null");r=await rate();chk(1.6<r<2.4,f'{name} rate after unit card {r:.2f}')
    await pg.evaluate("()=>{__TD.spawnE('imp',0)}");await pg.wait_for_timeout(100)
    await pg.evaluate("__TD.showE(__TD.G.en[__TD.G.en.length-1])");r=await rate();chk(.15<r<.36,f'{name} enemy card rate {r:.2f}')
    if name=='se': await pg.screenshot(path=f'/tmp/tdslow_{name}_enemy.png')
    await pg.evaluate("document.getElementById('epanel').classList.add('hide');__TD.G.selE=null");r=await rate();chk(1.6<r<2.4,f'{name} rate after enemy card {r:.2f}')
    B=await btn();chk(B['t']=='2×',f'{name} button text {B["t"]}')
    # 4) pause menu row; turning it off; saved across reload
    bp=await pg.evaluate(f"(()=>{{const r={R};return r(document.getElementById('bPause'))}})()");await tap(bp['x']+bp['w']/2,bp['y']+bp['h']/2)
    g=await pg.evaluate(f"(()=>{{const r={R};const row=[...document.querySelectorAll('#pmSlow .btn')].map(r);const oth=[...document.querySelectorAll('#pm .btn')].filter(e=>!e.closest('#pmSlow')).map(r);return {{row,oth,txt:document.getElementById('pmSlow').textContent,iw:innerWidth,ih:innerHeight,paused:__TD.G.paused,s:__TD.slow}}}})()")
    chk(g['paused'],f'{name} pause did not pause');chk('部署慢放' in g['txt'] and len(g['row'])==2,f'{name} pause slow row {g["txt"]}')
    chk(not g['s']['want'],f'{name} paused battle wants slow')
    for q in g['row']:
        chk(q['h']>=44 and q['w']>=44,f'{name} slow button small {q}')
        chk(q['x']>=0 and q['y']>=0 and q['x']+q['w']<=g['iw'] and q['y']+q['h']<=g['ih'],f'{name} slow button off screen {q}')
        for o in g['oth']: chk(not ov(q,o),f'{name} slow button overlaps pause button {q} {o}')
    chk(not ov(g['row'][0],g['row'][1]),f'{name} slow buttons overlap')
    if name in('se','port'): await pg.screenshot(path=f'/tmp/tdslow_{name}_pause.png')
    off=g['row'][1];await tap(off['x']+off['w']/2,off['y']+off['h']/2)
    chk(await pg.evaluate("__TD.SV.slow")==0,f'{name} 关 did not turn slow off')
    await pg.evaluate("document.getElementById('pmGo').click()")
    cd=await card();await tap(cd[1],cd[2]);chk(await pg.evaluate("!!__TD.G.pick"),f'{name} pick with slow off failed')
    r=await rate();chk(1.6<r<2.4,f'{name} slow off but picked rate {r:.2f}')
    await tap(cd[1],cd[2])
    await pg.reload();await pg.wait_for_timeout(1200)
    chk(await pg.evaluate("__TD.SV.slow")==0,f'{name} slow off not saved across reload')
    await pg.evaluate("()=>{const S=__TD.SV;S.slow=1;S.tut=1;S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}")
    # 5) tutorial never slows; finished battle never slows
    await pg.evaluate("()=>{__TD.startStage(0);__TD.G.speed=1;__TD.G.life=999;__TD.G.tut={s:0,hold:false};__TD.G.pick={id:__TD.SV.squad[0]}}")
    r=await rate();chk(.8<r<1.2,f'{name} tutorial picked rate {r:.2f}');chk(not (await pg.evaluate("__TD.slow"))['want'],f'{name} tutorial wants slow')
    await pg.evaluate("()=>{__TD.G.tut=null;__TD.G.pick=null;__TD.G.over=true}");chk(not (await pg.evaluate("__TD.slow"))['want'],f'{name} finished battle wants slow')
    await pg.evaluate("__TD.home()")
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'ok' if not errs else errs[:2],flush=True)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
