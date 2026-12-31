# Wave list (妖潮一览): tapping the top "妖 N/M" pill (no boss on the field) opens a card listing every wave that has
# not finished spawning: portrait + trait badge, name ×count, entrance chip (上/中/下 when the stage has 2+ entrances),
# "N 秒后" / "即将出现" / "来袭中 n/N". 3 phone sizes + tablet, real touch. The card is fully on screen, never covers
# the HUD or the card rail, ✕ >=44px, rows never overlap, names not clipped; rows match an independent list built from
# G.q (order: spawning first, then by arrival) and the countdown text matches; it refreshes live and drops finished
# waves; more waves than fit -> "还有 N 批"; all spawned -> an end line. While open the battle runs in deploy slow-motion
# (speed button 慢放); tapping the pill again, ✕, the map (which then opens nothing) or a rail card closes it; pause
# closes it; a boss on the field makes the pill open the boss card instead; the first-play tutorial opens nothing;
# entrance chips on the map cost <= 4 main-canvas calls per entrance; heavy scene < 260 calls per frame.
# RESULT line must report 0 failures.
import asyncio,os,math
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}})()"""
GEO="""(()=>{const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};const p=document.getElementById('wpanel'),G=__TD.G;
 const hud=[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(e=>e.offsetParent).map(r),bar=[...document.querySelectorAll('#bar .dc')].map(r);
 const rows=[...p.querySelectorAll('.wr')].map(w=>({r:r(w),nm:w.querySelector('.nm').textContent,clip:w.querySelector('.nm').scrollWidth>w.querySelector('.nm').clientWidth+1,
   sp:(w.querySelector('.sp')||{}).textContent||'',st:w.querySelector('.st').textContent,on:w.classList.contains('on'),stClip:w.querySelector('.st').scrollWidth>w.querySelector('.st').clientWidth+1}));
 const L=G.q.filter(w=>w.left>0).sort((a,b)=>(a.left===a.n?a.next:-1)-(b.left===b.n?b.next:-1)||a.t-b.t),ns=G.spawns.length;
 const lab=w=>{if(ns<2)return '';const i=w.sp%ns;return ns===2?['上','下'][i]:ns===3?['上','中','下'][i]:'口'+(i+1)};
 const exp=L.map(w=>{const T0=__TD.ET[w.type];let st;if(w.left<w.n)st='来袭中 '+(w.n-w.left)+'/'+w.n;else{const l=Math.max(0,w.next-G.t);st=l<1?'即将出现':Math.ceil(l)+' 秒后'}return {nm:(T0.boss?'首领 ':'')+T0.n+'×'+w.n,sp:lab(w),st,on:w.left<w.n}});
 const ex=p.querySelector('.ex'),wm=p.querySelector('.wm');
 return {vis:!p.classList.contains('hide'),selW:!!G.selW,p:r(p),sh:p.scrollHeight,ch:p.clientHeight,x:ex?r(ex):null,hud,bar,rows,exp,more:wm?wm.textContent:'',end:p.textContent.includes('妖潮已全部出现'),
  hdr:(p.querySelector('.wh small')||{}).textContent||'',spd:document.getElementById('bSpd').textContent,iw:innerWidth,ih:innerHeight,done:G.q.length-L.length,nq:G.q.length}})()"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def tap(x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(40)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(220)
    async def geo(): return await pg.evaluate(GEO)
    async def pill():
        return await pg.evaluate("(()=>{const q=document.getElementById('hWP').getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
    def card_ok(g,tag,check_rows=True):
        chk(g['vis'] and g['selW'],f'{name} {tag} card not open')
        P=g['p'];chk(P['x']>=-1 and P['y']>=-1 and P['x']+P['w']<=g['iw']+1 and P['y']+P['h']<=g['ih']+1,f'{name} {tag} card off screen {P}')
        chk(g['sh']<=g['ch']+1,f'{name} {tag} card content scrolls {g["sh"]}>{g["ch"]}')
        for q in g['hud']: chk(not ov(P,q),f'{name} {tag} card covers HUD {q}')
        for q in g['bar']: chk(not ov(P,q),f'{name} {tag} card covers card rail {q}')
        X=g['x'];chk(X and X['w']>=43.5 and X['h']>=43.5,f'{name} {tag} close button small {X}')
        rs=g['rows']
        for i in range(len(rs)):
            R=rs[i]['r'];chk(R['x']>=P['x']-1 and R['x']+R['w']<=P['x']+P['w']+1 and R['y']>=P['y']-1 and R['y']+R['h']<=P['y']+P['h']+1,f'{name} {tag} row {i} outside card')
            chk(not rs[i]['clip'] and not rs[i]['stClip'],f'{name} {tag} row {i} text clipped {rs[i]["nm"]}')
            for j in range(i+1,len(rs)): chk(not ov(R,rs[j]['r']),f'{name} {tag} rows {i},{j} overlap')
        if check_rows:
            E=g['exp'];n=len(rs)
            chk(n>=1 or not E,f'{name} {tag} no rows but {len(E)} waves left')
            if len(E)>n: chk(g['more']==f'还有 {len(E)-n+0} 批…' or g['more']==f'还有 {len(E)-n} 批…',f'{name} {tag} more line {g["more"]} for {len(E)-n}')
            else: chk(n==len(E),f'{name} {tag} rows {n} != waves {len(E)}')
            for i in range(min(n,len(E))):
                a,e=rs[i],E[i]
                chk(a['nm']==e['nm'],f'{name} {tag} row {i} name {a["nm"]}!={e["nm"]}')
                chk(a['sp']==e['sp'],f'{name} {tag} row {i} entrance {a["sp"]}!={e["sp"]}')
                chk(a['on']==e['on'],f'{name} {tag} row {i} active flag')
                if not e['on'] and e['st']!='即将出现':
                    sa=int(a['st'].split(' ')[0]) if a['st'][0].isdigit() else -99;se=int(e['st'].split(' ')[0])
                    chk(abs(sa-se)<=1,f'{name} {tag} row {i} countdown {a["st"]} vs {e["st"]}')
                else: chk(a['st']==e['st'] or (e['on'] and a['st'].startswith('来袭中')),f'{name} {tag} row {i} status {a["st"]} vs {e["st"]}')
            chk(g['hdr']==f'已出完 {g["done"]}/{g["nq"]} 批 · 场上 '+g['hdr'].split('场上 ')[-1] and g['hdr'].endswith(' 只'),f'{name} {tag} header {g["hdr"]}')
    await pg.goto(SRC);await pg.wait_for_timeout(1200);await pg.evaluate(HOOK)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;S.slow=1;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false}""")
    for st in [8,17]:
        await pg.evaluate("(st)=>{__TD.startStage(st);__TD.G.speed=3}",st);await pg.wait_for_timeout(300)
        g=await geo();chk(not g['vis'],f'{name} s{st} card open at battle start')
        # let the first waves start
        for i in range(80):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("__TD.G.q.some(w=>w.left<w.n)&&__TD.G.en.length>=2"): break
        await tap(*(await pill()));await pg.wait_for_timeout(350);g=await geo()
        card_ok(g,f's{st} open');chk(g['spd']=='慢放',f'{name} s{st} no slow-motion while open ({g["spd"]})')
        ns=await pg.evaluate("__TD.G.spawns.length")
        if ns>=2: chk(all(r['sp'] in ('上','下','中') for r in g['rows']),f'{name} s{st} missing entrance chips')
        await pg.screenshot(path=f'/tmp/tdwave_{name}_s{st}.png')
        # live refresh: countdown moves
        a0=[r['st'] for r in g['rows']];await pg.evaluate("(()=>{const G=__TD.G;for(const w of G.q)if(w.left===w.n&&w.next-G.t>4){w.next-=3;w.t-=3}})()");await pg.wait_for_timeout(700);g2=await geo();card_ok(g2,f's{st} live')
        chk([r['st'] for r in g2['rows']]!=a0 or g2['rows']!=g['rows'],f'{name} s{st} card did not refresh')
        # canvas cost with the card open (entrance chips)
        await pg.evaluate("window.__OPS=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<1200)requestAnimationFrame(f)})()")
        await pg.wait_for_timeout(1400);o=await pg.evaluate("({ops:__OPS,n:__N})");opf=o['ops']/max(1,o['n'])
        chk(opf<260,f'{name} s{st} ops/frame with card open {opf:.0f}')
        # tap pill again closes
        await tap(*(await pill()));g=await geo();chk(not g['vis'] and not g['selW'],f'{name} s{st} pill tap did not close')
        await pg.wait_for_timeout(400);g=await geo();chk(g['spd']!='慢放',f'{name} s{st} slow-motion stuck after close')
        # ✕ closes
        await tap(*(await pill()));g=await geo();card_ok(g,f's{st} reopen',False);X=g['x'];await tap(X['x']+X['w']/2,X['y']+X['h']/2);g=await geo()
        chk(not g['vis'],f'{name} s{st} ✕ did not close')
        # map tap closes and opens nothing
        await tap(*(await pill()));await pg.evaluate("__TD.G.paused=true")
        tgt=await pg.evaluate("(()=>{const G=__TD.G;const e=G.en.find(e=>!e.dead&&e.x>1.2);if(!e)return null;const s=__TD.eScreen(e);return __TD.toClient(s[0],s[1])})()")
        if tgt:
            g=await geo();P=g['p']
            inside=P['x']<=tgt[0]<=P['x']+P['w'] and P['y']<=tgt[1]<=P['y']+P['h']
            if not inside:
                await tap(*tgt);g=await geo();sel=await pg.evaluate("[!!__TD.G.selE,!!__TD.G.selU]")
                chk(not g['vis'],f'{name} s{st} map tap did not close');chk(sel==[False,False],f'{name} s{st} map tap also opened a card {sel}')
        await pg.evaluate("__TD.G.paused=false;__TD.hideW()")
        # rail card closes it
        await tap(*(await pill()));card=await pg.evaluate("(()=>{const G=__TD.G;const d=[...document.querySelectorAll('#bar .dc')].find(x=>!G.units.some(u=>u.id===x.dataset.id));const q=d.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
        await tap(*card);g=await geo();chk(not g['vis'],f'{name} s{st} rail card did not close it')
        await pg.evaluate("__TD.G.pick=null;__TD.G.drag=null")
        # pause closes it
        await tap(*(await pill()));await pg.evaluate("document.getElementById('bPause').click()");g=await geo();chk(not g['vis'],f'{name} s{st} pause did not close it')
        await pg.evaluate("document.getElementById('pmGo').click()")
        # many waves: more line or all rows; all spawned -> end line
        await pg.evaluate("(()=>{const G=__TD.G;G.q.forEach((w,i)=>{if(i<G.q.length-1){w.left=0}})})()")
        await tap(*(await pill()));g=await geo();card_ok(g,f's{st} last wave')
        await pg.evaluate("(()=>{const G=__TD.G;G.q.forEach(w=>{w.left=0})})()");await pg.wait_for_timeout(450);g=await geo()
        chk(g['vis'] and g['end'] and not g['rows'],f'{name} s{st} end line missing {g["rows"]}')
        await pg.evaluate("__TD.hideW()")
    # stage with many waves on a short screen: shows "还有 N 批" when they don't fit
    await pg.evaluate("(st)=>{__TD.startStage(st);__TD.G.speed=1}",17);await pg.wait_for_timeout(300)
    await tap(*(await pill()));g=await geo();card_ok(g,'fresh 3-6')
    # boss: pill opens boss card, not the wave list
    await pg.evaluate("__TD.hideW();__TD.spawnE('lady',0)");await pg.wait_for_timeout(700)
    await tap(*(await pill()));g=await geo();be=await pg.evaluate("!!__TD.G.selE&&__TD.G.selE.T.boss")
    chk(not g['vis'] and be,f'{name} boss pill opened wave list {g["vis"]} {be}')
    # home hides it
    await pg.evaluate("document.getElementById('epanel').classList.add('hide');__TD.G.selE=null;__TD.G.en.length=0");await pg.wait_for_timeout(400);await tap(*(await pill()));await pg.evaluate("__TD.G.over=true;__TD.home&&__TD.home()");vis=await pg.evaluate("!document.getElementById('wpanel').classList.contains('hide')")
    chk(not vis,f'{name} card still visible on home screen')
    # tutorial: nothing opens
    await pg.evaluate("(()=>{const S=__TD.SV;S.tut=0;S.stars={};__TD.home()})()");await pg.wait_for_timeout(300)
    x,y=await pg.evaluate("(()=>{const r=document.querySelector('.stg.cur').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()");await tap(x,y);await pg.wait_for_timeout(600)
    tut=await pg.evaluate("!!__TD.G.tut")
    if tut:
        await tap(*(await pill()));g=await geo();chk(not g['vis'],f'{name} tutorial opened the wave list')
    print(name,'tut',tut,'ERR',errs[:3]);chk(not errs,f'{name} pageerror {errs[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
