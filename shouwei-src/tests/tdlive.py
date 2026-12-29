# Battle resume: while a battle runs its state is saved every 2 s, on pause and when the page is hidden/closed. Reloading
# the page (iOS killing a background tab) shows a "继续上次的战斗？" card fully on screen on 3 phone sizes + tablet, text not
# clipped, buttons >=44px never overlapping; 继续战斗 by touch restores the same stage, time, ❤, 符力, kills, units (HP, skill
# charge, tile) and enemies (HP, position, who blocks whom) and stops at the pause menu; 继续战斗 there runs on and the
# battle can still finish, which clears the save. 放弃这局 clears it. The tutorial, the briefing card, a quit battle,
# a finished battle, a save older than 24 h or one with units not in the squad never ask. Real touch.
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]
SETUP="""((sid)=>{const S=__TD.SV;S.tut=1;for(let i=0;i<18;i++)S.stars[i]=S.stars[i]||1;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:20,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];S.auto=true;S.spd=1;
 localStorage.setItem('fltd_save',JSON.stringify(S));__TD.startStage(sid);const G=__TD.G;G.dp=99;let n=0;
 for(const id of ['shan','shuo','yan','ling']){let best=null,bd=1e9;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++)if(__TD.canPlace(id,c,r)){const d=G.dist[r][c];const v=d<1e8?d:50+c;if(v<bd&&v>2){bd=v;best=[c,r]}}if(best){__TD.deploy(id,best[0],best[1]);n++}}return n})"""
STATE="""(()=>{const G=__TD.G;if(!G)return null;return {sid:G.st.id,t:G.t,dp:G.dp,life:G.life,killed:G.killed,leak:G.leak,paused:G.paused,
 u:G.units.map(u=>[u.id,u.c,u.r,Math.round(u.hp),Math.round(u.sp*10)]),e:G.en.map(e=>[e.type,+e.x.toFixed(3),+e.y.toFixed(3),Math.round(e.hp),e.blk?G.units.indexOf(e.blk):-1]),
 q:G.q.map(w=>[w.left,+w.next.toFixed(3)])}})()"""
GEOM="""(()=>{const m=document.getElementById('rsm');if(m.classList.contains('hide'))return null;const c=m.querySelector('.bc').getBoundingClientRect();
 const bs=[...m.querySelectorAll('.btn')].map(b=>b.getBoundingClientRect());let bo=0;for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const A=bs[i],B=bs[j];bo+=Math.max(0,Math.min(A.right,B.right)-Math.max(A.left,B.left))*Math.max(0,Math.min(A.bottom,B.bottom)-Math.max(A.top,B.top))}
 const clip=[...m.querySelectorAll('h2,.bf span,.btn,p,.sq em')].filter(e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+2).length;
 const top=document.elementFromPoint(bs[0].left+bs[0].width/2,bs[0].top+bs[0].height/2);
 return {txt:m.textContent,in:c.left>=-1&&c.top>=-1&&c.right<=innerWidth+1&&c.bottom<=innerHeight+1,inner:m.querySelector('.bc').scrollHeight<=m.querySelector('.bc').clientHeight+1,bo,small:bs.filter(b=>Math.min(b.width,b.height)<43.5).length,clip,btop:!!top&&top.id==='rsGo',imgs:m.querySelectorAll('.sq img').length}})()"""
