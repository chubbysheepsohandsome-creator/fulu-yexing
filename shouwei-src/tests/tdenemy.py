# Enemy info card: tapping an enemy on the battlefield opens a card (name, live HP, attack/defence/speed, traits,
# counter tips, status). 3 phone sizes + tablet, real touch. The card is fully on screen, never covers the tapped
# enemy, the HUD or the card rail, close button >=44px; HP refreshes live; it moves away if the enemy walks under it;
# ✕ / tapping the same enemy / tapping empty ground closes it; it closes when the enemy dies; in tap-to-deploy mode
# a tap deploys instead of opening it; tapping a deployed unit still opens the unit panel. Every enemy type (incl.
# bosses with the most traits) fits on screen. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w'] and a['x']+a['w']>b['x'] and a['y']<b['y']+b['h'] and a['y']+a['h']>b['y']
GEO="""(()=>{const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};const p=document.getElementById('epanel');
 const hud=[...document.querySelectorAll('#hud .pill,#hudR .btn')].map(r),bar=[...document.querySelectorAll('#bar .dc')].map(r);
 const e=__TD.selE;let ec=null,er=0;if(e){const s=__TD.eScreen(e);ec=__TD.toClient(s[0],s[1]);er=e.T.r*__TD.map.T}
 return {vis:!p.classList.contains('hide'),p:r(p),x:r(p.querySelector('.ex')||p),hud,bar,ec,er,iw:innerWidth,ih:innerHeight,sel:!!e,
   name:(p.querySelector('.eh b')||{}).textContent||'',hp:(p.querySelector('.hb span')||{}).textContent||'',bw:(p.querySelector('.hb i')||{style:{}}).style.width,
   sx:(p.querySelector('.sx')||{}).textContent||'',sh:p.scrollHeight,ch:p.clientHeight}})()"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(180)
    async def geo(): return await pg.evaluate(GEO)
    def card_ok(g,tag):
        P=g['p'];chk(g['vis'],f'{name} {tag} card not visible')
        chk(P['x']>=-1 and P['y']>=-1 and P['x']+P['w']<=g['iw']+1 and P['y']+P['h']<=g['ih']+1,f'{name} {tag} card off screen {P}')
        chk(g['sh']<=g['ch']+1,f'{name} {tag} card content clipped {g["sh"]}>{g["ch"]}')
        X=g['x'];chk(X['w']>=43.5 and X['h']>=43.5,f'{name} {tag} close button small {X}')
        for q in g['hud']: chk(not ov(P,q),f'{name} {tag} card covers HUD {q}')
        for q in g['bar']: chk(not ov(P,q),f'{name} {tag} card covers card rail {q}')
        if g['ec']:
            ex,ey=g['ec'];r=g['er']
            chk(not ov(P,{'x':ex-r,'y':ey-r,'w':2*r,'h':2*r}),f'{name} {tag} card covers its enemy {P} {g["ec"]}')
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false;__TD.startStage(1);__TD.G.speed=3}""")
    # wait until a few enemies are well inside the map
    for i in range(150):
        await pg.wait_for_timeout(100)
        n=await pg.evaluate("__TD.G.en.filter(e=>!e.dead&&e.x>1.6).length")
        if n>=2: break
    await pg.evaluate("__TD.G.paused=true")
    tgt=await pg.evaluate("(()=>{const G=__TD.G;const i=G.en.findIndex(e=>!e.dead&&e.x>1.6);const e=G.en[i];window._E=e;const s=__TD.eScreen(e);return {i,c:__TD.toClient(s[0],s[1]),n:e.T.n,hp:e.hp}})()")
    chk(tgt['i']>=0,f'{name} no enemy on map')
    await tap(*tgt['c'])
    g=await geo();ok=await pg.evaluate("__TD.selE===window._E")
    chk(ok,f'{name} tap did not select the enemy')
    chk(tgt['n'] in g['name'],f'{name} wrong name {g["name"]} vs {tgt["n"]}')
    chk(g['hp'].startswith(str(int(-(-tgt['hp']//1)))),f'{name} hp text {g["hp"]} vs {tgt["hp"]}')
    chk('出口' in g['sx'] or '挡住' in g['sx'],f'{name} status line {g["sx"]}')
    card_ok(g,'open');await pg.screenshot(path=f'/tmp/en_{name}_open.png')
    # live HP refresh
    await pg.evaluate("window._E.hp=window._E.maxHp*.5");await pg.wait_for_timeout(450)
    g=await geo();bw=float(g['bw'].rstrip('%') or 0)
    chk(abs(bw-50)<1.5 and g['hp'].startswith(str(int(-(-(await pg.evaluate('window._E.maxHp'))*.5//1)))),f'{name} hp not refreshed {g["bw"]} {g["hp"]}')
    # enemy walks under the card -> card moves away
    await pg.evaluate("""(()=>{const p=document.getElementById('epanel'),M=__TD.map,e=window._E;e.x=(p.offsetLeft+p.offsetWidth/2-M.OX)/M.T;e.y=(p.offsetTop+p.offsetHeight/2-M.OY)/M.T})()""")
    await pg.wait_for_timeout(450);g=await geo();card_ok(g,'moved')
    await pg.evaluate("(()=>{const e=window._E,G=__TD.G;const t=G.en.find(o=>o!==e&&!o.dead)||e;})()")
    # ✕ closes
    X=g['x'];await tap(X['x']+X['w']/2,X['y']+X['h']/2)
    g=await geo();chk(not g['vis'] and not g['sel'],f'{name} ✕ did not close')
    # put the enemy back on the path and re-open; tapping it again closes
    await pg.evaluate("(()=>{const e=window._E,G=__TD.G;const s=G.spawns[0];e.x=s[0]+2.5;e.y=s[1]+.5;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(G.dist[r][c]===Math.max(4,Math.floor(G.dist[s[1]][s[0]]/2))&&!G.en.some(o=>o!==e&&Math.hypot(o.x-c-.5,o.y-r-.5)<1.6)){e.x=c+.5;e.y=r+.5}})()")
    c=await pg.evaluate("(()=>{const s=__TD.eScreen(window._E);return __TD.toClient(s[0],s[1])})()")
    await tap(*c);g=await geo();chk(g['vis'],f'{name} re-open failed');card_ok(g,'reopen')
    await tap(*c);g=await geo();chk(not g['vis'],f'{name} second tap on same enemy did not close')
    # tap empty ground closes
    await tap(*c);far=await pg.evaluate("""(()=>{const G=__TD.G,M=__TD.map;let best=null,bd=-1;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(G.units.some(u=>u.c===c&&u.r===r))continue;const X=M.OX+(c+.5)*M.T,Y=M.OY+(r+.5)*M.T;const p=document.getElementById('epanel');if(X>p.offsetLeft-10&&X<p.offsetLeft+p.offsetWidth+10&&Y>p.offsetTop-10&&Y<p.offsetTop+p.offsetHeight+10)continue;let d=1e9;for(const e of G.en)if(!e.dead)d=Math.min(d,Math.hypot(e.x-c-.5,e.y-r-.5));if(d>bd){bd=d;best=[c,r]}}return __TD.tileCenter(best[0],best[1])})()""")
    await tap(*far);g=await geo();chk(not g['vis'] and not g['sel'],f'{name} tap on empty ground did not close')
    # closes when the enemy dies
    await tap(*c);g=await geo();chk(g['vis'],f'{name} open before kill failed')
    await pg.evaluate("window._E.dead=true;window._E.hp=0;__TD.G.paused=false");await pg.wait_for_timeout(500);await pg.evaluate("__TD.G.paused=true")
    g=await geo();chk(not g['vis'] and not g['sel'],f'{name} card stayed after enemy died')
    # tap-to-deploy mode: tapping an enemy deploys/toasts, never opens the card
    await pg.evaluate("__TD.G.dp=99")
    e2=await pg.evaluate("(()=>{const G=__TD.G;const e=G.en.find(o=>!o.dead);if(!e)return null;window._E2=e;const s=__TD.eScreen(e);return __TD.toClient(s[0],s[1])})()")
    card=await pg.evaluate("(()=>{const G=__TD.G;const d=[...document.querySelectorAll('#bar .dc')].find(x=>!G.units.some(u=>u.id===x.dataset.id)&&__TD.HC[x.dataset.id].cls!=='medic');const q=d.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
    if e2:
        await tap(*card);await tap(*e2);g=await geo();chk(not g['vis'],f'{name} card opened while in tap-to-deploy mode')
    # deployed unit still opens the unit panel
    uc=await pg.evaluate("(()=>{const G=__TD.G;let u=G.units[0];if(!u){const id=Object.keys(__TD.SV.owned).find(k=>__TD.SV.squad.includes(k)&&!__TD.HC[k].cls.match(/sword|guard/));for(let r=0;r<G.map.length&&!u;r++)for(let c=0;c<G.map[0].length&&!u;c++)if(__TD.canPlace(id,c,r)){__TD.deploy(id,c,r);u=G.units[G.units.length-1]}}return __TD.tileCenter(u.c,u.r)})()")
    await pg.evaluate("for(const e of __TD.G.en)e.x=-5;__TD.G.pick=null;__TD.G.drag=null")
    await tap(*uc);vis=await pg.evaluate("[!document.getElementById('upanel').classList.contains('hide'),!document.getElementById('epanel').classList.contains('hide')]")
    chk(vis[0] and not vis[1],f'{name} unit tap panels {vis}')
    await pg.evaluate("document.getElementById('upanel').classList.add('hide');__TD.G.selU=null")
    # every enemy type fits (bosses have the most traits/tips)
    bad=await pg.evaluate("""(()=>{const G=__TD.G,out=[];const s=G.spawns[0];for(const k in __TD.ET){const T0=__TD.ET[k];const e={type:k,T:T0,x:Math.min(G.map[0].length-1.5,s[0]+3.5),y:s[1]+.5,hp:T0.hp,maxHp:T0.hp,atk:T0.atk,def:T0.def,sp:T0.sp,dead:false,blk:null,frz:1,burn:1};G.en.push(e);__TD.showE(e);
      const p=document.getElementById('epanel'),q=p.getBoundingClientRect();if(q.left<-1||q.top<-1||q.right>innerWidth+1||q.bottom>innerHeight+1||p.scrollHeight>p.clientHeight+1)out.push(k+':'+Math.round(q.top)+'-'+Math.round(q.bottom));G.en.pop()}__TD.G.selE=null;p=null;return out})()""")
    chk(not bad,f'{name} enemy types overflow {bad}')
    # boss screenshot
    await pg.evaluate("""(()=>{const G=__TD.G,T0=__TD.ET.lady,s=G.spawns[0];const e={type:'lady',T:T0,x:s[0]+2.5,y:s[1]+.5,hp:T0.hp*.6,maxHp:T0.hp,atk:T0.atk,def:T0.def,sp:T0.sp,dead:false,blk:null,frz:0,burn:2};G.en.push(e);__TD.showE(e)})()""")
    await pg.wait_for_timeout(400);g=await geo();card_ok(g,'boss');await pg.screenshot(path=f'/tmp/en_{name}_boss.png')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'ok' if not [f for f in fails if f.startswith(name+' ')] else 'FAILED')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
