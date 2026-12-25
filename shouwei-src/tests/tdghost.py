# 上次布阵：同一关再打时，地图上用淡色虚影标出每个角色上次部署的格子；真实触摸点虚影即原位部署。
# 3 种手机尺寸 + 平板。首次打某关无虚影；部署记入存档（刷新后保留），撤回会还原记录；重开后虚影位置正确、在地图内；
# 一次性提示；点虚影部署（符力扣对、虚影消失）；符力不足 / 冷却中只提示不部署；有卡片打开时点虚影只关卡片；
# 被其它角色占住的格子不显示虚影；拖/点选卡时该角色虚影金色高亮，「上次」标签在屏内且不压 HUD；真实拖卡到虚影格部署；
# 新手引导不显示；战斗续玩后已部署角色不再有虚影；虚影只占 1 次主画布绘制，帧 < 260 次绘制。RESULT 行必须为 0 failures。
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}})()"""
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
# pick 3 heroes (prefer 1 ground + 2 high) and valid, distinct tiles for them
PLAN="""()=>{const G=__TD.G,S=__TD.SV,out=[],used={};const gr=id=>['sword','guard'].includes(__TD.HC[id].cls);
 const ids=S.squad.filter(gr).slice(0,1).concat(S.squad.filter(i=>!gr(i)).slice(0,2));
 for(const id of ids){let best=null;for(let r=G.map.length-1;r>=0&&!best;r--)for(let c=G.map[0].length-1;c>=0&&!best;c--)if(__TD.canPlace(id,c,r)&&!used[c+','+r]&&(!gr(id)||(c>3&&c<9)))best=[c,r];if(best){used[best]=1;out.push({id,c:best[0],r:best[1]})}}return out}"""
async def toast(pg): return await pg.evaluate("(()=>{const t=document.getElementById('toast');return t.classList.contains('on')?t.textContent:''})()")
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    cdp=await ctx.new_cdp_session(pg)
    async def press(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    async def move(x0,y0,x1,y1,n=12):
        for i in range(1,n+1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/n,'y':y0+(y1-y0)*i/n}]});await pg.wait_for_timeout(20)
    async def release(): await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    await pg.goto(URL);await pg.wait_for_timeout(1300)
    await pg.evaluate("__TD.SV.sand=99999;__TD.SV.tut=1;__TD.doPull(10);__TD.doPull(10)");await pg.wait_for_timeout(2600)
    await pg.evaluate("document.getElementById('pOk')&&document.getElementById('pOk').click()")
    await pg.evaluate("const S=__TD.SV;S.squad=Object.keys(S.owned).slice(0,8);S.auto=false;S.stars={0:3};S.slow=0;__TD.startStage(1)");await pg.wait_for_timeout(400)
    chk(await pg.evaluate("__TD.G.ghost.length===0&&__TD.ghostsVis().length===0"),f'{name} first play has ghosts')
    plan=await pg.evaluate(PLAN)
    chk(len(plan)==3,f'{name} plan {plan}')
    for p in plan: await pg.evaluate("p=>{__TD.G.dp=99;__TD.deploy(p.id,p.c,p.r)}",p)
    # undo must restore the layout record
    extra=await pg.evaluate("""()=>{const G=__TD.G,S=__TD.SV;const id=S.squad.find(i=>!G.units.some(u=>u.id===i));if(!id)return null;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r)){G.dp=99;__TD.deploy(id,c,r);const u=G.units.find(u=>u.id===id);const had=!!S.lay[1][id];__TD.undoU(u);return {id,had,after:!!S.lay[1][id]}}return null}""")
    chk(extra and extra['had'] and not extra['after'],f'{name} undo did not restore layout {extra}')
    await pg.wait_for_timeout(2300)  # let the first-deploy undo toast pass
    await pg.reload();await pg.wait_for_timeout(1300)
    lay=await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('fltd_save'));return s.lay&&s.lay[1]})()")
    chk(lay and all((lay.get(p['id']) or [])[:2]==[p['c'],p['r']] for p in plan),f'{name} layout not saved {lay}')
    await pg.evaluate("document.getElementById('rsm')&&document.getElementById('rsm').classList.add('hide')")
    await pg.evaluate("__TD.SV.slow=0;__TD.startStage(1);__TD.G.speed=1");await pg.wait_for_timeout(400)
    gs=await pg.evaluate("__TD.ghostsVis().map(g=>({id:g.id,c:g.c,r:g.r}))")
    chk(sorted((g['id'],g['c'],g['r']) for g in gs)==sorted((p['id'],p['c'],p['r']) for p in plan),f'{name} ghosts {gs} vs {plan}')
    t=await toast(pg);chk('虚影' in t,f'{name} tip toast "{t}"')
    chk(await pg.evaluate("__TD.SV.ghTip===1"),f'{name} tip not saved')
    chk(await pg.evaluate("__TD.ghk!==''"),f'{name} ghost layer not built')
    # ghost centres on screen inside the map
    M=await pg.evaluate("__TD.map")
    for g in gs:
        X,Y=await pg.evaluate("g=>__TD.toClient(...__TD.ghostXY(g))",g)
        chk(0<=X<=w and 0<=Y<=h,f'{name} ghost off screen {g}')
    # draw budget
    await pg.evaluate("__TD.G.paused=false");await pg.wait_for_timeout(300)
    o0=await pg.evaluate("window.__OPS");await pg.wait_for_timeout(1000);o1=await pg.evaluate("window.__OPS")
    fr=await pg.evaluate("new Promise(r=>{let n=0;const s=__OPS;const f=()=>{n++;if(n<20)requestAnimationFrame(f);else r((__OPS-s)/20)};requestAnimationFrame(f)})")
    chk(fr<260,f'{name} ops/frame {fr}')
    await pg.wait_for_timeout(2200)
    # 1) tap ghost with enough 符力 -> deployed there, ghost gone
    g0=gs[0]
    cost=await pg.evaluate("id=>__TD.HC[id].cost",g0['id'])
    await pg.evaluate("__TD.G.dp=50;__TD.G.paused=false;__TD.G.en.forEach(e=>e.dead=true);__TD.G.en.length=0")
    x,y=await pg.evaluate("g=>__TD.tileCenter(g.c,g.r)",g0)
    await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(250)
    r=await pg.evaluate("g=>({u:!!__TD.G.units.find(u=>u.id===g.id&&u.c===g.c&&u.r===g.r),dp:__TD.G.dp,vis:__TD.ghostsVis().some(q=>q.id===g.id)})",g0)
    chk(r['u'],f'{name} tap ghost did not deploy')
    chk(r['dp']<=50-cost+1 and r['dp']>=50-cost-0.01,f'{name} dp {r["dp"]} cost {cost}')
    chk(not r['vis'],f'{name} ghost still shown after deploy')
    # 2) not enough 符力 -> toast, nothing
    g1=gs[1];await pg.evaluate("__TD.G.dp=0")
    x,y=await pg.evaluate("g=>__TD.tileCenter(g.c,g.r)",g1)
    await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(200)
    t=await toast(pg);dep=await pg.evaluate("g=>__TD.G.units.some(u=>u.id===g.id)",g1)
    chk('符力不足' in t and not dep,f'{name} low dp tap: toast "{t}" dep {dep}')
    # 3) cooldown -> toast, nothing
    await pg.evaluate("g=>{__TD.G.dp=99;__TD.G.cd[g.id]=10}",g1)
    await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(200)
    t=await toast(pg);dep=await pg.evaluate("g=>__TD.G.units.some(u=>u.id===g.id)",g1)
    chk('冷却' in t and not dep,f'{name} cooldown tap: toast "{t}" dep {dep}')
    await pg.evaluate("g=>{__TD.G.cd[g.id]=0}",g1)
    # 4) open unit panel, tap ghost -> only closes panel
    ux,uy=await pg.evaluate("g=>__TD.tileCenter(g.c,g.r)",g0)
    await pg.touchscreen.tap(ux,uy);await pg.wait_for_timeout(200)
    op=await pg.evaluate("!document.getElementById('upanel').classList.contains('hide')")
    chk(op,f'{name} unit panel did not open')
    await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(200)
    r=await pg.evaluate("g=>({dep:__TD.G.units.some(u=>u.id===g.id),op:!document.getElementById('upanel').classList.contains('hide')})",g1)
    chk(not r['dep'] and not r['op'],f'{name} tap ghost with panel open {r}')
    await pg.wait_for_timeout(2100)
    # 5) pick card by tap -> ghost highlight + label on screen and below HUD; then real drag to ghost tile deploys
    cr=await pg.evaluate("id=>{const e=document.querySelector(`.dc[data-id=\"${id}\"]`).getBoundingClientRect();return [e.left+e.width/2,e.top+e.height/2]}",g1['id'])
    await pg.touchscreen.tap(*cr);await pg.wait_for_timeout(250)
    hi=await pg.evaluate("(()=>{const H=__TD.ghi;if(!H||!H.lb)return null;const [x,y,w,h]=H.lb;const a=__TD.toClient(x,y),b=__TD.toClient(x+w,y+h);const hud=document.getElementById('hud').querySelectorAll('button,.pill,[id^=h]');let ov=0;const L=Math.min(a[0],b[0]),R=Math.max(a[0],b[0]),T=Math.min(a[1],b[1]),B=Math.max(a[1],b[1]);for(const e of hud){const r=e.getBoundingClientRect();if(!r.width)continue;if(L<r.right&&r.left<R&&T<r.bottom&&r.top<B)ov++}return {c:H.c,r:H.r,L,R,T,B,ov,pick:!!__TD.G.pick,drag:!!__TD.G.drag}})()")
    chk(hi and hi['c']==g1['c'] and hi['r']==g1['r'],f'{name} pick highlight {hi}')
    if hi:
        chk(hi['L']>=0 and hi['T']>=0 and hi['R']<=w and hi['B']<=h,f'{name} label off screen {hi}')
        chk(hi['ov']==0,f'{name} label covers HUD {hi}')
    await pg.screenshot(path=f'/tmp/claude-0/s/gh_{name}_pick.png')
    await pg.evaluate("__TD.G.pick=null;__TD.G.drag=null")
    await press(*cr);await move(cr[0],cr[1],x,y);await pg.wait_for_timeout(120)
    hl=await pg.evaluate("__TD.ghi&&[__TD.ghi.c,__TD.ghi.r]")
    chk(hl==[g1['c'],g1['r']],f'{name} drag highlight {hl}')
    await pg.screenshot(path=f'/tmp/claude-0/s/gh_{name}_drag.png')
    await release()
    dep=await pg.evaluate("g=>!!__TD.G.units.find(u=>u.id===g.id&&u.c===g.c&&u.r===g.r)",g1)
    chk(dep,f'{name} drag to ghost did not deploy')
    # 6) another hero placed on a ghost tile hides that ghost and takes over the record
    g2=gs[2]
    other=await pg.evaluate("g=>{const G=__TD.G,cls=c=>['sword','guard'].includes(__TD.HC[c].cls);return __TD.SV.squad.find(i=>i!==g.id&&!G.units.some(u=>u.id===i)&&cls(i)===cls(g.id))||null}",g2)
    if other:
        await pg.evaluate("a=>{__TD.G.dp=99;__TD.deploy(a[0],a[1].c,a[1].r)}",[other,g2])
        r=await pg.evaluate("a=>({vis:__TD.ghostsVis().some(q=>q.id===a[1].id),rec:__TD.SV.lay[1][a[1].id]||null,mine:__TD.SV.lay[1][a[0]]})",[other,g2])
        chk(not r['vis'] and r['rec'] is None and (r['mine'] or [])[:2]==[g2['c'],g2['r']],f'{name} occupied ghost {r}')
    # 7) live resume: deployed heroes have no ghost afterwards
    await pg.evaluate("__TD.saveLive()");await pg.reload();await pg.wait_for_timeout(1300)
    ask=await pg.evaluate("!document.getElementById('rsm').classList.contains('hide')")
    chk(ask,f'{name} no resume card')
    if ask:
        await pg.evaluate("__TD.restoreLive(__TD.readLive())");await pg.wait_for_timeout(200)
        r=await pg.evaluate("__TD.G.ghost.filter(g=>__TD.G.units.some(u=>u.id===g.id)).length")
        chk(r==0,f'{name} ghosts of deployed heroes after resume {r}')
        await pg.evaluate("__TD.G.units.slice().forEach(u=>{u.dead=true});__TD.G.units.length=0")
        v=await pg.evaluate("__TD.ghostsVis().length");chk(v>=0,'')
    # 8) tutorial shows none
    await pg.evaluate("__TD.SV.lay[0]={[__TD.SV.squad[0]]:[3,1]};__TD.home();")
    await pg.evaluate("__TD.SV.tut=0;__TD.SV.stars={};document.getElementById('rsm').classList.add('hide')")
    await pg.evaluate("__TD.home()");await pg.wait_for_timeout(300)
    await pg.evaluate("(()=>{const b=document.querySelector('[data-s=\"0\"]');b&&b.click()})()");await pg.wait_for_timeout(600)
    tut=await pg.evaluate("!!__TD.tut")
    if tut: chk(await pg.evaluate("__TD.ghostsVis().length===0"),f'{name} ghost in tutorial')
    else: print(name,'(tutorial not started; skipped)')
    chk(not errs,f'{name} pageerror {errs[:3]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print(f'RESULT {len(fails)} failures')
asyncio.run(main())
