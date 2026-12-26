# 险境 (hard mode): the stage page has a 普通 / 险境 switch above the chapters, buttons >=44px, on screen, never
# overlapping each other, the top bar or the chapter headers, text not clipped, on 3 phone sizes + tablet. Before 1-6 is
# cleared 险境 is locked: a real tap only toasts and changes nothing. After that a real tap switches every stage card to
# its 险境 version (red .hd cards, own stars, chapter header 险境 ★ n/18 without reward buttons); a 险境 stage is open
# only when its normal stage is cleared and (first of the chapter or the previous 险境 stage cleared); the first open
# uncleared one is highlighted; tapping a locked one toasts and starts nothing. The mode is saved across reload. Tapping
# an open card shows the briefing with the ×HP/×ATK chip, 出战 by touch starts a battle with G.hd=1 whose enemies have
# exactly HKH× HP and HKA× attack of the normal version. A win saves 险境 stars only (normal stars and chapter rewards
# untouched) and gives the 险境 reward; the result card says 险境 and 下一关 only appears when the next 险境 stage is
# open, and starts it in 险境. Pause-menu restart keeps 险境; a live save resumes in 险境. Switching back to 普通 starts
# normal battles. Screenshots /tmp/tdhard_*.png. RESULT 0 failures.
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
GEOM="""()=>{const ov=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
 const bs=[...document.querySelectorAll('.mds .md')],R=bs.map(b=>b.getBoundingClientRect());let o=0;
 const oth=[...document.querySelectorAll('#home .top .btn,#home .top .cur,#home .top h1,.chap h3 .cn,.chap h3 .cs,.chap h3 .csb,.stg')].map(e=>e.getBoundingClientRect());
 for(let i=0;i<R.length;i++){for(const x of oth)if(ov(R[i],x))o++;for(let j=i+1;j<R.length;j++)if(ov(R[i],R[j]))o++}
 const small=R.some(a=>Math.min(a.width,a.height)<44),clip=bs.some(b=>b.scrollWidth>b.clientWidth+1||[...b.children].some(k=>k.scrollWidth>k.clientWidth+1));
 const off=R.some(a=>a.left<-1||a.right>innerWidth+1||a.top<-1);
 const cards=[...document.querySelectorAll('.stg')].map(e=>({id:+e.dataset.s,hd:e.classList.contains('hd'),lock:e.classList.contains('lock'),cur:e.classList.contains('cur'),st:(e.querySelector('.st').textContent.match(/★/g)||[]).length}));
 return {o,small,clip,off,n:bs.length,cards,csb:document.querySelectorAll('.csb').length,hdh:[...document.querySelectorAll('.chap h3 .cs')].map(e=>e.textContent)}}"""
