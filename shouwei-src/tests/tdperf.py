# Battery / smoothness + battlefield sharpness. 3 phone sizes + tablet, mid-battle with 8 units deployed.
# Counts main-canvas 2D calls per frame (static map must come from one cached layer, so few calls),
# no per-frame shadowBlur on the main canvas, the cached map layer is at device-pixel resolution (sharp on
# retina), paused / finished battles and the home screen stop redrawing at 60 fps, CPU-throttled frame
# rate. Prints numbers; with TD_BASE=1 it only reports (for comparing an older build).
# RESULT line must report 0 failures.
import asyncio,os,json
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
BASE=os.environ.get('TD_BASE')=='1'
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if BASE: return
    if not ok: fails.append(msg);print('FAIL',msg)
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__SB=0;window.__FR=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}
 const d=Object.getOwnPropertyDescriptor(P,'shadowBlur');Object.defineProperty(P,'shadowBlur',{get(){return d.get.call(this)},set(v){if(this.canvas.id==='cv'&&v>0)window.__SB++;d.set.call(this,v)}});
 const ra=window.requestAnimationFrame.bind(window);})()"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=3 if name!='pad' else 2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=true;__TD.startStage(6);const G=__TD.G;G.dp=99;
      for(const id of S.squad){let done=false;for(let r=0;r<G.map.length&&!done;r++)for(let c=0;c<G.map[0].length&&!done;c++)if(__TD.canPlace(id,c,r)){G.dp=99;__TD.deploy(id,c,r);done=true}}G.speed=1}""")
    await pg.wait_for_timeout(9000)
    st=await pg.evaluate("({u:__TD.G.units.length,e:__TD.G.en.filter(e=>!e.dead).length})")
    async def sample(ms):
        await pg.evaluate("window.__OPS=0;window.__SB=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<%d)requestAnimationFrame(f)})()"%ms)
        await pg.wait_for_timeout(ms+150)
        return await pg.evaluate("({ops:__OPS,sb:__SB,n:__N})")
    s=await sample(2000);opf=s['ops']/max(1,s['n'])
    lay=await pg.evaluate("(()=>{const L=window.__TD.layer;return L?{w:L.width,h:L.height,cw:document.getElementById('cv').width}:null})()")
    # CPU throttled frame rate
    await cdp.send('Emulation.setCPUThrottlingRate',{'rate':6})
    s2=await sample(3000);fps=s2['n']/3
    await cdp.send('Emulation.setCPUThrottlingRate',{'rate':1})
    await pg.screenshot(path=f'/tmp/perf_{name}_battle.png')
    # paused
    await pg.evaluate("__TD.G.paused=true");await pg.wait_for_timeout(300)
    p=await sample(2000);pops=p['ops']/2
    await pg.evaluate("__TD.G.paused=false");await pg.wait_for_timeout(300)
    s3=await sample(600);resumed=s3['ops']/max(1,s3['n'])
    await pg.evaluate("__TD.home()");await pg.wait_for_timeout(300)
    hm=await sample(2000);hops=hm['ops']/2
    print(f"{name}: units={st['u']} enemies={st['e']} ops/frame={opf:.0f} shadowBlur/s={s['sb']/2:.0f} throttled fps={fps:.1f} paused ops/s={pops:.0f} home ops/s={hops:.0f} layer={lay}")
    chk(st["u"]>=5,f'{name} only {st["u"]} units deployed')
    chk(opf<260,f'{name} too many canvas calls per frame {opf:.0f}')
    chk(s['sb']==0,f'{name} shadowBlur used on main canvas {s["sb"]}')
    chk(lay and lay['w']==lay['cw'],f'{name} map layer not at device resolution {lay}')
    chk(pops<opf*10,f'{name} paused battle still redraws a lot {pops:.0f} ops/s')
    chk(resumed>opf*.5,f'{name} did not resume drawing after unpause {resumed:.0f}')
    chk(hops<5,f'{name} home screen still drawing {hops:.0f} ops/s')
    chk(not errs,f'{name} pageerror {errs}')
    await ctx.close()
    return fps
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files'])
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
