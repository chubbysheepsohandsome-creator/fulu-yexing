# Live star rating in the HUD: a ★★★ pill beside ❤ shows the stars this battle would earn right now
# (0 leaks ★★★, 1-2 leaks ★★, 3+ ★ — the same rule as the result card, which uses the same function).
# 3 phone sizes + tablet, real touch. The pill is on screen, never overlaps other HUD pills/buttons (also in boss
# mode), tap area >=44px tall; a leak that costs a star dims that star with a short scale-in (no flashing) and one
# toast, a leak that does not cost a star shows no star toast; tapping the pill shows how many more leaks drop a
# star; a resumed battle shows the right stars without animation or toast; the first-play tutorial hides it.
# RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
GEO="""(()=>{const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};const P=document.getElementById('hStar');
 const others=[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(e=>e!==P&&e.offsetParent).map(r);const pr=r(P);
 const cx=pr.x+pr.w/2,cy=pr.y+pr.h/2,rot=pr.h>pr.w;
 const hit=d=>{const e=rot?document.elementFromPoint(cx+d,cy):document.elementFromPoint(cx,cy+d);return !!e&&(e===P||P.contains(e))};
 const st=[...P.querySelectorAll('i')];const t=document.getElementById('toast');
 return {vis:!!P.offsetParent,lit:st.filter(e=>!e.classList.contains('off')).length,drop:st.map(e=>e.classList.contains('drop')),
  pr,others,iw:innerWidth,ih:innerHeight,tall:hit(-19)&&hit(19),toast:t.classList.contains('on')?t.textContent:'',
  leak:__TD.G?__TD.G.leak:-1,cur:__TD.G?__TD.curStars():-1}})()"""
LEAK="""()=>{const G=__TD.G;__TD.spawnE('imp',0);const n=G.en[G.en.length-1];let best=null,bd=1e9;
 for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const d=G.dist[r][c];if(d>=1&&d<bd&&d<1e8){bd=d;best=[c,r]}}
 n.x=best[0]+.5;n.y=best[1]+.5;n.c=best[0];n.r=best[1];n.tgt=null;n.hp=n.maxHp=1e9;n.hpT=n.hp;G.paused=false}"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(220)
    async def geo(): return await pg.evaluate(GEO)
    async def hidetoast(): await pg.evaluate("document.getElementById('toast').classList.remove('on')")
    async def leakTo(k):
        await pg.evaluate(LEAK)
        for _ in range(60):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("__TD.G.leak")>=k: break
        await pg.wait_for_timeout(120)
    # fresh save: tutorial hides the pill
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    x,y=await pg.evaluate("(()=>{const r=document.querySelector('.stg.cur').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await tap(x,y);await pg.wait_for_timeout(600)
    if await pg.evaluate("!!__TD.tut"):
        g=await geo();chk(not g['vis'],f'{name} star pill shown during the tutorial')
    else: chk(False,f'{name} fresh save did not start the tutorial')
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    for sid in [1,8]:
        await pg.evaluate("(s)=>{__TD.startStage(s);__TD.G.speed=1;__TD.G.q.forEach(w=>{w.t=w.next=1e6})}",sid);await pg.wait_for_timeout(500)
        g=await geo();tag=f'{name} st{sid}'
        chk(g['vis'],f'{tag} pill hidden');chk(g['lit']==3,f'{tag} start lit {g["lit"]}')
        P=g['pr'];chk(P['x']>=0 and P['y']>=0 and P['x']+P['w']<=g['iw'] and P['y']+P['h']<=g['ih'],f'{tag} pill off screen {P}')
        for q in g['others']: chk(not ov(P,q),f'{tag} pill overlaps HUD {P} {q}')
        chk(g['tall'],f'{tag} pill tap area < 44px')
        # tap at 3 stars explains the rule
        await hidetoast();await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo()
        chk('零漏怪' in g['toast'] and '★★' in g['toast'],f'{tag} 3-star tap toast {g["toast"]!r}')
        if sid==1: await pg.screenshot(path=f'/tmp/tdstar_{name}_3.png')
        # first leak: 2 stars, drop anim on the third, toast
        await pg.wait_for_timeout(2100);await hidetoast();await leakTo(1);g=await geo()
        chk(g['leak']==1 and g['lit']==2 and g['cur']==2,f'{tag} after 1 leak lit={g["lit"]} leak={g["leak"]}')
        chk(g['drop']==[False,False,True],f'{tag} drop anim {g["drop"]}')
        chk('★★' in g['toast'] and '漏怪 1' in g['toast'],f'{tag} star-loss toast {g["toast"]!r}')
        if sid==1: await pg.screenshot(path=f'/tmp/tdstar_{name}_2.png')
        # second leak: still 2 stars, no star toast
        await pg.wait_for_timeout(2100);await hidetoast();await leakTo(2);g=await geo()
        chk(g['lit']==2,f'{tag} after 2 leaks lit {g["lit"]}');chk('最高' not in g['toast'],f'{tag} star toast without star loss {g["toast"]!r}')
        await hidetoast();await tap(P['x']+P['w']/2,P['y']+P['h']/2);g=await geo()
        chk('已漏 2' in g['toast'] and '再漏 1' in g['toast'],f'{tag} 2-leak tap toast {g["toast"]!r}')
        await pg.wait_for_timeout(2100);await hidetoast();await leakTo(3);g=await geo()
        chk(g['lit']==1 and g['drop'][1],f'{tag} after 3 leaks lit={g["lit"]} drop={g["drop"]}')
        chk('★' in g['toast'] and '漏怪 3' in g['toast'],f'{tag} 1-star toast {g["toast"]!r}')
        if sid==1: await pg.screenshot(path=f'/tmp/tdstar_{name}_1.png')
        # resume: right stars, no animation, no toast
        await pg.wait_for_timeout(2100);await hidetoast()
        await pg.evaluate("()=>{const G=__TD.G;G.en.forEach(e=>{e.dead=true});G.en.length=0;const s=__TD.liveSnap();__TD.restoreLive(s)}");await pg.wait_for_timeout(500)
        g=await geo();chk(g['lit']==1 and not any(g['drop']),f'{tag} resume lit={g["lit"]} drop={g["drop"]}');chk(g['toast']=='' or '最高' not in g['toast'],f'{tag} resume toast {g["toast"]!r}')
    # boss mode: pill still never overlaps
    await pg.evaluate("()=>{__TD.startStage(17);__TD.spawnE('lady',0);__TD.G.paused=false}");await pg.wait_for_timeout(800)
    g=await geo();P=g['pr']
    for q in g['others']: chk(not ov(P,q),f'{name} boss pill overlaps HUD {P} {q}')
    await pg.screenshot(path=f'/tmp/tdstar_{name}_boss.png')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
