# Boss HUD bar: while a boss is on the field the top "妖 N/M" progress pill turns into a boss bar (boss name,
# HP bar with a pale trail of HP just lost that slides down after a short delay, HP %), with a short scale-in
# (no flashing). 3 phone sizes + tablet, every boss type, real touch. The pill stays on screen, never overlaps the
# other HUD pills / buttons, the name is not clipped and its tap area is >=44px tall; it follows the boss closest
# to the exit; tapping it opens the boss info card (which never covers the HUD), tapping again closes it; when the
# boss dies the pill goes back to "妖 N/M" and the card closes; during the tutorial it opens nothing.
# RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
GEO="""(()=>{const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};const P=document.getElementById('hWP');
 const others=[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(e=>e!==P&&e.offsetParent).map(r);const pr=r(P),w=document.getElementById('hWave');
 // tap area: element at points 19px above/below the pill centre (in the pill's own rotated frame use rect centre +/- along the short side)
 const cx=pr.x+pr.w/2,cy=pr.y+pr.h/2,rot=document.body.classList.contains('rot')||pr.h>pr.w;
 const hit=d=>{const e=rot?document.elementFromPoint(cx+d,cy):document.elementFromPoint(cx,cy+d);return !!e&&(e===P||P.contains(e))};
 const ep=document.getElementById('epanel');
 return {boss:P.classList.contains('boss'),txt:w.textContent,clip:w.scrollWidth>w.clientWidth+1,pct:document.getElementById('hPct').textContent,
  fw:parseFloat(document.getElementById('hProg').style.width)||0,tw:parseFloat(document.getElementById('hProgT').style.width)||0,
  pr,others,iw:innerWidth,ih:innerHeight,tall:hit(-19)&&hit(19),ep:!ep.classList.contains('hide'),epr:r(ep),en:(ep.querySelector('.eh b')||{}).textContent||'',
  anim:getComputedStyle(P).animationName}})()"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(220)
    async def geo(): return await pg.evaluate(GEO)
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    for bi,bt in enumerate(['crow','root','lady']):
        await pg.evaluate("(st)=>{__TD.startStage(st);__TD.G.speed=1}",[5,11,17][bi]);await pg.wait_for_timeout(500)
        g=await geo();chk(not g['boss'] and g['txt'].startswith('妖 '),f'{name} {bt} pill in boss mode before the boss {g["txt"]}')
        await pg.evaluate("(t)=>{__TD.spawnE(t,0);__TD.G.paused=false}",bt);await pg.wait_for_timeout(250)
        a0=(await geo())['anim'];await pg.wait_for_timeout(700);g=await geo();g['anim']=a0;bn=await pg.evaluate("(t)=>__TD.ET[t].n",bt)
        chk(g['boss'],f'{name} {bt} pill not in boss mode');chk(g['txt']==bn,f'{name} {bt} pill name {g["txt"]}!={bn}')
        chk(not g['clip'],f'{name} {bt} boss name clipped');chk(g['pct']=='100%',f'{name} {bt} pct {g["pct"]}')
        chk(g['anim']=='bossIn',f'{name} {bt} no scale-in animation {g["anim"]}')
        P=g['pr'];chk(P['x']>=0 and P['y']>=0 and P['x']+P['w']<=g['iw'] and P['y']+P['h']<=g['ih'],f'{name} {bt} pill off screen {P}')
        for q in g['others']: chk(not ov(P,q),f'{name} {bt} pill overlaps HUD {P} {q}')
        chk(g['tall'],f'{name} {bt} pill tap area < 44px')
        if bi==0: await pg.screenshot(path=f'/tmp/tdboss_{name}_full.png')
        # damage: trail stays then slides down to the fill
        await pg.evaluate("()=>{const e=__TD.G.en.find(e=>e.T.boss);__TD.hurt?0:0;e.hp=e.maxHp*.4;e.trD=.32}");await pg.wait_for_timeout(120)
        g=await geo();chk(abs(g['fw']-40)<1.5,f'{name} {bt} fill {g["fw"]} != 40');chk(g['tw']>g['fw']+20,f'{name} {bt} trail not kept {g["tw"]} {g["fw"]}')
        chk(g['pct']=='40%',f'{name} {bt} pct {g["pct"]}')
        if bi==0: await pg.screenshot(path=f'/tmp/tdboss_{name}_hit.png')
        await pg.wait_for_timeout(1500);g=await geo();chk(abs(g['tw']-g['fw'])<1.5,f'{name} {bt} trail did not slide down {g["tw"]} {g["fw"]}')
        # a second boss closer to the exit takes over the bar
        await pg.evaluate("(t)=>{const G=__TD.G,b=G.en.find(e=>e.T.boss);__TD.spawnE(t,0);const n=G.en[G.en.length-1];let best=null,bd=1e9;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const d=G.dist[r][c];if(d>=1&&d<bd&&d<1e8){bd=d;best=[c,r]}}n.x=best[0]+.5;n.y=best[1]+.5;n.c=best[0];n.r=best[1];n.hp=n.maxHp*.8;n.hpT=n.hp}",bt)
        await pg.wait_for_timeout(150);g=await geo();chk(g['pct']=='80%',f'{name} {bt} bar does not follow boss closest to exit {g["pct"]}')
        await pg.evaluate("()=>{const G=__TD.G;const bs=G.en.filter(e=>e.T.boss);G.en.splice(G.en.indexOf(bs[1]),1)}")
        # tap opens boss card
        await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(250)
        await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo()
        chk(g['ep'],f'{name} {bt} tapping boss bar did not open card');chk(bn in g['en'],f'{name} {bt} card name {g["en"]}')
        E=g['epr'];chk(E['x']>=-1 and E['y']>=-1 and E['x']+E['w']<=g['iw']+1 and E['y']+E['h']<=g['ih']+1,f'{name} {bt} card off screen')
        for q in g['others']+[g['pr']]: chk(not ov(E,q),f'{name} {bt} card covers HUD {q}')
        if bi==0: await pg.screenshot(path=f'/tmp/tdboss_{name}_card.png')
        await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo();chk(not g['ep'],f'{name} {bt} second tap did not close card')
        await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo();chk(g['ep'],f'{name} {bt} reopen failed')
        await pg.evaluate("__TD.G.paused=false")
        # boss dies -> back to wave progress, card closes
        await pg.evaluate("()=>{const e=__TD.G.en.find(e=>e.T.boss);e.hp=-1;e.dead=true;__TD.G.killed++}");await pg.wait_for_timeout(400)
        g=await geo();chk(not g['boss'] and g['txt'].startswith('妖 '),f'{name} {bt} pill did not return to wave progress {g["txt"]}');chk(not g['ep'],f'{name} {bt} card still open after boss died')
        await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo();chk(not g['ep'],f'{name} {bt} tapping wave pill without boss opened card')
    # tutorial: no card
    await pg.evaluate("()=>{__TD.startStage(5);__TD.G.tut={s:0,hold:false};__TD.spawnE('crow',0)}");await pg.wait_for_timeout(300)
    g=await geo();P=g['pr'];await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo();chk(not g['ep'],f'{name} tutorial: boss bar opened card')
    await pg.evaluate("__TD.G.tut=null")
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
