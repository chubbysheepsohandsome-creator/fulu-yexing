# 提前召唤：场上没有妖物、没有正在出怪的妖潮、下一波还要等 ≥6 秒时，在下一波入口旁出现「▶▶ 提前召唤」按钮，
# 显示「下一波 N 秒 · 符力 +B」。真实触摸点一下：之后所有未出的妖潮整体提前（下一波 3 秒后到，相对间隔不变），
# 符力 +B（B = round((N-3)*0.6)，至少 2），提示一次，按钮消失，妖物随后真的出现。
# 3 种手机尺寸 + 平板：按钮 ≥44px、在屏内且在地图内、不压 HUD / 角色卡 / 已部署角色；场上有妖物、正在出怪、
# 下一波 <6 秒、暂停、点选卡片、打开角色卡、结算、回主页、新手引导中都不显示；续玩存档保留提前后的时间。RESULT 行必须为 0 failures。
import asyncio,os,math
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
GEO="""(()=>{const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};const B=document.getElementById('bCall'),G=__TD.G,M=__TD.map;
 const vis=getComputedStyle(B).display!=='none';const br=r(B);
 const hud=[...document.querySelectorAll('#hud .pill,#hudR .btn,#bar .dc')].filter(e=>e.offsetParent).map(r);
 const box=(ax,ay,w,h)=>{const a=__TD.toClient(ax,ay),b=__TD.toClient(ax+w,ay+h);return {x:Math.min(a[0],b[0]),y:Math.min(a[1],b[1]),w:Math.abs(b[0]-a[0]),h:Math.abs(b[1]-a[1])}};
 const units=G?G.units.map(u=>{const R=M.T*.4,X=M.OX+u.x*M.T,Y=M.OY+u.y*M.T-(G.map[u.r][u.c]==='#'?M.T*.14:0);return box(X-R,Y-R,R*2,R*2)}):[];
 const map=G?box(M.OX,M.OY,M.T*G.map[0].length,M.T*G.map.length):null;const t=document.getElementById('toast');
 return {vis,br,hud,units,map,iw:innerWidth,ih:innerHeight,txt:B.textContent,toast:t.classList.contains('on')?t.textContent:'',ci:__TD.callInfo()?{lead:__TD.callInfo().lead,bonus:__TD.callInfo().bonus}:null}})()"""
