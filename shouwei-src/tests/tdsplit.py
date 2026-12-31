# 镜裂 (echo split): killing a 回声镜妖 spawns exactly ET.echo.split (=2) 镜影 shards beside it, each with 30% of the
# echo's max HP, half its attack, def 0, smaller, same next tile; they walk the route toward the exit, the second one
# a little behind. The echo kill counts once (killed +1, 符力 +1); shards never change killed / 符力 / total, killing
# them counts nothing, a shard leak costs 1 ❤ and counts as a leak; the HUD progress bar never exceeds 100%; the
# battle does not end while shards are alive and ends once they are killed. A blocking guard picks a shard up when
# the echo it blocked dies. Splitting and drawing consume no Math.random. Badge: echo 裂, shard none; the echo info
# card lists 碎裂, the shard card 镜妖碎片, both fully on screen. A live save with shards restores them (type, kid, HP).
# A defeat with shard leaks shows the 镜影 tip. Heavy scene with 16 shards < 260 main-canvas 2D calls per frame.
# 3 phone sizes + tablet; no pageerror. Screenshots /tmp/tdsplit_*.png. RESULT 0 failures.
import asyncio,os
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
HOOK="""(()=>{const P=CanvasRenderingContext2D.prototype;window.__OPS=0;
 for(const k of ['drawImage','fill','stroke','fillRect','strokeRect','fillText','strokeText','arc','clearRect']){const o=P[k];P[k]=function(){if(this.canvas.id==='cv')window.__OPS++;return o.apply(this,arguments)}}
 const R=Math.random;window.__RND=0;Math.random=function(){window.__RND++;return R()}})()"""