def close(a,b):
  if a is None or b is None:return False
  for k in ['sid','life','killed','leak']:
    if a[k]!=b[k]:return False
  if abs(a['t']-b['t'])>1e-6 or abs(a['dp']-b['dp'])>1e-6:return False
  return a['u']==b['u'] and a['e']==b['e'] and a['q']==b['q']
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2)
      pg=await ctx.new_page()
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      url=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
      await pg.goto(url);await pg.wait_for_timeout(1000)
      res={}
      res['fresh']=await pg.evaluate("document.getElementById('rsm').classList.contains('hide')&&!localStorage.getItem('fltd_live')")
      # 1 run a real battle; periodic save appears
      n=await pg.evaluate(SETUP+"(9)")
      await pg.evaluate("for(let i=0;i<300;i++)__TD.update(.05)")  # 15 s of battle, enemies on the field
      await pg.wait_for_timeout(2600)
      sv=await pg.evaluate("JSON.parse(localStorage.getItem('fltd_live')||'null')")
      res['periodic']=n>=3 and bool(sv) and sv['sid']==9 and len(sv['u'])==n and len(sv['e'])>0
      # make sure at least one enemy is blocked for the link test
      await pg.evaluate("""(()=>{const G=__TD.G;for(let i=0;i<400&&!G.en.some(e=>e.blk);i++){__TD.update(.05);
       // strong ranged units may kill everything before it reaches a blocker: walk one living enemy up to a blocker
       if(i===200&&!G.en.some(e=>e.blk)){const u=G.units.find(x=>x.cls.block),e=G.en.find(x=>!x.dead&&!x.T.fly)||(__TD.spawnE('golem',0),G.en[G.en.length-1]);if(u&&e)for(const [dc,dr] of [[1,0],[-1,0],[0,1],[0,-1]]){const c=u.c+dc,r=u.r+dr;if(G.dist[r]&&G.dist[r][c]===G.dist[u.r][u.c]+1){e.x=c+.5;e.y=r+.5;e.c=c;e.r=r;e.tgt=[u.c,u.r];e.hp=e.maxHp=1e6;break}}}}})()""")
      await pg.evaluate("__TD.G.paused=true")
      before=await pg.evaluate(STATE)
      hadBlk=any(e[4]>=0 for e in before['e'])
      # 2 reload (page killed in the background): pagehide saves, card asks
      await pg.reload();await pg.wait_for_timeout(1100)
      g=await pg.evaluate(GEOM)
      await pg.screenshot(path=f'/tmp/tdlive_{name}_ask.png')
      res['ask']=bool(g) and '继续上次的战斗' in g['txt'] and '2-4' in g['txt'] and g['in'] and g['inner'] and g['bo']==0 and g['small']==0 and g['clip']==0 and g['btop'] and g['imgs']==n
      res['homeNoG']=await pg.evaluate("!__TD.G")
      # 3 tap 继续战斗 -> exact state, paused at the pause menu
      r=await pg.evaluate("(()=>{const R=document.getElementById('rsGo').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
      await pg.touchscreen.tap(*r);await pg.wait_for_timeout(500)
      after=await pg.evaluate(STATE)
      ui=await pg.evaluate("[document.getElementById('rsm').classList.contains('hide'),!document.getElementById('pm').classList.contains('hide'),!document.getElementById('hud').classList.contains('hide'),document.querySelector('#pm h2').textContent,document.querySelectorAll('#bar .dc').length]")
      await pg.screenshot(path=f'/tmp/tdlive_{name}_pm.png')
      res['restore']=close(before,after) and after['paused'] and ui[0] and ui[1] and ui[2] and '已恢复 2-4' in ui[3] and ui[4]==6
      res['blk']=hadBlk
      # deployed cards are not deployable again (unit on the field), card for a free hero is
      bar=await pg.evaluate("[...document.querySelectorAll('#bar .dc')].map(e=>[e.dataset.id,e.classList.contains('no')])")
      dep=[x[0] for x in after['u']]
      res['bar']=all(no for i,no in bar if i in dep)
      # 4 continue from the pause menu: battle runs, enemies move, then finishes and clears the save
      r=await pg.evaluate("(()=>{const R=document.getElementById('pmGo').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
      await pg.touchscreen.tap(*r);await pg.wait_for_timeout(1200)
      run=await pg.evaluate(STATE)
      res['h2']=await pg.evaluate("document.querySelector('#pm h2').textContent==='暂停'")
      res['runs']=(not run['paused']) and run['t']>after['t']+.5
      await pg.screenshot(path=f'/tmp/tdlive_{name}_run.png')
      await pg.evaluate("(()=>{const G=__TD.G;for(let i=0;i<20000&&!G.over;i++)__TD.update(.05)})()")
      await pg.wait_for_timeout(300)
      fin=await pg.evaluate("[__TD.G.over,!document.getElementById('res').classList.contains('hide'),localStorage.getItem('fltd_live')]")
      res['finish']=fin[0] and fin[1] and fin[2] is None
      await pg.reload();await pg.wait_for_timeout(900)
      res['noAskAfterEnd']=await pg.evaluate("document.getElementById('rsm').classList.contains('hide')")
      # 5 abandon
      await pg.evaluate(SETUP+"(3)");await pg.evaluate("for(let i=0;i<200;i++)__TD.update(.05)");await pg.wait_for_timeout(2300)
      await pg.reload();await pg.wait_for_timeout(1000)
      r=await pg.evaluate("(()=>{const R=document.getElementById('rsNo').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]})()")
      await pg.touchscreen.tap(*r);await pg.wait_for_timeout(400)
      ab=await pg.evaluate("[document.getElementById('rsm').classList.contains('hide'),!__TD.G,localStorage.getItem('fltd_live'),!document.getElementById('home').classList.contains('hide')]")
      await pg.reload();await pg.wait_for_timeout(900)
      res['abandon']=ab[0] and ab[1] and ab[2] is None and ab[3] and await pg.evaluate("document.getElementById('rsm').classList.contains('hide')")
      # 6 quit from the pause menu clears it
      await pg.evaluate(SETUP+"(2)");await pg.evaluate("for(let i=0;i<200;i++)__TD.update(.05)");await pg.wait_for_timeout(2300)
      await pg.evaluate("document.getElementById('bPause').click()");await pg.wait_for_timeout(200)
      saved=await pg.evaluate("!!localStorage.getItem('fltd_live')")
      await pg.evaluate("document.getElementById('pmQuit').click()");await pg.wait_for_timeout(200)
      await pg.reload();await pg.wait_for_timeout(900)
      res['quit']=saved and await pg.evaluate("document.getElementById('rsm').classList.contains('hide')&&!localStorage.getItem('fltd_live')")
      # 7 briefing card and tutorial never save
      await pg.evaluate("document.querySelector('.stg[data-s=\"4\"]').click()");await pg.wait_for_timeout(2500)
      br=await pg.evaluate("[!document.getElementById('brf').classList.contains('hide'),localStorage.getItem('fltd_live')]")
      await pg.reload();await pg.wait_for_timeout(900)
      res['brief']=br[0] and br[1] is None and await pg.evaluate("document.getElementById('rsm').classList.contains('hide')")
      await pg.evaluate("localStorage.setItem('fltd_save','{}')");await pg.reload();await pg.wait_for_timeout(900)
      await pg.evaluate("document.querySelector('.stg[data-s=\"0\"]').click()");await pg.wait_for_timeout(400)
      tu=await pg.evaluate("!!__TD.tut")
      await pg.evaluate("__TD.G.t=5;for(let i=0;i<60;i++)__TD.update(.05)");await pg.wait_for_timeout(2400)
      await pg.reload();await pg.wait_for_timeout(900)
      res['tut']=tu and await pg.evaluate("document.getElementById('rsm').classList.contains('hide')&&!localStorage.getItem('fltd_live')")
      # 8 stale (>24 h) or squad-mismatch saves are dropped without asking
      await pg.evaluate(SETUP+"(1)");await pg.evaluate("for(let i=0;i<200;i++)__TD.update(.05)")
      await pg.evaluate("(()=>{const s=__TD.liveSnap();s.at=Date.now()-25*3600e3;__TD.G.over=true;localStorage.setItem('fltd_live',JSON.stringify(s))})()")
      await pg.reload();await pg.wait_for_timeout(900)
      st1=await pg.evaluate("[document.getElementById('rsm').classList.contains('hide'),localStorage.getItem('fltd_live')]")
      await pg.evaluate(SETUP+"(1)");await pg.evaluate("for(let i=0;i<200;i++)__TD.update(.05)")
      await pg.evaluate("(()=>{const s=__TD.liveSnap();__TD.G.over=true;localStorage.setItem('fltd_live',JSON.stringify(s));const S=JSON.parse(localStorage.getItem('fltd_save'));S.squad=S.squad.filter(i=>i!=='shan');localStorage.setItem('fltd_save',JSON.stringify(S))})()")
      await pg.reload();await pg.wait_for_timeout(900)
      st2=await pg.evaluate("[document.getElementById('rsm').classList.contains('hide'),localStorage.getItem('fltd_live')]")
      res['stale']=st1[0] and st1[1] is None and st2[0] and st2[1] is None
      res['noerr']=not errs
      bad=[k for k,v in res.items() if not v];fails+=len(bad)
      print(name,'OK' if not bad else 'FAIL '+','.join(bad),errs[:2])
      await ctx.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