# clear the first waves, leave the field empty with a long gap before the next wave
GAP="""(gt)=>{const G=__TD.G;G.en.forEach(e=>e.dead=true);G.en.length=0;for(const w of G.q)if(w.t<gt){w.left=0}G.t=gt;G.dp=20;G.paused=false;G.speed=1}"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    async def geo(): return await pg.evaluate(GEO)
    async def vis(): await pg.wait_for_timeout(450);return (await geo())['vis']
    # fresh save: tutorial on 1-1, button never shows even with a long gap
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    x,y=await pg.evaluate("(()=>{const r=document.querySelector('.stg.cur').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await tap(x,y);await pg.wait_for_timeout(600)
    if await pg.evaluate("!!__TD.tut"):
        await pg.evaluate("()=>{const G=__TD.G;G.t=12;G.q.forEach(w=>{if(w.t<20)w.left=0})}")
        chk(not await vis(),f'{name} call button shown during the tutorial')
    else: chk(False,f'{name} fresh save did not start the tutorial')
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    for sid in [0,3]:
        tag=f'{name} st{sid}'
        await pg.evaluate("(s)=>{__TD.startStage(s);__TD.G.speed=1}",sid);await pg.wait_for_timeout(300)
        chk(not await vis(),f'{tag} shown at battle start (next wave close)')
        gt=12 if sid==0 else 38
        await pg.evaluate(GAP,gt)
        # pack some units around the next wave's entrance so placement must avoid them
        await pg.evaluate("""()=>{const G=__TD.G;const ci=__TD.callInfo();if(!ci)return;const sp=G.spawns[ci.w.sp%G.spawns.length];let k=0;const ids=__TD.SV.squad;
          for(let d=1;d<=4&&k<4;d++)for(const [dc,dr] of [[d,0],[0,-1],[0,1],[d,-1],[d,1],[-1,0]]){const c=sp[0]+dc,r=sp[1]+dr;if(r<0||c<0||r>=G.map.length||c>=G.map[0].length)continue;const id=ids.find(i=>!G.units.some(u=>u.id===i)&&__TD.canPlace(i,c,r));if(id&&k<4){G.dp=99;__TD.deploy(id,c,r);k++}}
          G.dp=20;G.units.forEach(u=>u.undoT=-1)}""")
        await pg.wait_for_timeout(500);g=await geo()
        chk(g['vis'],f'{tag} call button not shown with a clear field and long gap')
        if not g['vis']: continue
        B=g['br'];ci=g['ci']
        chk(min(B['w'],B['h'])>=44,f'{tag} button smaller than 44px {B}')
        chk(B['x']>=0 and B['y']>=0 and B['x']+B['w']<=g['iw']+.5 and B['y']+B['h']<=g['ih']+.5,f'{tag} button off screen {B}')
        M=g['map'];chk(B['x']>=M['x']-.5 and B['y']>=M['y']-.5 and B['x']+B['w']<=M['x']+M['w']+.5 and B['y']+B['h']<=M['y']+M['h']+.5,f'{tag} button outside the map {B} {M}')
        for q in g['hud']: chk(not ov(B,q),f'{tag} button overlaps HUD/card {B} {q}')
        for q in g['units']: chk(not ov(B,q),f'{tag} button covers a unit {B} {q}')
        chk('提前召唤' in g['txt'] and f'符力 +{ci["bonus"]}' in g['txt'] and f'下一波 {math.ceil(ci["lead"])} 秒' in g['txt'],f'{tag} label {g["txt"]!r} vs {ci}')
        exp=max(2,round((ci['lead']-3)*.6));chk(ci['bonus']==exp,f'{tag} bonus {ci["bonus"]} expected {exp}')
        await pg.screenshot(path=f'/tmp/tdcall_{name}_{sid}.png')
        # negative cases
        await pg.evaluate("__TD.G.paused=true");chk(not await vis(),f'{tag} shown while paused');await pg.evaluate("__TD.G.paused=false")
        await pg.evaluate("__TD.G.pick={id:__TD.SV.squad.find(i=>!__TD.G.units.some(u=>u.id===i))||__TD.SV.squad[0]}");chk(not await vis(),f'{tag} shown while a card is picked');await pg.evaluate("__TD.G.pick=null")
        nu=await pg.evaluate("__TD.G.units.length");chk(nu>0,f'{tag} no units deployed near the entrance')
        if nu: await pg.evaluate("__TD.showUnitPanel(__TD.G.units[0])");chk(not await vis(),f'{tag} shown with the unit card open');await pg.evaluate("document.getElementById('upanel').classList.add('hide');__TD.G.selU=null")
        await pg.evaluate("()=>{__TD.spawnE('imp',0);const e=__TD.G.en[__TD.G.en.length-1];e.hp=e.maxHp=e.hpT=1e9}");chk(not await vis(),f'{tag} shown with an enemy on the field');await pg.evaluate("__TD.G.en.forEach(e=>e.dead=true);__TD.G.en.length=0")
        await pg.evaluate("()=>{const G=__TD.G,w=G.q.find(w=>w.left===w.n);w.left=w.n-1;G._w=w}");chk(not await vis(),f'{tag} shown while a wave is still spawning');await pg.evaluate("()=>{const w=__TD.G._w;w.left=w.n}")
        await pg.evaluate("()=>{const G=__TD.G;let nx=null;for(const w of G.q)if(w.left===w.n&&(!nx||w.t<nx.t))nx=w;G._t=G.t;G.t=nx.t-5}");chk(not await vis(),f'{tag} shown with next wave <6 s away');await pg.evaluate("__TD.G.t=__TD.G._t")
        await pg.evaluate("(gt)=>{__TD.G.t=gt}",gt);ok=await vis()
        chk(ok,f'{tag} not shown again after negatives')
        # real tap
        before=await pg.evaluate("()=>{const G=__TD.G;return {t:G.t,dp:G.dp,q:G.q.filter(w=>w.left===w.n).map(w=>w.t)}}")
        await pg.evaluate("document.getElementById('toast').classList.remove('on')")
        await pg.evaluate("(gt)=>{__TD.G.t=gt;__TD.G._nx=__TD.callInfo().w}",gt);await pg.wait_for_timeout(350);g=await geo();ci=g['ci'];B=g['br'];await tap(B['x']+B['w']/2,B['y']+B['h']/2)
        after=await pg.evaluate("()=>{const G=__TD.G;return {t:G.t,dp:G.dp,calls:G.calls||0,q:G.q.filter(w=>w.left===w.n).map(w=>w.t),nx:Math.min(...G.q.filter(w=>w.left===w.n).map(w=>w.t))-G.t}}")
        g2=await geo()
        chk(after['calls']==1,f'{tag} tap did not call ({after["calls"]})')
        chk(abs(after['nx']-3)<.5,f'{tag} next wave in {after["nx"]:.2f}s, expected ~3')
        sk=[a-b for a,b in zip(before['q'],after['q'])];chk(len(sk)>0 and max(sk)-min(sk)<1e-6,f'{tag} waves not shifted uniformly {sk}')
        gain=after['dp']-before['dp']-(after['t']-before['t'])*1.1;chk(abs(gain-ci['bonus'])<.6,f'{tag} 符力 gain {gain:.2f} expected {ci["bonus"]}')
        chk('提前召唤' in g2['toast'] and f'+{ci["bonus"]}' in g2['toast'],f'{tag} toast {g2["toast"]!r}')
        chk(not g2['vis'],f'{tag} button still visible after calling')
        # resume keeps the shifted times
        rs=await pg.evaluate("()=>{const s=__TD.liveSnap();return s.q.filter(w=>w.left===w.n).map(w=>w.t)}")
        chk(rs==after['q'],f'{tag} live save lost shifted wave times')
        await pg.wait_for_timeout(3600)
        sp=await pg.evaluate("()=>{const G=__TD.G,w=G._nx;return w.left<w.n}");chk(sp,f'{tag} called wave did not spawn')
        chk(not await vis(),f'{tag} shown while the called wave is on the field')
        if sid==0: await pg.screenshot(path=f'/tmp/tdcall_{name}_after.png')
        await pg.evaluate("__TD.G.over=true");chk(not await vis(),f'{tag} shown after the battle ended')
    # home
    await pg.evaluate("()=>{__TD.startStage(0);__TD.G.speed=1}");await pg.evaluate(GAP,12);await pg.wait_for_timeout(500)
    chk((await geo())['vis'],f'{name} not shown before going home')
    await pg.evaluate("()=>{__TD.G.over=true;__TD.home()}");await pg.wait_for_timeout(300)
    vh=await pg.evaluate("(()=>{const B=document.getElementById('bCall');return getComputedStyle(B).display!=='none'})()");chk(not vh,f'{name} shown on the home screen')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
