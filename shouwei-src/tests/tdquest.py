# 每日任务：主页顶栏新增「任务」页签（≥40px、在屏内、不压其它页签/音效/星砂），可领取时带红点。
# 任务页：每天 3 项（第 1 项必为通关，另 2 项按日期固定挑选；未通关 1-6 不出"击败首领"），每项有进度条、奖励和
# 领取/前往/已领取按钮（≥44px、不重叠、标题不截断），加全部领取后的额外奖励；3 种手机尺寸 + 平板免滚动全部可见。
# 一局打完时计入击败/技能/召唤/首领/通关/零漏怪，新手引导不计；祈愿、升级计入；真实触摸领取星砂精确增加、只能领一次、
# 额外奖励需 3 项都领取；前往跳到对应页签；回主页时提示一次完成数；刷新后保留；次日刷新任务清空进度；战斗续玩保留本局计数。
# RESULT 行必须为 0 failures。
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
R="(e)=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}}"
TOP=f"""(()=>{{const r={R};const t=[...document.querySelectorAll('#home .top [data-t]')];const q=document.querySelector('#home [data-t="quest"]');
 return {{tabs:t.map(r),q:q?r(q):null,dot:!!(q&&q.querySelector('.dot')),snd:r(document.getElementById('hSnd')),cur:r(document.querySelector('#home .top .cur')),h1:r(document.querySelector('#home .top h1')),iw:innerWidth,ih:innerHeight}}}})()"""
PAGE=f"""(()=>{{const r={R};const H=document.getElementById('home');const rows=[...H.querySelectorAll('.dqr')];
 return {{st:H.scrollTop,sh:H.scrollHeight,ch:H.clientHeight,iw:innerWidth,ih:innerHeight,rows:rows.map(e=>({{r:r(e),k:e.dataset.k||'bonus',cls:e.className,b:r(e.querySelector('.btn')),bt:e.querySelector('.btn').textContent,
  clip:[...e.querySelectorAll('b,small,em')].some(x=>x.scrollWidth>x.clientWidth+1&&getComputedStyle(x).display!=='inline'),t:e.querySelector('.dt b').textContent}})),
  head:H.querySelector('.dqh')?r(H.querySelector('.dqh')):null,sand:__TD.SV.sand,toast:document.getElementById('toast').classList.contains('on')?document.getElementById('toast').textContent:''}}}})()"""
