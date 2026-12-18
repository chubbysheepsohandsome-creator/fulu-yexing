# Deploy recommendations: while a card is dragged or picked for tap-to-deploy, every valid tile is shaded by how
# much of the enemy routes it covers and the best (up to 3, spaced >= 2 tiles apart) get a gold "荐" badge inside
# the map. Ranged: best tile covers the most route; medic: counts units in reach; ground: on a route.
# Dragging onto a tile extends the drag label: "部署 · 职业 · 覆盖 N 格 / 可治疗 N 人 / 阻挡 N" (+ "· 荐" in gold on a
# recommended tile), N matches an independent count; the label stays on screen and off the HUD.
# The first-play tutorial shows no badges. Drag frame stays < 260 main-canvas 2D calls. 3 phone sizes + tablet,
# real touch. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;window.__REC=0;window.__D=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv'){window.__OPS++;if(k==='fillText'&&arguments[0]==='荐')window.__REC++;if(k==='clearRect')window.__D++}return o.apply(this,arguments)}}})()"""
# independent count of route tiles in reach / units in reach
COV="""(id,c,r)=>{const T=__TD,G=T.G,cl={sword:1.25,guard:1.1,caster:2.6,medic:2.7,snipe:3.6}[T.HC[id].cls];
 if(T.HC[id].cls==='medic')return G.units.filter(u=>Math.hypot(u.c-c,u.r-r)<=cl).length;
 const S=new Set();for(const sp of G.spawns)for(const [a,b] of T.routeOf(sp))if(Math.hypot(a-c,b-r)<=cl)S.add(a+','+b);return S.size}"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def touch(t,x=0,y=0): await cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]});await pg.wait_for_timeout(35)
    async def frame_rec():
        await pg.evaluate("window.__REC=0;window.__OPS=0;window.__D=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<600)requestAnimationFrame(f)})()")
        await pg.wait_for_timeout(750);return await pg.evaluate("({rec:__REC,ops:__OPS,n:__N,d:__D})")
    await pg.goto(SRC);await pg.wait_for_timeout(1200)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;S.tut=1;S.slow=0;__TD.doPull(10);__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.auto=false;
      const ids=Object.keys(S.owned),by={};for(const id of ids){const c=__TD.HC[id].cls;(by[c]=by[c]||[]).push(id)}const sq=[];for(const c in by)sq.push(by[c][0]);for(const id of ids)if(sq.length<8&&!sq.includes(id))sq.push(id);S.squad=sq}""")
    nst=await pg.evaluate("__TD.STAGES.length")
    for st in range(0,nst,3 if name in('pm','pad') else 2):
        await pg.evaluate(f"()=>{{__TD.startStage({st});__TD.G.paused=true;__TD.G.dp=99}}");await pg.wait_for_timeout(150)
        res=await pg.evaluate("""(COVs)=>{const COV=eval(COVs),T=__TD,G=T.G,out=[];const M=T.map,MW=M.OX+G.map[0].length*M.T,MH=M.OY+G.map.length*M.T;
          for(const id of T.SV.squad){const cls=T.HC[id].cls,R=T.recTiles(id),bad=[];
            for(const [c,r,s] of R.top){if(!T.canPlace(id,c,r))bad.push('not placeable '+c+','+r);if(s<R.mx*.6-1e-9)bad.push('weak '+s+'/'+R.mx)}
            for(let i=0;i<R.top.length;i++)for(let j=i+1;j<R.top.length;j++)if(Math.hypot(R.top[i][0]-R.top[j][0],R.top[i][1]-R.top[j][1])<2)bad.push('too close');
            for(let i=1;i<R.top.length;i++)if(R.top[i][2]>R.top[i-1][2])bad.push('not sorted');
            if(R.all.length&&!R.top.length)bad.push('no recommendation with '+R.all.length+' tiles');
            if(R.top.length>3)bad.push('more than 3');
            if(cls==='caster'||cls==='snipe'){const best=Math.max(...R.all.map(([c,r])=>COV(id,c,r)));if(R.top.length&&COV(id,R.top[0][0],R.top[0][1])<best*.7)bad.push('best tile covers '+COV(id,R.top[0][0],R.top[0][1])+' < '+best)}
            if(cls==='sword'||cls==='guard'){for(const [c,r] of R.top)if(!T.routeW()[c+','+r])bad.push('ground rec off route')}
            for(const [c,r] of R.top){const x=M.OX+(c+1)*M.T,y=M.OY+r*M.T;if(x>MW+.5||y<M.OY-.5)bad.push('badge outside map')}
            out.push([id,cls,R.top.length,bad])}return out}""",eval_js(COV))
        for id,cls,n,bad in res:
            for x in bad: chk(False,f'{name} stage {st} {id}/{cls}: {x}')
        # badges are drawn while a card is picked (tap-to-deploy)
        await pg.evaluate("()=>{const G=__TD.G;G.pick={id:__TD.SV.squad[0]};__TD.renderBar()}")
        f=await frame_rec();ntop=await pg.evaluate("__TD.recTiles(__TD.SV.squad[0]).top.length")
        chk(f['d']>0 and abs(f['rec']/f['d']-ntop)<.01,f'{name} stage {st} picked: 荐 badges per frame {f} expected {ntop}')
        await pg.evaluate("__TD.G.pick=null")
    # real touch drag mid-battle onto the best and a non-recommended tile, every class
    await pg.evaluate("()=>{__TD.startStage(6);const G=__TD.G;G.dp=99;G.speed=1;G.life=999}");await pg.wait_for_timeout(300)
    for _ in range(3):
        await pg.evaluate("()=>{const G=__TD.G;for(const id of __TD.SV.squad.slice(4)){if(G.units.some(u=>u.id===id))continue;const R=__TD.recTiles(id);if(R.top.length){G.dp=99;__TD.deploy(id,R.top[0][0],R.top[0][1])}}}")
    await pg.wait_for_timeout(3000)
    hud=await pg.evaluate("[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(e=>e.offsetParent).map(e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}})")
    async def client_rect(d):
        a=await pg.evaluate(f"__TD.toClient({d['x']},{d['y']})");c=await pg.evaluate(f"__TD.toClient({d['x']+d['w']},{d['y']+d['h']})")
        return {'x':min(a[0],c[0]),'y':min(a[1],c[1]),'w':abs(c[0]-a[0]),'h':abs(c[1]-a[1])}
    done=set();shot=False
    for _ in range(4):
        cards=await pg.evaluate("[...document.querySelectorAll('.dc')].filter(e=>!__TD.G.units.some(u=>u.id===e.dataset.id)).map(e=>{const R=e.getBoundingClientRect();return [e.dataset.id,__TD.HC[e.dataset.id].cls,R.left+R.width/2,R.top+R.height/2]})")
        cards=[c for c in cards if c[1] not in done]
        if not cards: break
        cid,cls,x0,y0=cards[0];done.add(cls)
        await pg.evaluate("__TD.G.dp=99;__TD.G.cd={}")
        R=await pg.evaluate(f"__TD.recTiles('{cid}')")
        if not R['top']: chk(False,f'{name} {cid} no top tile mid-battle');continue
        M=await pg.evaluate("__TD.map")
        others=[t for t in R['all'] if all((t[0]-q[0])**2+(t[1]-q[1])**2>=1 for q in R['top'])]
        for tgt,want in [(R['top'][0],True)]+([(others[len(others)//2],False)] if others else []):
            c,r=tgt[0],tgt[1]
            tx,ty=await pg.evaluate(f"__TD.toClient({M['OX']}+{M['T']}*({c}+.5),{M['OY']}+{M['T']}*({r}+.5))")
            await touch('touchStart',x0,y0)
            for k in range(1,8): await touch('touchMove',x0+(tx-x0)*k/7,y0+(ty-y0)*k/7)
            await pg.wait_for_timeout(150)
            d=await pg.evaluate("__TD.drag");sn=await pg.evaluate("__TD.G.drag&&__TD.G.drag.snap")
            chk(d is not None and d['msg'].startswith('部署'),f'{name} {cls} drag label {d}')
            if d and sn==[c,r]:
                chk(('荐' in d['msg'])==want and d['rec']==want,f'{name} {cls} tile {c},{r} rec={want} label "{d["msg"]}"')
                n=await pg.evaluate(f"({COV})('{cid}',{c},{r})")
                if cls=='medic': chk(f'可治疗 {n} 人' in d['msg'],f'{name} medic count {n} vs "{d["msg"]}"')
                elif cls in('caster','snipe'): chk(f'覆盖 {n} 格' in d['msg'],f'{name} {cls} coverage {n} vs "{d["msg"]}"')
                else: chk('阻挡' in d['msg'],f'{name} {cls} block label "{d["msg"]}"')
                L=await client_rect(d);vw,vh=w,h
                chk(L['x']>=-.5 and L['y']>=-.5 and L['x']+L['w']<=vw+.5 and L['y']+L['h']<=vh+.5,f'{name} {cls} label off screen {L}')
                for q in hud: chk(not ov(L,q),f'{name} {cls} label overlaps HUD {L} {q}')
            elif d: chk(False,f'{name} {cls} snapped {sn} instead of {c},{r}')
            f=await frame_rec();chk(f['d']>0 and f['ops']/f['d']<260,f'{name} {cls} drag frame {f["ops"]/max(1,f["d"]):.0f} calls')
            if not shot and want: await pg.screenshot(path=f'/tmp/tdrec_{name}.png');shot=True
            for k in range(1,6): await touch('touchMove',tx+(x0-tx)*k/5,ty+(y0-ty)*k/5)
            await touch('touchEnd');await pg.wait_for_timeout(100);await pg.evaluate("__TD.G.pick=null")
    # tutorial (fresh save, 1-1 entered from the stage page): no 荐 badges
    ctx2=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
    await ctx2.add_init_script(HOOK);pg2=await ctx2.new_page();c2=await ctx2.new_cdp_session(pg2);pg2.on('pageerror',lambda e:errs.append(str(e)))
    await pg2.goto(SRC);await pg2.wait_for_timeout(1200)
    x,y=await pg2.evaluate("(()=>{const r=document.querySelector('.stg.cur').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await c2.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await c2.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg2.wait_for_timeout(800)
    tut=await pg2.evaluate("__TD.tut")
    chk(tut is not None,f'{name} tutorial did not start')
    if tut:
        await pg2.evaluate("()=>{const G=__TD.G;G.pick={id:__TD.tut.gid||__TD.tut.hid}}")
        await pg2.evaluate("window.__REC=0;window.__N=0;window.__t0=performance.now();(function f(){window.__N++;if(performance.now()-window.__t0<500)requestAnimationFrame(f)})()");await pg2.wait_for_timeout(650)
        f=await pg2.evaluate("({rec:__REC,n:__N})");chk(f['n']>0 and f['rec']==0,f'{name} tutorial shows 荐 badges {f}')
    await ctx2.close()
    chk(not errs,f'{name} pageerror {errs}')
    await ctx.close()
def eval_js(s): return s
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