# route chain from the first entrance + a guard deployed on it
SETUP="""(()=>{const S=__TD.SV;S.sand=99999;S.tut=1;const HC=__TD.HC;const ids=Object.keys(HC);const gd=ids.find(i=>HC[i].cls==='guard');
 S.owned[gd]=S.owned[gd]||{lv:30,pot:0};S.squad=[gd];__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;
 let s=G.spawns[0],ch=[[s[0],s[1]]],c=s[0],r=s[1];for(let i=0;i<60;i++){let best=null,bd=G.dist[r][c];for(const[dc,dr]of[[1,0],[-1,0],[0,1],[0,-1]]){const nc=c+dc,nr=r+dr;if(G.map[nr]&&G.map[nr][nc]!=null&&G.dist[nr][nc]<bd){bd=G.dist[nr][nc];best=[nc,nr]}}if(!best)break;c=best[0];r=best[1];ch.push([c,r])}
 window.__CH=ch;window.__GD=gd;return {ch:ch.length,gd}})()"""
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
def ov(a,b): return a['x']<b['x']+b['w']-.5 and a['x']+a['w']>b['x']+.5 and a['y']<b['y']+b['h']-.5 and a['y']+a['h']>b['y']+.5
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
  await ctx.add_init_script(HOOK);pg=await ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(SRC);await pg.wait_for_timeout(1200)
  st=await pg.evaluate(SETUP);chk(st['ch']>8 and st['gd'],f'{name} setup {st}')
  # 1 split basics (paused, synchronous)
  r=await pg.evaluate("""(()=>{const G=__TD.G,ch=__CH,ET=__TD.ET;G.paused=true;
   __TD.spawnE('echo',0);const e=G.en[G.en.length-1];e.x=ch[3][0]+.5;e.y=ch[3][1]+.5;e.c=ch[3][0];e.r=ch[3][1];e.tgt=ch[4];
   __TD.spawnE('imp',0);const im=G.en[G.en.length-1];im.x=e.x;im.y=e.y;im.tgt=e.tgt;const Ri=__RND;__TD.hurt(im,1e9,null);const rImp=__RND-Ri;G.en=G.en.filter(o=>!o.dead);G.killed--;
   const k0=G.killed,dp0=G.dp=20,tot=G.total,n0=G.en.length,mx=e.maxHp,atk=e.atk,R0=__RND;__TD.hurt(e,1e9,null);
   const S=G.en.filter(o=>o.type==='shard'&&!o.dead);
   return {split:ET.echo.split,kid:!!ET.shard.kid,dk:G.killed-k0,ddp:G.dp-dp0,tot:G.total-tot,ns:S.length,rnd:__RND-R0-rImp,
     hp:S.map(o=>[o.hp,o.maxHp]),mx,atk:S.map(o=>o.atk),a0:atk,def:S.map(o=>o.def),tg:S.map(o=>o.tgt&&o.tgt.join()),t4:ch[4].join(),
     d:S.map(o=>Math.hypot(o.x-e.x,o.y-e.y)),r:[ET.shard.r,ET.echo.r],dead:e.dead}})()""")
  chk(r['split']==2 and r['kid'],f'{name} ET flags {r}')
  chk(r['dead'] and r['ns']==2,f'{name} echo kill gave {r["ns"]} shards')
  chk(r['dk']==1 and abs(r['ddp']-1)<1e-6 and r['tot']==0,f'{name} kill count/符力/total {r["dk"]} {r["ddp"]} {r["tot"]}')
  chk(all(abs(a-r['mx']*.3)<1e-6 and abs(m-r['mx']*.3)<1e-6 for a,m in r['hp']),f'{name} shard hp {r["hp"]} vs {r["mx"]}')
  chk(all(abs(a-r['a0']*.5)<1e-6 for a in r['atk']) and all(d==0 for d in r['def']),f'{name} shard atk/def {r["atk"]} {r["def"]}')
  chk(all(t==r['t4'] for t in r['tg']),f'{name} shard next tile {r["tg"]} vs {r["t4"]}')
  chk(all(d<.6 for d in r['d']) and r['r'][0]<r['r'][1],f'{name} shard position/size {r["d"]} {r["r"]}')
  chk(r['rnd']<=0,f'{name} split consumed Math.random {r["rnd"]}')
  # 2 badge + cards
  bg=await pg.evaluate("(()=>{const E=__TD.ET;const b=__TD.eBadge;return [b(E.echo)&&b(E.echo)[1],b(E.shard),__TD.eTraits(E.echo).join(),__TD.eTraits(E.shard).join()]})()")
  chk(bg[0]=='裂' and bg[1] is None and '碎裂' in bg[2] and '镜妖碎片' in bg[3],f'{name} badge/traits {bg}')
  for ty in ['shard','echo']:
    if ty=='echo': await pg.evaluate("(()=>{const G=__TD.G,ch=__CH;__TD.spawnE('echo',0);const e=G.en[G.en.length-1];e.x=ch[2][0]+.5;e.y=ch[2][1]+.5;e.tgt=ch[3]})()")
    g=await pg.evaluate("""(ty)=>{const G=__TD.G,e=G.en.find(o=>o.type===ty&&!o.dead);__TD.showE(e);const p=document.getElementById('epanel'),q=p.getBoundingClientRect();
      const tr=p.querySelector('.tr').textContent,hud=[...document.querySelectorAll('#hud .pill,#hudR .btn')].filter(x=>x.offsetParent).map(x=>{const a=x.getBoundingClientRect();return {x:a.left,y:a.top,w:a.width,h:a.height}});
      return {r:{x:q.left,y:q.top,w:q.width,h:q.height},tr,hud,iw:innerWidth,ih:innerHeight,sh:p.scrollHeight,ch:p.clientHeight}}""",ty)
    await pg.wait_for_timeout(250);await pg.screenshot(path=f'/tmp/tdsplit_{name}_{ty}card.png')
    P=g['r'];chk(P['x']>=-1 and P['y']>=-1 and P['x']+P['w']<=g['iw']+1 and P['y']+P['h']<=g['ih']+1,f'{name} {ty} card off screen {P}')
    chk(g['sh']<=g['ch']+1,f'{name} {ty} card scrolls')
    for q in g['hud']: chk(not ov(P,q),f'{name} {ty} card covers HUD')
    chk(('碎裂' if ty=='echo' else '镜妖碎片') in g['tr'],f'{name} {ty} card traits {g["tr"]}')
    await pg.evaluate("document.getElementById('epanel').classList.add('hide');__TD.G.selE=null")
  await pg.evaluate("(()=>{const G=__TD.G;G.en=G.en.filter(e=>e.type==='shard')})()")
  # 3 shards walk toward the exit (running), second one behind; killing shards counts nothing
  r=await pg.evaluate("""(async()=>{const G=__TD.G;const d0=G.en.map(e=>G.dist[Math.floor(e.y)][Math.floor(e.x)]);G.paused=false;await new Promise(r=>setTimeout(r,1200));G.paused=true;
    const d1=G.en.map(e=>G.dist[Math.floor(e.y)][Math.floor(e.x)]),gap=Math.hypot(G.en[0].x-G.en[1].x,G.en[0].y-G.en[1].y);const k0=G.killed,dp0=G.dp=20;for(const e of G.en.slice())__TD.hurt(e,1e9,null);
    return {d0,d1,gap,dk:G.killed-k0,ddp:G.dp-dp0,left:G.en.filter(e=>!e.dead).length}})()""")
  chk(all(a<b for a,b in zip(r['d1'],r['d0'])),f'{name} shards did not walk toward the exit {r["d0"]}->{r["d1"]}')
  chk(r['gap']>.25,f'{name} shards stacked on each other {r["gap"]:.2f}')
  chk(r['dk']==0 and r['ddp']==0 and r['left']==0,f'{name} shard kills counted {r}')
  # 4 a guard blocking the echo picks a shard up after the kill
  r=await pg.evaluate("""(async()=>{const G=__TD.G,ch=__CH;G.en.length=0;let gi=-1;for(let i=4;i<ch.length-2;i++)if(__TD.canPlace(__GD,ch[i][0],ch[i][1])){gi=i;break}G.dp=99;__TD.deploy(__GD,ch[gi][0],ch[gi][1]);const u=G.units[0];u.hp=u.maxHp=1e7;
    __TD.spawnE('echo',0);const e=G.en[G.en.length-1];e.x=ch[gi-2][0]+.5;e.y=ch[gi-2][1]+.5;e.c=ch[gi-2][0];e.r=ch[gi-2][1];e.tgt=ch[gi-1];e.hp=e.maxHp=1e6;e.atk=0;G.paused=false;
    for(let i=0;i<60&&!(e.blk);i++)await new Promise(r=>setTimeout(r,100));const was=!!e.blk;G.paused=true;__TD.hurt(e,1e9,null);G.paused=false;
    for(const o of G.en)if(o.type==='shard'){o.hp=o.maxHp=1e6;o.atk=0}
    for(let i=0;i<40&&!G.en.some(o=>o.type==='shard'&&o.blk===u);i++)await new Promise(r=>setTimeout(r,100));G.paused=true;
    return {gi,was,blk:G.en.filter(o=>o.type==='shard'&&o.blk===u).length,cap:u.cls.block}})()""")
  chk(r['gi']>0 and r['was'],f'{name} guard never blocked the echo {r}')
  chk(r['blk']>=1,f'{name} guard did not block a shard {r}')
  await pg.screenshot(path=f'/tmp/tdsplit_{name}_block.png')
  # 5 shard leak costs 1 ❤ + leak; progress bar <= 100%; battle waits for shards
  r=await pg.evaluate("""(async()=>{const G=__TD.G,ch=__CH;for(const u of G.units.slice())G.units.splice(0,1);G.en.length=0;G.life=10;G.leak=0;G.killed=G.total-1;
    G.q.forEach(w=>{w.left=0});__TD.spawnE('echo',0);const e=G.en[G.en.length-1];const L=ch.length;e.x=ch[L-4][0]+.5;e.y=ch[L-4][1]+.5;e.c=ch[L-4][0];e.r=ch[L-4][1];e.tgt=ch[L-3];
    __TD.hurt(e,1e9,null);G.paused=false;let fin0=false;for(let i=0;i<5;i++){await new Promise(r=>setTimeout(r,60));if(G.fin&&G.en.length)fin0=true}
    for(let i=0;i<80&&G.en.length;i++)await new Promise(r=>setTimeout(r,100));
    const pw=parseFloat(document.getElementById('hProg').style.width);return {life:G.life,leak:G.leak,lt:G.leakT.shard||0,pw,fin0,fin:!!G.fin||G.over}})()""")
  chk(r['life']==8 and r['leak']==2 and r['lt']==2,f'{name} shard leaks {r}')
  chk(r['pw']<=100.01,f'{name} progress bar {r["pw"]}%')
  chk(not r['fin0'] and r['fin'],f'{name} battle end with shards alive {r}')
  # 6 defeat tip after shard leaks
  await pg.wait_for_timeout(200)
  r=await pg.evaluate("""(async()=>{__TD.startStage(7);const G=__TD.G;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.leakT={shard:3};G.leak=3;G.life=0;for(let i=0;i<40&&!G.over;i++)await new Promise(r=>setTimeout(r,100));
    return document.getElementById('res')?document.getElementById('res').textContent:document.body.textContent})()""")
  chk('镜影' in r,f'{name} defeat tip for shard leaks missing')
  # 7 live save restores shards
  r=await pg.evaluate("""(async()=>{__TD.SV.stars[6]=__TD.SV.stars[6]||1;__TD.startStage(7);const G=__TD.G,ch=__CH;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.t=5;
    __TD.spawnE('echo',0);const e=G.en[G.en.length-1];e.x=ch[3][0]+.5;e.y=ch[3][1]+.5;e.tgt=ch[4];__TD.hurt(e,1e9,null);G.en=G.en.filter(o=>!o.dead);G.en[0].hp=123;
    __TD.saveLive();const s=__TD.readLive();if(!s)return {ok:false};__TD.restoreLive(s);const H=__TD.G;const S=H.en.filter(o=>o.type==='shard');
    return {ok:true,n:S.length,kid:S.every(o=>o.T===__TD.ET.shard&&o.kid),hp:S.map(o=>Math.round(o.hp))}})()""")
  chk(r.get('ok') and r['n']==2 and r['kid'] and 123 in r['hp'],f'{name} live save shards {r}')
  await pg.evaluate("__TD.clearLive();document.getElementById('pm').classList.add('hide');__TD.G.paused=false")
  # 8 heavy scene: 16 shards + 4 echoes walking, draw cost and no Math.random while drawing
  await pg.evaluate("""(()=>{document.getElementById('res').classList.add('hide');__TD.startStage(7);const G=__TD.G,ch=__CH;G.q.forEach(w=>{w.t+=9999;w.next+=9999});G.en.length=0;G.life=999;G.speed=1;
    for(let i=0;i<10;i++){__TD.spawnE('echo',0);const e=G.en[G.en.length-1],j=1+i;e.x=ch[j][0]+.5;e.y=ch[j][1]+.5;e.c=ch[j][0];e.r=ch[j][1];e.tgt=ch[j+1]}
    for(const e of G.en.slice(0,8))__TD.hurt(e,1e9,null);for(const e of G.en)if(!e.dead){e.hp=e.maxHp=1e7;e.atk=0}})()""")
  await pg.wait_for_timeout(500)
  r=await pg.evaluate("""(async()=>{const G=__TD.G;G.paused=true;await new Promise(r=>setTimeout(r,80));window.__OPS=0;const R0=__RND;let n=0;const t0=performance.now();
    G.paused=false;await new Promise(res=>{(function f(){n++;if(performance.now()-t0<1000)requestAnimationFrame(f);else res()})()});
    return {opf:__OPS/n,ns:G.en.filter(e=>e.type==='shard').length}})()""")
  await pg.wait_for_timeout(600);await pg.screenshot(path=f'/tmp/tdsplit_{name}_heavy.png')
  chk(r['ns']>=16,f'{name} heavy scene shards {r["ns"]}')
  chk(r['opf']<260,f'{name} heavy scene {r["opf"]:.0f} calls/frame')
  rd=await pg.evaluate("(async()=>{const G=__TD.G;G.paused=true;await new Promise(r=>setTimeout(r,100));const R0=__RND;await new Promise(r=>setTimeout(r,500));return __RND-R0})()")
  chk(rd==0,f'{name} drawing consumed Math.random {rd}')
  print(name,'heavy',round(r['opf']),'shards',r['ns'],'ERR',errs[:2]);chk(not errs,f'{name} pageerror {errs[:2]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for s in SIZES: await run(b,*s)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
