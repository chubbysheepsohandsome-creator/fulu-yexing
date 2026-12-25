# 自动布阵：重打关卡时按上次部署的先后顺序与格子自动部署。3 种手机尺寸 + 平板，真实触摸。
# 部署记录带先后时间并存档；首次打某关战前情报卡没有「自动布阵」按钮；有记录时按钮 ≥44px、在屏内、不与其它按钮重叠、文字不截断；
# 真实点按切换开/关并存档；开启后：符力不够时不部署且下一个角色的虚影上有金色符力进度环，够了按记录顺序一个个放回原格（不跳过排在前面的角色），
# 符力扣对；拖卡/点选卡、暂停、战前情报卡打开时不动；撤回的角色本局不再自动放；一次性提示并存档；
# 暂停菜单「自动布阵 开/关」≥44px、在屏内、不与其它暂停按钮重叠，真实点按「关」后不再自动部署并存档；新手引导不自动部署；
# 续玩后已部署的不重复，继续按顺序；帧 < 260 次主画布绘制；无 pageerror。RESULT 行必须为 0 failures。
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__ARC=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;if(k==='stroke'&&/255, ?215, ?122|255,215,122/.test(String(this.strokeStyle)+'')||(k==='stroke'&&this.strokeStyle==='#ffd77a'))window.__ARC++}return o.apply(this,arguments)}}})()"""
SHOT='/tmp/claude-0/s'
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
PLAN="""()=>{const G=__TD.G,S=__TD.SV,out=[],used={};const gr=id=>['sword','guard'].includes(__TD.HC[id].cls);
 const ids=S.squad.filter(gr).slice(0,2).concat(S.squad.filter(i=>!gr(i))).concat(S.squad.filter(gr).slice(2)).slice(0,4);
 for(const id of ids){let best=null;for(let r=G.map.length-1;r>=0&&!best;r--)for(let c=G.map[0].length-1;c>=0&&!best;c--)if(__TD.canPlace(id,c,r)&&!used[c+','+r])best=[c,r];if(best){used[best]=1;out.push({id,c:best[0],r:best[1]})}}return out}"""
def ov(a,b): return a['x']<b['x']+b['w']-0.5 and b['x']<a['x']+a['w']-0.5 and a['y']<b['y']+b['h']-0.5 and b['y']<a['y']+a['h']-0.5
RECT="sel=>[...document.querySelectorAll(sel)].filter(e=>e.offsetParent!==null).map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,t:e.textContent,cl:e.scrollWidth>e.clientWidth+1,ow:e.offsetWidth,oh:e.offsetHeight,id:e.id}})"
async def toast(pg): return await pg.evaluate("(()=>{const t=document.getElementById('toast');return t.classList.contains('on')?t.textContent:''})()")
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tapEl(sel):
        r=await pg.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}",sel)
        if not r: return False
        await pg.touchscreen.tap(r[0],r[1]);await pg.wait_for_timeout(250);return True
    await pg.goto(URL);await pg.wait_for_timeout(1300)
    await pg.evaluate("__TD.SV.sand=99999;__TD.SV.tut=1;__TD.SV.tutDone=1;__TD.doPull(10);__TD.doPull(10)");await pg.wait_for_timeout(2600)
    await pg.evaluate("document.getElementById('pOk')&&document.getElementById('pOk').click()")
    await pg.evaluate("const S=__TD.SV;S.squad=__TD.autoSquad();S.auto=false;S.stars={0:3};S.slow=0;S.ghTip=1;S.udTip=1;__TD.startStage(1)")
    await pg.wait_for_timeout(300)
    # 0) first play: briefing has no 自动布阵 button
    await pg.evaluate("__TD.home();__TD.startStage(1)");await pg.wait_for_timeout(200)
    await pg.evaluate("__TD.showBrief()")
    chk(await pg.evaluate("!document.getElementById('brAL')"),f'{name} first play shows 自动布阵 button')
    await pg.evaluate("document.getElementById('brGo').click()")
    plan=await pg.evaluate(PLAN)
    chk(len(plan)==4,f'{name} plan {plan}')
    order=[plan[2],plan[0],plan[3],plan[1]]
    for i,p in enumerate(order): await pg.evaluate("a=>{__TD.G.t=a[1];__TD.G.dp=99;__TD.deploy(a[0].id,a[0].c,a[0].r)}",[p,3+i*4])
    await pg.wait_for_timeout(200)
    await pg.reload();await pg.wait_for_timeout(1300)
    lay=await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('fltd_save'));return s.lay&&s.lay[1]})()")
    chk(lay and all(len(lay.get(p['id'],[]))==3 and lay[p['id']][:2]==[p['c'],p['r']] for p in plan),f'{name} layout+order not saved {lay}')
    await pg.evaluate("document.getElementById('rsm')&&document.getElementById('rsm').classList.add('hide')")
    # 1) replay from the stage page: briefing shows the toggle
    await pg.evaluate("__TD.startStage(1);__TD.showBrief()");await pg.wait_for_timeout(300)
    bb=await pg.evaluate(RECT,'#brf .bb .btn')
    al=[x for x in bb if x['id']=='brAL']
    chk(len(al)==1,f'{name} no 自动布阵 button {bb}')
    if al:
        a=al[0]
        chk(a['h']>=44 or a['w']>=44 and a['h']>=44,f'{name} toggle small {a}')
        chk(min(a['oh'],a['ow'])>=44,f'{name} toggle <44 {a}')
        chk(a['x']>=0 and a['y']>=0 and a['x']+a['w']<=w+0.5 and a['y']+a['h']<=h+0.5,f'{name} toggle off screen {a}')
        chk(not a['cl'],f'{name} toggle text clipped {a}')
        chk('关' in a['t'],f'{name} toggle default text {a["t"]}')
        for o in bb:
            if o['id']!='brAL': chk(not ov(a,o),f'{name} toggle overlaps {o["t"]}')
    clip=await pg.evaluate("(()=>{const c=document.querySelector('#brf .bc');return c.scrollHeight>c.clientHeight+1})()")
    chk(not clip,f'{name} briefing scrolls')
    await pg.screenshot(path=f'{SHOT}/al_{name}_brief.png')
    ok=await tapEl('#brAL')
    t=await toast(pg)
    st=await pg.evaluate("({on:__TD.SV.autoLay,txt:document.getElementById('brAL').textContent,cls:document.getElementById('brAL').classList.contains('on'),paused:__TD.G.paused,brief:__TD.G.brief})")
    chk(ok and st['on']==1 and '开' in st['txt'] and st['cls'],f'{name} toggle on {st}')
    chk('自动布阵' in t and '4' in t,f'{name} toggle toast "{t}"')
    chk(st['paused'] and st['brief'],f'{name} toggle started battle {st}')
    # nothing happens under the briefing
    await pg.evaluate("__TD.G.dp=99;__TD.update(0.05)")
    chk(await pg.evaluate("__TD.G.units.length===0"),f'{name} deployed under briefing')
    await pg.evaluate("__TD.G.dp=0;__TD.G.speed=0.0001")
    await pg.screenshot(path=f'{SHOT}/al_{name}_brief_on.png')
    await tapEl('#brGo')
    chk(await pg.evaluate("!__TD.G.paused&&!__TD.G.brief"),f'{name} 出战 did not start')
    # 2) ordered auto deploy
    want=[p['id'] for p in order]
    nx=await pg.evaluate("(()=>{const g=__TD.alNext();return g&&g.id})()")
    chk(nx==want[0],f'{name} next {nx} want {want[0]}')
    c0=await pg.evaluate("id=>__TD.HC[id].cost",want[0])
    await pg.evaluate("c=>{__TD.G.dp=c-0.6;__TD.update(0.01)}",c0)
    chk(await pg.evaluate("__TD.G.units.length===0"),f'{name} deployed without 符力')
    # ring drawn on the next ghost
    await pg.evaluate("__TD.G.speed=0.0001");a0=await pg.evaluate("window.__ARC");await pg.wait_for_timeout(400);a1=await pg.evaluate("window.__ARC")
    chk(a1>a0,f'{name} no 符力 ring on next ghost')
    fr=await pg.evaluate("new Promise(r=>{let n=0;const s=__OPS;const f=()=>{n++;if(n<20)requestAnimationFrame(f);else r((__OPS-s)/20)};requestAnimationFrame(f)})")
    chk(fr<260,f'{name} ops/frame {fr}')
    await pg.evaluate("__TD.G.dp=__TD.HC[__TD.alNext().id].cost*.55");await pg.wait_for_timeout(300)
    await pg.screenshot(path=f'{SHOT}/al_{name}_ring.png')
    await pg.evaluate("c=>{__TD.G.dp=c+0.3;__TD.update(0.01)}",c0)
    r=await pg.evaluate("p=>({u:__TD.G.units.map(u=>[u.id,u.c,u.r]),dp:__TD.G.dp})",order[0])
    chk(len(r['u'])==1 and r['u'][0]==[order[0]['id'],order[0]['c'],order[0]['r']],f'{name} first auto deploy {r}')
    chk(0.2<=r['dp']<=1.5,f'{name} dp after deploy {r["dp"]}')
    t=await toast(pg);chk('自动布阵' in t,f'{name} one-time tip "{t}"')
    chk(await pg.evaluate("__TD.SV.alTip===1"),f'{name} tip not saved')
    # does not skip a pricier earlier hero: give just enough for a cheaper later one
    costs=await pg.evaluate("ids=>ids.map(i=>__TD.HC[i].cost)",want)
    if costs[1]>min(costs[2:]):
        await pg.evaluate("c=>{__TD.G.dp=c;__TD.update(0.01)}",min(costs[2:])+0.1)
        chk(await pg.evaluate("__TD.G.units.length===1"),f'{name} skipped ahead {costs}')
    # drag / pick / paused block it
    for k,js in [('pick',"__TD.G.pick={id:__TD.SV.squad.find(i=>!__TD.G.units.some(u=>u.id===i))}"),('drag',"__TD.G.drag={id:__TD.SV.squad[7],x:0,y:0}"),('paused',"__TD.G.paused=true")]:
        n=await pg.evaluate("js=>{eval(js);__TD.G.dp=99;__TD.update(0.01);__TD.alStep();const n=__TD.G.units.length;__TD.G.pick=null;__TD.G.drag=null;__TD.G.paused=false;__TD.G.dp=0;return n}",js)
        chk(n==1,f'{name} deployed while {k}: {n}')
    # the rest in order, one per frame
    for i in range(6): await pg.evaluate("__TD.G.dp=99;__TD.update(0.01)")
    ids=await pg.evaluate("__TD.G.units.map(u=>u.id)")
    chk(ids==want,f'{name} order {ids} want {want}')
    pos=await pg.evaluate("__TD.G.units.map(u=>[u.id,u.c,u.r])")
    chk(all([p['id'],p['c'],p['r']] in pos for p in plan),f'{name} tiles {pos}')
    # undo -> not auto-redeployed this battle
    ud=await pg.evaluate("id=>{const u=__TD.G.units.find(u=>u.id===id);u.uw=3;u.eng=0;const ok=__TD.canUndo(u);__TD.undoU(u);return ok}",want[3])
    for i in range(5): await pg.evaluate("__TD.G.dp=99;__TD.update(0.01)")
    n=await pg.evaluate("id=>__TD.G.units.some(u=>u.id===id)",want[3])
    chk(ud and not n,f'{name} undone hero auto-redeployed (undo ok {ud})')
    chk(await pg.evaluate("__TD.alNext()===null&&__TD.ghostsVis().length===1"),f'{name} undone ghost state')
    # 3) live resume keeps going in order
    await pg.evaluate("__TD.G.units.slice(2).forEach(u=>{u.uw=3;u.eng=0;__TD.undoU(u)});__TD.G.ghost.forEach(g=>delete g.na);__TD.G.t=8;__TD.G.dp=0;__TD.saveLive()")
    await pg.reload();await pg.wait_for_timeout(1300)
    if await tapEl('#rsGo'):
        await pg.wait_for_timeout(200)
        nx=await pg.evaluate("(()=>{const g=__TD.alNext();return g&&g.id})()")
        nu=await pg.evaluate("__TD.G.units.map(u=>u.id)");chk(nx==want[2] and sorted(nu)==sorted(want[:2]),f'{name} resume next {nx} want {want[2]} units {nu}')
        await tapEl('#pmGo')
        for i in range(4): await pg.evaluate("__TD.G.dp=99;__TD.update(0.01)")
        ids=await pg.evaluate("__TD.G.units.map(u=>u.id)")
        chk(sorted(ids)==sorted(want) and len(ids)==4,f'{name} resume ids {ids}')
    else: chk(False,f'{name} no resume card')
    # 4) pause-menu row
    await tapEl('#bPause');await pg.wait_for_timeout(200)
    pb=await pg.evaluate(RECT,'#pm .btn')
    alb=[x for x in pb if x['t'] in ('开','关') and x['y']>=0]
    rows=await pg.evaluate("[...document.querySelectorAll('#pmAL [data-a]')].map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,t:e.textContent,ow:e.offsetWidth,oh:e.offsetHeight,on:!e.classList.contains('g')}})")
    chk(len(rows)==2,f'{name} pause row {rows}')
    for a in rows:
        chk(min(a['ow'],a['oh'])>=44,f'{name} pause btn <44 {a}')
        chk(a['x']>=0 and a['y']>=0 and a['x']+a['w']<=w+0.5 and a['y']+a['h']<=h+0.5,f'{name} pause btn off screen {a}')
    for i,a in enumerate(pb):
        for o in pb[i+1:]: chk(not ov(a,o),f'{name} pause overlap {a["t"]} / {o["t"]}')
    lab=await pg.evaluate("(()=>{const e=document.querySelector('#pmAL span');const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}})()")
    for o in pb: chk(not ov(lab,o),f'{name} label overlaps {o["t"]}')
    chk(any(x['on'] and x['t']=='开' for x in rows),f'{name} pause row state {rows}')
    await pg.screenshot(path=f'{SHOT}/al_{name}_pause.png')
    off=await pg.evaluate("(()=>{const e=document.querySelector('#pmAL [data-a=\"0\"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    await pg.touchscreen.tap(off[0],off[1]);await pg.wait_for_timeout(250)
    t=await toast(pg)
    chk(await pg.evaluate("__TD.SV.autoLay===0") and '关' in t,f'{name} pause off "{t}"')
    await pg.reload();await pg.wait_for_timeout(1300)
    chk(await pg.evaluate("JSON.parse(localStorage.getItem('fltd_save')).autoLay===0"),f'{name} off not saved')
    await pg.evaluate("document.getElementById('rsm')&&document.getElementById('rsm').classList.add('hide');__TD.startStage(1)")
    for i in range(4): await pg.evaluate("__TD.G.dp=99;__TD.update(0.01)")
    chk(await pg.evaluate("__TD.G.units.length===0&&__TD.alNext()===null"),f'{name} deployed while off')
    # 5) tutorial never auto deploys
    r=await pg.evaluate("(()=>{__TD.SV.autoLay=1;const G=__TD.G;G.tut={s:9};const n=__TD.alNext();G.dp=99;__TD.alStep&&0;G.tut=null;__TD.SV.autoLay=0;return n})()")
    chk(r is None,f'{name} tutorial alNext {r}')
    chk(not errs,f'{name} pageerror {errs[:3]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
