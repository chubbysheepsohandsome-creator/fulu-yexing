# Reserve deploy (预约部署): a rail card that is short of 符力 or on redeploy cooldown can still be dragged (or picked and
# tapped) onto a valid tile. The drag label then says "预约 · 差 N 符力" / "预约 · 冷却 N 秒" in blue; releasing on a tile
# deploys nothing but reserves that tile: the rail card gets a blue frame + 已预约 label inside the card (not over the
# cost / class / name), the map shows a faint ghost with a 符力 fill ring and a "预约 · 差 N" chip inside the map and on
# screen. As soon as 符力 >= cost and the cooldown is over, the hero deploys on exactly that tile with the normal cost
# (not before, not while paused or while another card is being dragged). Tapping the card again or the reserved tile
# cancels it; a new reservation replaces the old one; if another unit takes the tile it is cancelled with a toast.
# A card with enough 符力 still deploys at once. Auto layout skips the reserved hero. Drawing consumes no Math.random;
# < 260 main-canvas 2D calls per frame. Real touch on 3 phone sizes + tablet. RESULT line must report 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}
 const R=Math.random;window.__RND=0;Math.random=function(){window.__RND++;return R()}})()"""
async def run(b,name,w,h):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
    await ctx.add_init_script(HOOK)
    pg=await ctx.new_page();cdp=await ctx.new_cdp_session(pg)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(1400)
    await pg.evaluate("""()=>{const S=__TD.SV;S.tut=1;S.stars[0]=3;S.autoLay=false;S.auto=false;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:5,pot:0};
      S.squad=['shuo','shan','yan','ling','qing','jinyuan'];__TD.startStage(2);const G=__TD.G;G.brief=false;G.paused=false;G.speed=0.0001;G.dp=0}""")
    await pg.wait_for_timeout(400)
    async def press(x,y): await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    async def move(x0,y0,x1,y1,n=10):
        for i in range(1,n+1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/n,'y':y0+(y1-y0)*i/n}]});await pg.wait_for_timeout(20)
    async def release(): await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(250)
    async def tap(x,y): await press(x,y);await pg.wait_for_timeout(40);await release()
    async def card(id): return await pg.evaluate("id=>{const R=document.querySelector('.dc[data-id='+id+']').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]}",id)
    async def tile(id,k=0):
        return await pg.evaluate("""([id,k])=>{const G=__TD.G,L=[];for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r))L.push([c,r]);const q=L[Math.min(k,L.length-1)];return {c:q[0],r:q[1],xy:__TD.tileCenter(q[0],q[1])}}""",[id,k])
    async def st(): return await pg.evaluate("""()=>{const G=__TD.G,R=__TD.rsv,card=R?document.querySelector('.dc[data-id='+R.id+']'):null,rv=card&&card.querySelector('.rv');const r=e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}};
      return {rsv:R?{id:R.id,c:R.c,r:R.r}:null,units:G.units.map(u=>[u.id,u.c,u.r]),dp:G.dp,toast:document.getElementById('toast').textContent,
       card:card?{cls:card.classList.contains('rsv'),c:r(card),rv:rv?r(rv):null,rvt:rv?rv.textContent:'',parts:[...card.querySelectorAll('b,em,small')].map(r)}:null}}""")
    M=await pg.evaluate("__TD.map")
    # 1. drag a short card (guard 'shan') onto a tile -> reservation
    hid='shan';cost=await pg.evaluate("id=>__TD.HC[id].cost",hid)
    cx,cy=await card(hid);T1=await tile(hid,1);tx,ty=T1['xy']
    await press(cx,cy);await move(cx,cy,tx,ty,12)
    d=await pg.evaluate("__TD.drag");chk(d is not None and d['msg'].startswith('预约') and '差' in d['msg'],f'{name} drag label not 预约: {d}')
    await release()
    s=await st()
    chk(s['rsv'] is not None and s['rsv']['id']==hid and [s['rsv']['c'],s['rsv']['r']]==[T1['c'],T1['r']],f'{name} drag did not reserve tile {T1} -> {s["rsv"]}')
    chk(not s['units'],f'{name} short drag deployed {s["units"]}')
    chk('预约' in s['toast'],f'{name} reserve toast "{s["toast"]}"')
    C=s['card'];chk(C and C['cls'] and C['rv'] and C['rvt']=='已预约',f'{name} rail card not marked {C}')
    if C and C['rv']:
        R=C['rv'];B=C['c'];chk(R['x']>=B['x']-.5 and R['x']+R['w']<=B['x']+B['w']+.5 and R['y']>=B['y']-.5 and R['y']+R['h']<=B['y']+B['h']+.5,f'{name} 已预约 label outside card')
        for q in C['parts']: chk(not ov(R,q),f'{name} 已预约 label covers card text {q}')
    # chip drawn inside the map / screen; frame cost and no Math.random
    f=await pg.evaluate("""()=>new Promise(res=>{const o=__OPS,r0=__RND;let n=0;const s=performance.now();requestAnimationFrame(function k(){if(++n<20)requestAnimationFrame(k);else res({ops:(__OPS-o)/n,rr:__TD.rsvR,ms:performance.now()-s})})})""")
    rr=f['rr'];G=await pg.evaluate("(()=>{const G=__TD.G;return {C:G.map[0].length,R:G.map.length}})()")
    chk(rr is not None,f'{name} no reservation chip drawn')
    if rr:
        chk(rr['x']>=M['OX']-.5 and rr['y']>=M['OY']-.5 and rr['x']+rr['w']<=M['OX']+G['C']*M['T']+.5 and rr['y']+rr['h']<=M['OY']+G['R']*M['T']+.5,f'{name} chip outside map {rr}')
        chk(rr['x']>=0 and rr['y']>=0 and rr['x']+rr['w']<=M['VW'] and rr['y']+rr['h']<=M['VH'],f'{name} chip off screen {rr}')
        chk(rr['h']>=16,f'{name} chip too small {rr}')
    chk(f['ops']<260,f'{name} reserve frame {f["ops"]:.0f} calls')
    rn=await pg.evaluate("()=>new Promise(res=>{const G=__TD.G;G.paused=true;const a=__RND;setTimeout(()=>{const d=__RND-a;G.paused=false;res(d)},700)})")
    chk(rn==0,f'{name} drawing consumed Math.random {rn}')
    await pg.screenshot(path=f'/tmp/rsv_{name}.png')
    # 2. not before enough 符力, not while paused, not while dragging; then exactly on the tile with the cost
    s=await pg.evaluate("c=>{const G=__TD.G;G.dp=c-0.5;__TD.update(0.01);return G.units.length}",cost);chk(s==0,f'{name} deployed before enough 符力')
    s=await pg.evaluate("c=>{const G=__TD.G;G.dp=c+0.2;G.paused=true;__TD.update(0.01);__TD.rsvStep();const n=G.units.length;G.paused=false;G.dp=0;return n}",cost);chk(s==0,f'{name} deployed while paused')
    s=await pg.evaluate("c=>{const G=__TD.G;G.dp=c+0.2;G.drag={id:'yan',x:0,y:0,sx:0,sy:0,moved:false};__TD.update(0.01);const n=G.units.length;G.drag=null;G.dp=0;return n}",cost);chk(s==0,f'{name} deployed while another card is dragged')
    s=await pg.evaluate("c=>{const G=__TD.G;G.dp=c+0.2;__TD.update(0.01);return {u:G.units.map(u=>[u.id,u.c,u.r]),dp:G.dp,rsv:__TD.rsv}}",cost)
    chk(s['u']==[[hid,T1['c'],T1['r']]],f'{name} reserved hero not deployed on its tile {s["u"]}')
    chk(abs(s['dp']-0.2-0.011)<0.05 or abs(s['dp']-0.2)<0.05,f'{name} cost not deducted once: dp {s["dp"]}')
    chk(s['rsv'] is None,f'{name} reservation not cleared after deploy')
    s=await st();chk(s['card'] is None,f'{name} card still marked')
    rvn=await pg.evaluate("document.querySelectorAll('.dc .rv').length");chk(rvn==0,f'{name} 已预约 label left on rail')
    # 3. pick mode: tap short card, tap tile -> reserve; tap card again -> cancel
    hid2='yan';await pg.evaluate("__TD.G.dp=0")
    cx,cy=await card(hid2);await tap(cx,cy)
    s=await st();chk('预约' in s['toast'],f'{name} pick short toast "{s["toast"]}"')
    T2=await tile(hid2,0);await tap(*T2['xy'])
    s=await st();chk(s['rsv'] and s['rsv']['id']==hid2 and [s['rsv']['c'],s['rsv']['r']]==[T2['c'],T2['r']],f'{name} pick-tap did not reserve {s["rsv"]}')
    chk(len(s['units'])==1,f'{name} pick-tap deployed')
    await tap(cx,cy);s=await st();chk(s['rsv'] is None and '取消' in s['toast'],f'{name} card tap did not cancel: {s["rsv"]} "{s["toast"]}"')
    g=await pg.evaluate("()=>!!__TD.G.drag||!!__TD.G.pick");chk(not g,f'{name} cancel tap left a drag/pick')
    # 4. tap the reserved tile cancels it
    await tap(cx,cy);await tap(*T2['xy']);s=await st();chk(s['rsv'] is not None,f'{name} re-reserve failed')
    await tap(*T2['xy']);s=await st();chk(s['rsv'] is None and '取消' in s['toast'],f'{name} tile tap did not cancel')
    # 5. a new reservation replaces the old one
    await tap(cx,cy);await tap(*T2['xy'])
    hid3='ling';c3=await card(hid3);await tap(*c3);T3=await tile(hid3,2);await tap(*T3['xy'])
    s=await st();chk(s['rsv'] and s['rsv']['id']==hid3 and [s['rsv']['c'],s['rsv']['r']]==[T3['c'],T3['r']],f'{name} new reservation did not replace {s["rsv"]}')
    n=await pg.evaluate("document.querySelectorAll('.dc.rsv').length");chk(n==1,f'{name} {n} cards marked reserved')
    # 6. tile taken by another unit -> cancelled with toast
    await pg.evaluate("t=>{const G=__TD.G;G.dp=99;__TD.deploy('yan',t.c,t.r);G.dp=0;__TD.update(0.01)}",T3)
    s=await st();chk(s['rsv'] is None and '占用' in s['toast'],f'{name} occupied tile not cancelled "{s["toast"]}"')
    # 7. cooldown: enough 符力 but cooling -> reserve, deploys when cooldown ends
    await pg.evaluate("()=>{const G=__TD.G;G.cd.ling=6;G.dp=99}")
    c3=await card(hid3);await tap(*c3);T4=await tile(hid3,3);await tap(*T4['xy'])
    s=await st();chk(s['rsv'] and s['rsv']['id']==hid3 and not any(u[0]==hid3 for u in s['units']),f'{name} cooldown reserve failed {s}')
    d=await pg.evaluate("__TD.G.units.length");await pg.evaluate("()=>{__TD.update(0.01)}");d2=await pg.evaluate("__TD.G.units.length");chk(d==d2,f'{name} deployed during cooldown')
    await pg.evaluate("()=>{const G=__TD.G;G.cd.ling=0;__TD.update(0.01)}")
    s=await st();chk(any(u==[hid3,T4['c'],T4['r']] for u in s['units']) and s['rsv'] is None,f'{name} cooldown reserve did not deploy {s["units"]}')
    # 8. affordable card still deploys at once by drag
    await pg.evaluate("__TD.G.dp=99");hid4='qing';cx,cy=await card(hid4);T5=await tile(hid4,0)
    await press(cx,cy);await move(cx,cy,T5['xy'][0],T5['xy'][1],12)
    d=await pg.evaluate("__TD.drag");chk(d and d['msg'].startswith('部署'),f'{name} affordable drag label {d}')
    await release();s=await st();chk(any(u[0]==hid4 for u in s['units']) and s['rsv'] is None,f'{name} affordable drag did not deploy at once')
    # 9. auto layout skips the reserved hero
    r=await pg.evaluate("""()=>{const G=__TD.G,S=__TD.SV;G.dp=0;G.rsv={id:'jinyuan',c:0,r:0};const old=S.autoLay;S.autoLay=true;G.ghost=[{id:'jinyuan',c:1,r:1},{id:'shuo',c:2,r:2}];let g=null;try{g=__TD.alNext()}catch(e){g={err:String(e)}}S.autoLay=old;G.rsv=null;G.ghost=[];return g&&g.id}""")
    chk(r!='jinyuan',f'{name} auto layout picked reserved hero {r}')
    chk(not errs,f'{name} pageerror {errs[:2]}')
    print(name,'done',len(fails),flush=True)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for s in SIZES: await run(b,*s)
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
