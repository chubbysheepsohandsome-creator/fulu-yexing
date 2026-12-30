# Battery-saver frame cap (省电画面): pause menu row "画面 流畅/省电" (>=44px, on screen, never overlapping the other
# pause buttons, labels not clipped) on 3 phone sizes + tablet. Real taps switch it with a toast and it is saved across
# reload. 流畅 draws every frame; 省电 draws about every other frame (30 fps) during a running battle while the
# simulation still advances every frame at exactly the same speed (1x and 3x), cutting main-canvas 2D calls per second
# to <= 62% of 流畅; skipped frames keep the last picture (canvas not blank). Dragging a card, a picked card, a finger
# held down (and 0.4 s after), the finale and the tutorial draw every frame. No pageerror.
# Screenshots /tmp/tdfps_<size>_pause.png, /tmp/tdfps_<size>_eco.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}})()"""
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
R="e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height,clip:e.scrollWidth>e.clientWidth+1}}"
MEAS="""(ms)=>new Promise(res=>{const t0=performance.now(),g0=__TD.G.t,o0=__OPS;let last=__OPS,fr=0,drawn=0;
 (function f(){const n=performance.now();if(fr>0){if(__OPS>last)drawn++}last=__OPS;fr++;if(n-t0<ms)requestAnimationFrame(f);else{const s=(n-t0)/1000;res({fr:fr-1,drawn,ratio:drawn/Math.max(1,fr-1),rate:(__TD.G.t-g0)/s,ops:(__OPS-o0)/s})}})()})"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK);pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def press(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(30)
    async def move(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(30)
    async def release(): await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(120)
    async def tap(x,y): await press(x,y);await release()
    async def tapel(sel):
        q=await pg.evaluate(f"(()=>{{const r={R};return r(document.querySelector('{sel}'))}})()");await tap(q['x']+q['w']/2,q['y']+q['h']/2)
    meas=lambda ms=1500: pg.evaluate(MEAS,ms)
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    chk(await pg.evaluate("!__TD.SV.fps"),f'{name} default is not 流畅')
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;S.slow=1;S.auto=true;for(const h of __TD.HEROES)S.owned[h.id]=S.owned[h.id]||{lv:10,pot:0};
     S.squad=['shuo','shan','yan','xuan','qing','shuang','houtu','ziwei'];__TD.startStage(1);const G=__TD.G;G.life=999;G.speed=1;
     for(const id of S.squad.slice(0,5)){let done=false;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(id,c,r)&&G.dist[r][c]>2){G.dp=99;__TD.deploy(id,c,r);done=true}}
     G.dp=99;for(let i=0;i<8;i++)__TD.spawnE(['imp','imp','imp'][i%3],0)}""")
    await pg.wait_for_timeout(800)
    m0=await meas();chk(m0['ratio']>=.9,f'{name} 流畅 draws every frame {m0}');chk(.85<m0['rate']<1.15,f'{name} 流畅 1x rate {m0}')
    # pause menu row
    await tapel('#bPause')
    g=await pg.evaluate(f"(()=>{{const r={R};const row=[...document.querySelectorAll('#pmFps .btn')].map(r);const oth=[...document.querySelectorAll('#pm .btn')].filter(e=>!e.closest('#pmFps')).map(r);return {{row,oth,txt:document.getElementById('pmFps').textContent,lab:[...document.querySelectorAll('#pmFps .btn')].map(e=>e.textContent),sel:[...document.querySelectorAll('#pmFps .btn')].map(e=>!e.classList.contains('g')),iw:innerWidth,ih:innerHeight,paused:__TD.G.paused}}}})()")
    chk(g['paused'],f'{name} pause did not pause')
    chk('画面' in g['txt'] and g['lab']==['流畅','省电'] and g['sel']==[True,False],f'{name} pause fps row {g["txt"]} {g["lab"]} {g["sel"]}')
    for q in g['row']:
        chk(q['h']>=44 and q['w']>=44,f'{name} fps button small {q}')
        chk(not q['clip'],f'{name} fps label clipped {q}')
        chk(q['x']>=0 and q['y']>=0 and q['x']+q['w']<=g['iw'] and q['y']+q['h']<=g['ih'],f'{name} fps button off screen {q}')
        for o in g['oth']: chk(not ov(q,o),f'{name} fps button overlaps pause button {q} {o}')
    for o in g['oth']: chk(o['x']>=0 and o['y']>=0 and o['x']+o['w']<=g['iw'] and o['y']+o['h']<=g['ih'],f'{name} pause button off screen {o}')
    chk(not ov(g['row'][0],g['row'][1]),f'{name} fps buttons overlap')
    e=g['row'][1];await tap(e['x']+e['w']/2,e['y']+e['h']/2);await pg.wait_for_timeout(150)
    t=await pg.evaluate("[__TD.SV.fps,(document.getElementById('toast')||{}).textContent||'',[...document.querySelectorAll('#pmFps .btn')].map(e=>!e.classList.contains('g'))]")
    chk(t[0]==1 and t[2]==[False,True],f'{name} 省电 tap did not switch {t}');chk('省电' in t[1] and '30' in t[1],f'{name} 省电 toast {t[1]}')
    await pg.screenshot(path=f'/tmp/tdfps_{name}_pause.png')
    await tapel('#pmGo');await pg.wait_for_timeout(700)
    chk(not await pg.evaluate("__TD.G.paused"),f'{name} 继续 did not resume')
    m1=await meas()
    chk(.38<=m1['ratio']<=.62,f'{name} 省电 draws about every other frame {m1}')
    chk(.85<m1['rate']<1.15 and abs(m1['rate']-m0['rate'])<.12,f'{name} 省电 1x simulation speed unchanged {m0["rate"]:.3f} {m1["rate"]:.3f}')
    chk(m1['ops']<=m0['ops']*.62,f'{name} 省电 main-canvas calls/s {m1["ops"]:.0f} vs 流畅 {m0["ops"]:.0f}')
    blank=await pg.evaluate("(()=>{const c=document.getElementById('cv'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4*997)if(d[i]+d[i+1]+d[i+2]>30)n++;return n})()")
    chk(blank>50,f'{name} canvas blank in 省电 {blank}')
    await pg.screenshot(path=f'/tmp/tdfps_{name}_eco.png')
    await pg.evaluate("__TD.G.speed=3");await pg.wait_for_timeout(300)
    m3=await meas(1200);chk(2.6<m3['rate']<3.4,f'{name} 省电 3x simulation speed {m3}');chk(m3['ratio']<=.62,f'{name} 省电 3x frame cap {m3}')
    await pg.evaluate("__TD.G.speed=1")
    # drag a card: full rate
    cd=await pg.evaluate("(()=>{for(const e of document.querySelectorAll('.dc:not(.no)')){const R=e.getBoundingClientRect();return [e.dataset.id,R.left+R.width/2,R.top+R.height/2]}return null})()")
    chk(cd is not None,f'{name} no deployable card')
    if cd:
        _,x0,y0=cd;await press(x0,y0);M=await pg.evaluate("__TD.map");mx,my=await pg.evaluate(f"__TD.toClient({M['OX']}+{M['T']}*2,{M['OY']}+{M['T']}*2)")
        for i in range(1,6): await move(x0+(mx-x0)*i/6,y0+(my-y0)*i/6)
        await pg.wait_for_timeout(500)
        md=await meas(800);chk(await pg.evaluate("!!__TD.G.drag"),f'{name} drag not active')
        chk(md['ratio']>=.9,f'{name} dragging draws every frame {md}')
        for i in range(1,6): await move(mx+(x0-mx)*i/5,my+(y0-my)*i/5)
        await release();await pg.evaluate("__TD.G.pick=null;__TD.G.drag=null");await pg.wait_for_timeout(600)
        # picked card
        await pg.evaluate(f"__TD.G.pick={{id:'{cd[0]}'}}");mp=await meas(800);chk(mp['ratio']>=.9,f'{name} picked card draws every frame {mp}')
        await pg.evaluate("__TD.G.pick=null");await pg.wait_for_timeout(600)
    # finger down: full rate for a moment, cap again after
    M=await pg.evaluate("__TD.map");hx,hy=await pg.evaluate(f"__TD.toClient({M['OX']}+3,{M['OY']}+3)")
    await press(hx,hy);c1=await pg.evaluate("__TD.fpsCap(performance.now())");await release()
    chk(not c1,f'{name} finger down still capped')
    await pg.evaluate("__TD.G.selU=null;__TD.G.selE=null;document.getElementById('upanel').classList.add('hide');document.getElementById('epanel').classList.add('hide')")
    await pg.wait_for_timeout(700);c2=await pg.evaluate("__TD.fpsCap(performance.now())");chk(c2,f'{name} cap not back 0.4 s after touch')
    c3=await pg.evaluate("(()=>{const G=__TD.G,n=performance.now();const a=__TD.fpsCap(n);G.tut={s:0,hold:false};const b=__TD.fpsCap(n);G.tut=null;G.fin={win:true,t:0,x:0,y:0,n:3};const c=__TD.fpsCap(n);G.fin=null;G.paused=true;const d=__TD.fpsCap(n);G.paused=false;return [a,b,c,d]})()")
    chk(c3==[True,False,False,False],f'{name} cap off for tutorial/finale/paused {c3}')
    # saved across reload; switch back to 流畅
    await pg.reload();await pg.wait_for_timeout(1200)
    chk(await pg.evaluate("__TD.SV.fps")==1,f'{name} 省电 not saved across reload')
    await pg.evaluate("()=>{const S=__TD.SV;S.tut=1;S.auto=true;__TD.startStage(1);__TD.G.life=999;__TD.G.speed=1}");await pg.wait_for_timeout(500)
    await tapel('#bPause')
    sel=await pg.evaluate("[...document.querySelectorAll('#pmFps .btn')].map(e=>!e.classList.contains('g'))");chk(sel==[False,True],f'{name} 省电 not shown after reload {sel}')
    await tapel('#pmFps .btn[data-f="0"]');chk(await pg.evaluate("__TD.SV.fps")==0,f'{name} 流畅 tap did not switch')
    await tapel('#pmGo');await pg.wait_for_timeout(500)
    m4=await meas(1000);chk(m4['ratio']>=.9,f'{name} back to 流畅 draws every frame {m4}')
    await pg.evaluate("__TD.home()")
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'流畅',round(m0['ratio'],2),round(m0['ops']),'省电',round(m1['ratio'],2),round(m1['ops']),'rate',round(m0['rate'],3),round(m1['rate'],3),'3x',round(m3['rate'],2),flush=True)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