def inside(b,iw,ih): return b['x']>=-.5 and b['y']>=-.5 and b['x']+b['w']<=iw+.5 and b['y']+b['h']<=ih+.5
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
    async def tapr(r): await tap(r['x']+r['w']/2,r['y']+r['h']/2)
    async def top(): return await pg.evaluate(TOP)
    async def page(): return await pg.evaluate(PAGE)
    async def toQuest():
        await pg.evaluate("document.getElementById('home').scrollTop=0");await pg.wait_for_timeout(50)
        t=await top();await tapr(t['q']);await pg.wait_for_timeout(200)
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    # --- top bar
    t=await top()
    chk(t['q'] is not None,f'{name} no 任务 tab')
    if not t['q']: await ctx.close();return
    Q=t['q'];chk(Q['h']>=40 and Q['w']>=40,f'{name} 任务 tab too small {Q}')
    for o in t['tabs']+[t['snd'],t['cur'],t['h1']]:
        chk(inside(o,t['iw'],t['ih']),f'{name} top bar item off screen {o}')
    items=t['tabs']+[t['snd'],t['cur'],t['h1']]
    for i in range(len(items)):
        for j in range(i+1,len(items)): chk(not ov(items[i],items[j]),f'{name} top bar overlap {items[i]} {items[j]}')
    chk(not t['dot'],f'{name} red dot on a fresh save')
    # --- picks
    D=await pg.evaluate("__TD.dqSync()")
    chk(len(D['ks'])==3 and D['ks'][0]=='win' and len(set(D['ks']))==3,f'{name} bad mission set {D["ks"]}')
    chk('boss' not in D['ks'],f'{name} boss mission before clearing 1-6')
    sets=await pg.evaluate("(()=>{const o=[];for(let i=0;i<20;i++)o.push(__TD.dqPick('2027-1-'+(i+1)).join());return o})()")
    chk(len(set(sets))>=4,f'{name} mission sets do not vary by day {set(sets)}')
    same=await pg.evaluate("__TD.dqPick('2027-1-5').join()===__TD.dqPick('2027-1-5').join()");chk(same,f'{name} pick not deterministic')
    noboss=await pg.evaluate("(()=>{for(let i=0;i<40;i++)if(__TD.dqPick('2027-2-'+i).includes('boss'))return false;return true})()");chk(noboss,f'{name} boss offered without 1-6 cleared')
    await pg.evaluate("__TD.SV.stars[5]=1")
    anyb=await pg.evaluate("(()=>{for(let i=0;i<40;i++)if(__TD.dqPick('2027-2-'+i).includes('boss'))return true;return false})()");chk(anyb,f'{name} boss never offered after 1-6')
    # --- page layout, fixed set that covers battle missions
    await pg.evaluate("()=>{const S=__TD.SV;S.sand=5000;S.tut=1;for(let i=0;i<6;i++)S.stars[i]=S.stars[i]||1;S.dq={d:__TD.dqDay(),ks:['win','kill','perfect'],p:{},g:{},b:0,nw:0};__TD.home()}")
    await toQuest();p=await page()
    chk(len(p['rows'])==4,f'{name} expected 4 rows, got {len(p["rows"])}')
    chk(p['st']==0,f'{name} quest page scrolled')
    for rw in p['rows']:
        chk(inside(rw['r'],p['iw'],p['ih']),f'{name} row off screen {rw["k"]} {rw["r"]}')
        chk(min(rw['b']['w'],rw['b']['h'])>=44,f'{name} button < 44px {rw["k"]} {rw["b"]}')
        chk(not rw['clip'],f'{name} text clipped in {rw["k"]} {rw["t"]}')
        chk(rw['bt'] in ('前往','未达成'),f'{name} {rw["k"]} button {rw["bt"]!r} before progress')
    for i in range(len(p['rows'])):
        for j in range(i+1,len(p['rows'])): chk(not ov(p['rows'][i]['r'],p['rows'][j]['r']),f'{name} rows overlap')
    await pg.screenshot(path=f'/tmp/tdquest_{name}_0.png')
    # 前往 jumps to the stage tab
    await tapr(p['rows'][0]['b']);tb=await pg.evaluate("document.querySelector('#home [data-t=stage]').classList.contains('g')")
    chk(not tb,f'{name} 前往 did not open the stage tab')
    # --- a tutorial battle counts nothing
    await pg.evaluate("()=>{__TD.startStage(0);const G=__TD.G;G.tut={s:9};G.qs.kill=50;G.leak=0;__TD.end(true)}")
    D=await pg.evaluate("__TD.dqSync()");chk(not D['p'],f'{name} tutorial battle counted {D["p"]}')
    await pg.evaluate("document.getElementById('res').classList.add('hide')")
    # --- battle: kills counted at end, win/perfect count
    await pg.evaluate("()=>{__TD.startStage(1);const G=__TD.G;G.qs.kill=60;G.qs.cast=4;G.leak=0;__TD.end(true)}")
    D=await pg.evaluate("__TD.dqSync()")
    chk(D['p'].get('win')==1 and D['p'].get('kill')==60 and D['p'].get('perfect')==1,f'{name} battle tally wrong {D["p"]}')
    chk('cast' not in D['p'],f'{name} counted a mission not in today\'s set')
    # live resume keeps this battle's tally
    await pg.evaluate("document.getElementById('res').classList.add('hide')")
    await pg.evaluate("()=>{__TD.startStage(1);const G=__TD.G;G.t=5;G.qs.kill=25;__TD.saveLive()}")
    await pg.evaluate("()=>{const s=__TD.readLive();__TD.restoreLive(s)}")
    k=await pg.evaluate("__TD.qs.kill");chk(k==25,f'{name} resumed battle lost tally ({k})')
    await pg.evaluate("()=>{const G=__TD.G;G.leak=3;__TD.end(false)}")
    D=await pg.evaluate("__TD.dqSync()");chk(D['p'].get('kill')==85 and D['p'].get('win')==1,f'{name} loss tally wrong {D["p"]}')
    await pg.evaluate("()=>{__TD.startStage(2);const G=__TD.G;G.qs.kill=40;G.leak=1;__TD.end(true)}")
    D=await pg.evaluate("__TD.dqSync()");chk(D['p'].get('kill')==100 and D['p'].get('win')==2 and D['p'].get('perfect')==1,f'{name} capped tally wrong {D["p"]}')
    # back home: one toast + red dot
    await pg.evaluate("document.getElementById('res').classList.add('hide');document.getElementById('toast').classList.remove('on');__TD.home()")
    await pg.wait_for_timeout(100);p=await page()
    chk('每日任务完成 3 项' in p['toast'],f'{name} no completion toast ({p["toast"]!r})')
    t=await top();chk(t['dot'],f'{name} no red dot with claimable missions')
    await pg.evaluate("document.getElementById('toast').classList.remove('on');__TD.home()");p=await page()
    chk('每日任务' not in p['toast'],f'{name} completion toast repeated')
    await pg.screenshot(path=f'/tmp/tdquest_{name}_1.png')
    # --- claim by touch
    await toQuest();p=await page()
    for rw in p['rows'][:3]: chk(rw['bt']=='领取',f'{name} {rw["k"]} not claimable ({rw["bt"]})')
    bn=p['rows'][3];await pg.evaluate("document.getElementById('toast').classList.remove('on')");s0=p['sand'];await tapr(bn['b']);p=await page()
    chk(p['sand']==s0,f'{name} bonus paid before claiming all');chk('先领取' in p['toast'],f'{name} no hint on locked bonus ({p["toast"]!r})')
    await pg.screenshot(path=f'/tmp/tdquest_{name}_2.png')
    rew={q['k']:q['r'] for q in await pg.evaluate("__TD.DQP")}
    for i in range(3):
        p=await page();rw=p['rows'][i];s0=p['sand'];await tapr(rw['b']);p2=await page()
        chk(p2['sand']==s0+rew[rw['k']],f'{name} claim {rw["k"]} sand {s0}->{p2["sand"]} expected +{rew[rw["k"]]}')
        chk(p2['rows'][i]['bt']=='已领取',f'{name} {rw["k"]} not marked claimed')
        chk('星砂 +' in p2['toast'],f'{name} no claim toast')
        await tapr(p2['rows'][i]['b']);p3=await page();chk(p3['sand']==p2['sand'],f'{name} claimed twice')
    p=await page();bn=p['rows'][3];chk(bn['bt']=='领取',f'{name} bonus not claimable after all claimed ({bn["bt"]})')
    s0=p['sand'];await tapr(bn['b']);p=await page();chk(p['sand']==s0+160,f'{name} bonus {s0}->{p["sand"]}')
    await tapr(p['rows'][3]['b']);p2=await page();chk(p2['sand']==p['sand'],f'{name} bonus twice')
    t=await top();chk(not t['dot'],f'{name} red dot after everything claimed')
    await pg.screenshot(path=f'/tmp/tdquest_{name}_3.png')
    # --- reload keeps state
    await pg.reload();await pg.wait_for_timeout(1200)
    D=await pg.evaluate("__TD.dqSync()");chk(D['b']==1 and all(D['g'].get(k) for k in D['ks']),f'{name} claims lost on reload {D}')
    # --- pull + level-up missions through the real buttons
    await pg.evaluate("()=>{const S=__TD.SV;S.sand=20000;S.dq={d:__TD.dqDay(),ks:['win','pull','lvup'],p:{},g:{},b:0,nw:0};__TD.home()}")
    await pg.evaluate("__TD.doPull(1)");await pg.wait_for_timeout(300);await pg.evaluate("document.getElementById('pOk')&&document.getElementById('pOk').click()")
    D=await pg.evaluate("__TD.dqSync()");chk(D['p'].get('pull')==1,f'{name} pull not counted {D["p"]}')
    await pg.evaluate("document.getElementById('home').scrollTop=0");t=await top();rt=[x for x in await pg.evaluate("[...document.querySelectorAll('#home .top [data-t]')].map(e=>e.dataset.t)")]
    await tapr(t['tabs'][rt.index('roster')]);await pg.wait_for_timeout(200)
    hc=await pg.evaluate(f"(()=>{{const e=document.querySelector('#home .hc:not(.lock)');return ({R})(e)}})()");await tapr(hc);await pg.wait_for_timeout(300)
    lv=await pg.evaluate(f"(()=>{{const e=document.getElementById('lvUp');return e?({R})(e):null}})()")
    chk(lv is not None,f'{name} no level-up button')
    if lv:
        await tapr(lv);D=await pg.evaluate("__TD.dqSync()");chk(D['p'].get('lvup')==1,f'{name} level-up not counted {D["p"]}')
        mx=await pg.evaluate(f"(()=>{{const e=document.getElementById('lvMax');return e?({R})(e):null}})()")
        if mx:
            await tapr(mx);D=await pg.evaluate("__TD.dqSync()");chk(D['p'].get('lvup')==3,f'{name} multi level-up not counted {D["p"]}')
    await pg.evaluate("document.getElementById('hs')&&document.getElementById('hsX')&&document.getElementById('hsX').click()")
    # 前往 for pull goes to wish
    await pg.evaluate("()=>{__TD.SV.dq.p={};__TD.SV.dq.g={};__TD.home()}");await toQuest();p=await page()
    i=[r['k'] for r in p['rows']].index('pull');await tapr(p['rows'][i]['b'])
    wt=await pg.evaluate("!document.querySelector('#home [data-t=wish]').classList.contains('g')");chk(wt,f'{name} 前往 pull did not open wish')
    # --- next day resets
    await pg.evaluate("()=>{__TD.SV.dq.p={win:2};__TD.dqOff=864e5;__TD.home()}")
    D=await pg.evaluate("__TD.dqSync()");day=await pg.evaluate("__TD.dqDay()")
    chk(D['d']==day and not D['p'] and not D['g'] and D['b']==0,f'{name} no reset next day {D}')
    await pg.evaluate("__TD.dqOff=0")
    chk(not errs,f'{name} pageerror {errs[:3]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