async def main():
  fails=0
  def chk(c,m):
    nonlocal fails
    if not c:fails+=1;print('FAIL',m)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=1)
      pg=await ctx.new_page()
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(URL);await pg.wait_for_timeout(900)
      async def tap(sel):
        await pg.evaluate("s=>document.querySelector(s).scrollIntoView({block:'center'})",sel);await pg.wait_for_timeout(200)
        bb=await pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
        await pg.touchscreen.tap(bb[0],bb[1]);await pg.wait_for_timeout(350)
      toast=lambda:pg.evaluate("document.getElementById('toast').textContent")
      # --- locked before 1-6
      await pg.evaluate("()=>{const S=__TD.SV;S.tut=1;S.stars={0:3,1:3,2:2};S.hs={};S.hm=0;__TD.HM=0;__TD.home()}");await pg.wait_for_timeout(300)
      g=await pg.evaluate(GEOM)
      chk(g['n']==2 and g['o']==0 and not g['small'] and not g['clip'] and not g['off'],f'{name} locked switch geom {g["o"]} {g["small"]} {g["clip"]} {g["off"]}')
      await tap('[data-md="1"]')
      chk(await pg.evaluate("__TD.HM")==0 and '1-6' in await toast(),f'{name} locked tap')
      chk(not any(c['hd'] for c in (await pg.evaluate(GEOM))['cards']),f'{name} locked shows hd cards')
      await pg.screenshot(path=f'/tmp/tdhard_{name}_lock.png')
      # --- unlocked
      await pg.evaluate("()=>{const S=__TD.SV;S.stars={};for(let i=0;i<9;i++)S.stars[i]=3;S.hs={0:3,1:2,6:1};S.csg={};S.hdTip=0;S.sand=1000;__TD.home()}");await pg.wait_for_timeout(300)
      await tap('[data-md="1"]')
      chk(await pg.evaluate("__TD.HM")==1 and await pg.evaluate("__TD.SV.hm")==1,f'{name} switch to hard')
      chk('险境' in await toast(),f'{name} no first-time tip')
      await pg.evaluate("window.scrollTo(0,0);document.getElementById('home').scrollTop=0");await pg.wait_for_timeout(200)
      g=await pg.evaluate(GEOM)
      chk(g['o']==0 and not g['small'] and not g['clip'] and not g['off'],f'{name} hard switch geom {g["o"]} {g["small"]} {g["clip"]} {g["off"]}')
      hs={0:3,1:2,6:1};st={i:3 for i in range(9)}
      def openx(i):return bool(st.get(i)) and (i%6==0 or bool(hs.get(i-1)))
      cs=g['cards'];chk(len(cs)==18 and all(c['hd'] for c in cs),f'{name} not all hd')
      for c in cs:
        chk(c['lock']==(not openx(c['id'])),f'{name} card {c["id"]} lock {c["lock"]}');chk(c['st']==hs.get(c['id'],0),f'{name} card {c["id"]} stars {c["st"]}')
      cur=[c['id'] for c in cs if c['cur']];chk(cur==[2],f'{name} cur {cur}')
      chk(g['csb']==0 and g['hdh'][0].startswith('险境') and '5/18' in g['hdh'][0] and '1/18' in g['hdh'][1],f'{name} headers {g["hdh"]} csb {g["csb"]}')
      await pg.screenshot(path=f'/tmp/tdhard_{name}_a.png')
      await tap('[data-s="8"]')
      chk(await pg.evaluate("!__TD.G") and '险境 2-2' in await toast(),f'{name} locked hard 2-3')
      await tap('[data-s="9"]')
      chk(await pg.evaluate("!__TD.G") and '普通 2-4' in await toast(),f'{name} locked hard 2-4 (normal not cleared)')
      # reload keeps mode
      await pg.reload();await pg.wait_for_timeout(900)
      chk(await pg.evaluate("__TD.HM")==1 and await pg.evaluate("document.querySelectorAll('.stg.hd').length")==18,f'{name} mode not kept')
      # normal enemy stats for comparison
      nb=await pg.evaluate("()=>{__TD.startStage(2,0);__TD.spawnE('golem',0);const e=__TD.G.en[0];const r=[e.maxHp,e.atk,e.def,__TD.G.hd];__TD.home();return r}")
      # --- briefing + start by touch
      await tap('[data-s="2"]')
      bf=await pg.evaluate("""()=>{const b=document.getElementById('brf');const c=b.querySelector('.bc').getBoundingClientRect();return {vis:!b.classList.contains('hide'),hd:b.classList.contains('hd'),txt:b.textContent,in:c.left>=-1&&c.top>=-1&&c.right<=innerWidth+1&&c.bottom<=innerHeight+1,inner:b.querySelector('.bc').scrollHeight<=b.querySelector('.bc').clientHeight+1,chip:!!b.querySelector('.hdc')}}""")
      chk(bf['vis'] and bf['hd'] and bf['chip'] and '险境' in bf['txt'] and '×1.5' in bf['txt'] and bf['in'] and bf['inner'],f'{name} briefing {bf}')
      await pg.screenshot(path=f'/tmp/tdhard_{name}_b.png')
      await tap('#brGo')
      hb=await pg.evaluate("()=>{const G=__TD.G;G.paused=true;__TD.spawnE('golem',0);const e=G.en[G.en.length-1];return [e.maxHp,e.atk,e.def,G.hd,document.getElementById('hud').classList.contains('hd'),G.brief]}")
      chk(hb[3]==1 and hb[4] and not hb[5],f'{name} battle not hard {hb}')
      chk(abs(hb[0]-nb[0]*1.5)<1e-6 and abs(hb[1]-nb[1]*1.3)<1e-6 and abs(hb[2]-nb[2])<1e-6,f'{name} stats {nb} -> {hb}')
      await pg.evaluate("__TD.G.paused=false");
      for i in range(20):await pg.evaluate("__TD.update(.1)")
      await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/tdhard_{name}_c.png')
      # pause restart keeps hard
      await pg.evaluate("document.getElementById('bPause').click()");await pg.wait_for_timeout(200)
      await pg.evaluate("document.getElementById('pmRe').click()");await pg.wait_for_timeout(200)
      chk(await pg.evaluate("__TD.G.hd")==1,f'{name} restart lost hard')
      # live save resumes in hard
      await pg.evaluate("()=>{__TD.G.paused=false;for(let i=0;i<60;i++)__TD.update(.1);__TD.saveLive()}")
      await pg.reload();await pg.wait_for_timeout(1100)
      t=await pg.evaluate("document.getElementById('rsm').classList.contains('hide')?'':document.getElementById('rsm').textContent")
      chk('险境' in t,f'{name} live card {t[:60]!r}')
      if t:
        await tap('#rsGo');chk(await pg.evaluate("__TD.G&&__TD.G.hd")==1,f'{name} resume lost hard')
      # win: hard stars only
      sand0,cs0=await pg.evaluate("[__TD.SV.sand,JSON.stringify(__TD.SV.csg||{})]")
      await pg.evaluate("()=>{__TD.G.leak=0;__TD.G.life=__TD.G.st.life;__TD.end(true)}");await pg.wait_for_timeout(400)
      r=await pg.evaluate("[__TD.SV.hs[2],__TD.SV.stars[2],__TD.SV.sand,JSON.stringify(__TD.SV.csg||{}),document.querySelector('#res .rn').textContent,!!document.getElementById('rC'),__TD.hdRew(__TD.STAGES[2])]")
      chk(r[0]==3 and r[1]==3,f'{name} stars {r[:2]}');chk(r[2]-sand0==r[6]+3*150,f'{name} reward {r[2]-sand0} vs {r[6]+450}')
      chk(r[3]==cs0,f'{name} chapter rewards changed');chk('险境' in r[4],f'{name} result title {r[4]!r}')
      chk(r[5],f'{name} no 下一关 though 1-4 hard is open')
      await pg.screenshot(path=f'/tmp/tdhard_{name}_d.png')
      await tap('#rA');chk(await pg.evaluate("[__TD.G.st.id,__TD.G.hd]")==[3,1],f'{name} next stage not hard 1-4')
      # win 1-6 hard? next (2-1) is first of chapter and normal cleared -> next shown. Win 2-1 hard where 2-2 open.
      # win on a stage whose next hard stage is locked (normal 1-? not cleared): stage 8 (2-3) -> next 9 needs normal 2-4
      await pg.evaluate("()=>{const S=__TD.SV;S.hs[6]=1;S.hs[7]=1;__TD.startStage(8,1);__TD.G.leak=3;__TD.end(true)}");await pg.wait_for_timeout(300)
      r=await pg.evaluate("[__TD.SV.hs[8],!!document.getElementById('rC'),document.getElementById('rA').textContent]")
      chk(r[0]==1 and not r[1] and '再来' in r[2],f'{name} locked next {r}')
      await tap('#rA');chk(await pg.evaluate("[__TD.G.st.id,__TD.G.hd]")==[8,1],f'{name} retry not hard')
      # back to normal mode
      await pg.evaluate("__TD.home()");await pg.wait_for_timeout(200)
      await tap('[data-md="0"]')
      chk(await pg.evaluate("__TD.HM")==0 and await pg.evaluate("document.querySelectorAll('.stg.hd').length")==0 and await pg.evaluate("document.querySelectorAll('.csb').length")==9,f'{name} back to normal')
      await tap('[data-s="2"]');chk(await pg.evaluate("__TD.G&&__TD.G.hd")==0,f'{name} normal battle hard')
      # cannot start hard on a stage that isn't open even via API
      chk(await pg.evaluate("()=>{__TD.startStage(15,1);return __TD.G.hd}")==0,f'{name} hard on locked stage')
      chk(not errs,f'{name} pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
