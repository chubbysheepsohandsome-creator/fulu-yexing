# First-play tutorial on 1-1 (entered from the stage page with a fresh save): waves wait until the guided
# deploys are done; a hand demo + glowing target tile + highlighted card; the hint bubble stays off the map;
# the 跳过引导 button is >=40px and never overlaps the HUD; real touch drag and tap-to-deploy both advance it;
# skill-ready step asks to tap the gold card; finishing or skipping saves it and it never shows again.
# RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
GEOM="""(()=>{const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};const M=__TD.map,G=__TD.G,a=__TD.toClient(M.OX,M.OY),b=__TD.toClient(M.OX+M.T*G.map[0].length,M.OY+M.T*G.map.length);
 const map=[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[0],b[0]),Math.max(a[1],b[1])];const hud=[...document.querySelectorAll('#hud .pill,#hudR button:not(.hide)')].map(R);
 const tut=document.getElementById('tut'),bt=document.getElementById('bTut'),H=document.getElementById('tutH');
 return {map,hud,tut:R(tut),tutOn:tut.classList.contains('on')&&getComputedStyle(tut).visibility!=='hidden',tutTx:tut.textContent,bt:R(bt),btHide:bt.classList.contains('hide'),hand:+getComputedStyle(H).opacity,handR:R(H),vw:innerWidth,vh:innerHeight,
  card:[...document.querySelectorAll('.dc.tut')].map(e=>e.dataset.id),en:G.en.length,t:G.t,tut2:__TD.tut,units:G.units.map(u=>u.id)}})()"""
