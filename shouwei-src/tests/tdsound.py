# Sound settings + soft audio bus. 3 phone sizes + tablet, real touch.
# Home: speaker button beside 星砂 (>=40px, on screen, never overlapping tabs/星砂), tap cycles 中→低→关→高, toast, saved across reload.
# Pause menu: 音效 关/低/中/高 row (>=44px, on screen, never overlapping each other or the other buttons), tap sets the level.
# 关 creates no audio nodes at all in battle (battery); 高 plays; every sound goes through gain → lowpass → compressor
# (nothing connects straight to the speakers); going to the background suspends the audio engine.
# RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
HOOK="""(()=>{window.__AN=0;window.__CP=0;window.__RAW=0;const A=window.AudioContext||window.webkitAudioContext;const P=A.prototype;
 for(const k of ['createBufferSource','createOscillator']){const o=P[k];P[k]=function(){window.__AN++;return o.apply(this,arguments)}}
 const oc=P.createDynamicsCompressor;P.createDynamicsCompressor=function(){window.__CP++;return oc.apply(this,arguments)};
 const cn=AudioNode.prototype.connect;AudioNode.prototype.connect=function(t){if(t instanceof AudioDestinationNode&&!(this instanceof DynamicsCompressorNode))window.__RAW++;return cn.apply(this,arguments)};})()"""
def ov(a,b): return a['x']<b['x']+b['width']-1 and b['x']<a['x']+a['width']-1 and a['y']<b['y']+b['height']-1 and b['y']<a['y']+a['height']-1
async def box(pg,sel): return await pg.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height,t:e.textContent}})",sel)
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(900)
    inside=lambda r:r['x']>=-1 and r['y']>=-1 and r['x']+r['width']<=w+1 and r['y']+r['height']<=h+1
    sb=(await box(pg,'#hSnd'))
    chk(len(sb)==1,f'{name} home sound button missing');sb=sb[0]
    small=min(sb['width'],sb['height'])
    chk(small>=40,f'{name} home sound button too small {small}')
    chk(inside(sb),f'{name} home sound button off screen {sb}')
    for o in await box(pg,'.top [data-t], .top .cur'):
        chk(not ov(sb,o),f'{name} sound button overlaps {o["t"]}')
    chk('中' in sb['t'],f'{name} default level not 中: {sb["t"]}')
    await pg.screenshot(path=f'/tmp/snd_{name}_home.png')
    seq=[]
    for _ in range(4):
        await pg.tap('#hSnd');await pg.wait_for_timeout(150)
        seq.append(await pg.evaluate("__TD.SV.vol"))
    chk(seq==[1,0,3,2],f'{name} cycle wrong {seq}')
    tt=await pg.evaluate("document.getElementById('toast').textContent")
    chk('音效' in tt,f'{name} no toast {tt}')
    await pg.tap('#hSnd');await pg.wait_for_timeout(100)  # -> 低
    await pg.reload();await pg.wait_for_timeout(800)
    v=await pg.evaluate("__TD.SV.vol");t=(await box(pg,'#hSnd'))[0]['t']
    chk(v==1 and '低' in t,f'{name} level not saved after reload {v} {t}')
    # battle + pause menu
    await pg.evaluate("""()=>{const S=__TD.SV;S.auto=true;__TD.startStage(0);const G=__TD.G;
      for(const id of S.squad){let d=false;for(let r=0;r<G.map.length&&!d;r++)for(let c=0;c<G.map[0].length&&!d;c++)if(__TD.canPlace(id,c,r)){G.dp=99;__TD.deploy(id,c,r);d=true}}G.speed=3;G.t=Math.max(G.t,(G.q[0]||{t:0}).t-1)}""")
    await pg.wait_for_timeout(300)
    await pg.tap('#bPause');await pg.wait_for_timeout(300)
    vb=await box(pg,'#pmVol .btn');ob=await box(pg,'#pm > .btn')
    chk(len(vb)==4,f'{name} pause volume row has {len(vb)} buttons')
    for i,x in enumerate(vb):
        chk(min(x['width'],x['height'])>=44,f'{name} volume button {x["t"]} too small')
        chk(inside(x),f'{name} volume button {x["t"]} off screen')
        for y in vb[i+1:]+ob: chk(not ov(x,y),f'{name} volume button {x["t"]} overlaps {y["t"]}')
    cur=await pg.evaluate("document.querySelector('#pmVol .btn:not(.g)').textContent")
    chk(cur=='低',f'{name} pause row highlights {cur}')
    await pg.screenshot(path=f'/tmp/snd_{name}_pause.png')
    # 关: no nodes
    await pg.tap('#pmVol [data-v="0"]');await pg.wait_for_timeout(150)
    chk(await pg.evaluate("__TD.SV.vol")==0,f'{name} 关 not applied')
    await pg.tap('#pmGo');await pg.evaluate("(()=>{const G=__TD.G,w=G.q.find(w=>w.left>0);if(w)G.t=Math.max(G.t,w.t-.5)})()");await pg.evaluate("window.__AN=0");await pg.wait_for_timeout(5000)
    st=await pg.evaluate("({an:__AN,t:__TD.G.t,u:__TD.G.units.length,k:__TD.G.q.reduce((a,w)=>a+w.n-w.left,0)})")
    chk(st["k"]>0,f"{name} no enemies spawned in the muted window {st}")
    chk(st['an']==0,f'{name} muted but created {st["an"]} audio nodes {st}')
    # 高: plays through the bus
    await pg.tap('#bPause');await pg.wait_for_timeout(200)
    await pg.tap('#pmVol [data-v="3"]');await pg.wait_for_timeout(100)
    await pg.tap('#pmGo');await pg.evaluate("(()=>{const G=__TD.G,w=G.q.find(w=>w.left>0);if(w)G.t=Math.max(G.t,w.t-.5)})()");await pg.evaluate("window.__AN=0");await pg.wait_for_timeout(5000)
    a=await pg.evaluate("({an:__AN,cp:__CP,raw:__RAW,g:__TD.master?__TD.master.gain.value:-1,st:__TD.ac?__TD.ac.state:''})")
    print(name,'muted',st,'loud',a)
    chk(a['an']>0,f'{name} 高 but no sound created {a}')
    chk(a['cp']==1,f'{name} expected one compressor, got {a["cp"]}')
    chk(a['raw']==0,f'{name} {a["raw"]} nodes connect straight to speakers')
    chk(abs(a['g']-1)<.05,f'{name} master gain not 1 at 高: {a["g"]}')
    # background suspends
    over=await pg.evaluate("__TD.G.over")
    await pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    await pg.wait_for_timeout(300)
    s=await pg.evaluate("__TD.ac.state")
    chk(s=='suspended',f'{name} audio not suspended in background: {s}')
    chk(over or await pg.evaluate("!document.getElementById('pm').classList.contains('hide')"),f'{name} background did not pause')
    chk(not errs,f'{name} pageerror {errs}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files','--autoplay-policy=no-user-gesture-required'])
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