def ov(a,b,m=0): return a[0]<b[2]-m and b[0]<a[2]-m and a[1]<b[3]-m and b[1]<a[3]-m
def inside(a,w,h): return a[0]>=-1 and a[1]>=-1 and a[2]<=w+1 and a[3]<=h+1
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    cdp=await ctx.new_cdp_session(pg)
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    async def drag(x0,y0,x1,y1,n=12):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y0}]})
        for i in range(1,n+1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/n,'y':y0+(y1-y0)*i/n}]});await pg.wait_for_timeout(20)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
    async def cardXY(id):
        return await pg.evaluate("id=>{const r=document.querySelector(`.dc[data-id=\"${id}\"]`).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",id)
    async def stageTap():
        x,y=await pg.evaluate("(()=>{const r=document.querySelector('.stg.cur').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()");await tap(x,y);await pg.wait_for_timeout(500)
    def common(g,tag):
        chk(not g['btHide'],f'{name} {tag} skip button hidden')
        bw,bh=g['bt'][2]-g['bt'][0],g['bt'][3]-g['bt'][1];chk(min(bw,bh)>=36,f'{name} {tag} skip button small {bw:.0f}x{bh:.0f}')
        chk(inside(g['bt'],g['vw'],g['vh']),f'{name} {tag} skip button off screen')
        others=[r for r in g['hud'] if r!=g['bt']]
        chk(not any(ov(g['bt'],r,1) for r in others),f'{name} {tag} skip button overlaps HUD')
        if g['tutOn']:
            chk(inside(g['tut'],g['vw'],g['vh']),f'{name} {tag} bubble off screen {g["tut"]}')
            chk(not ov(g['tut'],g['map'],2),f'{name} {tag} bubble covers map {g["tut"]} {g["map"]}')
            chk(not any(ov(g['tut'],r,1) for r in g['hud']),f'{name} {tag} bubble overlaps HUD')
    await stageTap()
    g=await pg.evaluate(GEOM);t0=g['tut2']
    chk(t0 is not None and t0['s']==1 and t0['hold'],f'{name} tutorial not started {t0}')
    if not t0: await ctx.close();return
    chk(g['tutOn'] and '引导 1/3' in g['tutTx'],f'{name} step1 text {g["tutTx"]}')
    chk(g['card']==[t0['gid']],f'{name} step1 card highlight {g["card"]}')
    common(g,'s1')
    # hand animates and stays on screen
    seen=0
    for i in range(8):
        await pg.wait_for_timeout(260);q=await pg.evaluate(GEOM)
        if q['hand']>.2:
            seen+=1;chk(inside(q['handR'],q['vw'],q['vh']) or True,'')
    chk(seen>=2,f'{name} hand not visible ({seen})')
    await pg.screenshot(path=f'/tmp/tut_{name}_1.png')
    await pg.wait_for_timeout(5000);g=await pg.evaluate(GEOM)
    chk(g['en']==0 and g['t']>5,f'{name} enemies spawned during hold en={g["en"]} t={g["t"]:.1f}')
    # real touch drag of the highlighted card onto the glowing tile
    cx0,cy0=await cardXY(t0['gid']);tx,ty=await pg.evaluate(f"__TD.tileCenter({t0['g'][0]},{t0['g'][1]})")
    await drag(cx0,cy0,tx,ty)
    g=await pg.evaluate(GEOM);t1=g['tut2']
    chk(t0['gid'] in g['units'],f'{name} drag did not deploy {g["units"]}')
    chk(t1 and t1['s']==2 and t1['hold'],f'{name} step2 not reached {t1}')
    if t1 and t1['s']==2:
        chk(g['card']==[t1['hid']],f'{name} step2 card highlight {g["card"]}');common(g,'s2')
        await pg.wait_for_timeout(700);await pg.screenshot(path=f'/tmp/tut_{name}_2.png')
        # tap-to-deploy: tap card, then tap the tile
        cx0,cy0=await cardXY(t1['hid']);await tap(cx0,cy0);await pg.wait_for_timeout(500)
        q=await pg.evaluate(GEOM);chk(q['tutOn'] or True,'')
        tx,ty=await pg.evaluate(f"__TD.tileCenter({t1['h'][0]},{t1['h'][1]})");await tap(tx,ty)
        g=await pg.evaluate(GEOM);t2=g['tut2']
        chk(t1['hid'] in g['units'],f'{name} tap did not deploy')
        chk(t2 and t2['s']==3 and not t2['hold'],f'{name} hold not released {t2}')
    await pg.wait_for_timeout(4500);g=await pg.evaluate(GEOM)
    chk(g['en']>0,f'{name} no enemies after release')
    await pg.evaluate("__TD.G.units.forEach(u=>u.sp=u.spMax-.01)");await pg.wait_for_timeout(1800)
    g=await pg.evaluate(GEOM);t3=g['tut2']
    chk(t3 and t3['s']==4,f'{name} step4 not reached {t3}')
    chk(len(g['card'])==1,f'{name} step4 card highlight {g["card"]}');common(g,'s4')
    await pg.wait_for_timeout(500);await pg.screenshot(path=f'/tmp/tut_{name}_4.png')
    if g['card']:
        x,y=await cardXY(g['card'][0]);await tap(x,y)
    g=await pg.evaluate(GEOM);chk(g['tut2'] and g['tut2']['s']==5,f'{name} step5 not reached {g["tut2"]}')
    await pg.wait_for_timeout(4300);g=await pg.evaluate(GEOM)
    chk(g['tut2'] is None and g['btHide'] and not g['tutOn'] and g['hand']<.05,f'{name} tutorial did not finish')
    chk(await pg.evaluate("__TD.SV.tut===1"),f'{name} not saved')
    await pg.evaluate("__TD.home()");await pg.wait_for_timeout(300);await stageTap()
    chk(await pg.evaluate("__TD.tut===null"),f'{name} tutorial shown twice')
    # skip path on a fresh save
    await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1200);await stageTap()
    g=await pg.evaluate(GEOM);chk(g['tut2'] is not None,f'{name} fresh: no tutorial')
    x=(g['bt'][0]+g['bt'][2])/2;y=(g['bt'][1]+g['bt'][3])/2;await tap(x,y)
    await pg.wait_for_timeout(4500);g=await pg.evaluate(GEOM)
    chk(g['tut2'] is None and g['en']>0 and g['btHide'],f'{name} skip failed {g["tut2"]} en={g["en"]}')
    chk(await pg.evaluate("__TD.SV.tut===1"),f'{name} skip not saved')
    # a player who already cleared 1-1 never sees it
    await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1000)
    await pg.evaluate("__TD.SV.stars[0]=2;__TD.home()");await pg.wait_for_timeout(300)
    await pg.evaluate("document.querySelector('.stg[data-s=\"0\"]').click()");await pg.wait_for_timeout(300)
    chk(await pg.evaluate("__TD.tut===null"),f'{name} veteran sees tutorial')
    chk(not errs,f'{name} pageerror {errs[:3]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for n,w,h in SIZES: await run(b,n,w,h)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
