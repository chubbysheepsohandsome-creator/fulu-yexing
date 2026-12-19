# Mis-deploy undo: for UNDO_S real seconds after deploying (paused time does not count), while the unit has not attacked,
# been hit, blocked or healed, its status card shows a blue "↶ 撤回" button (>=44px, on screen, not overlapping the
# other buttons) that removes it with ONE tap, refunds the full cost and starts no redeploy cooldown; a light-blue ring
# drains around the unit on the map; once the window ends or the unit engages, the button is the normal 2-tap retreat
# with half refund + cooldown; a one-time toast explains it and is saved. Real touch on 3 phone sizes + tablet.
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]
SPY="""(()=>{if(window.__spy)return;window.__spy={n:0};const P=CanvasRenderingContext2D.prototype,o=P.stroke;P.stroke=function(){if(this.canvas.id==='cv'||this.canvas===document.querySelector('canvas'))if(String(this.strokeStyle).replace(/\\s/g,'')==='rgba(143,211,255,0.9)')window.__spy.n++;return o.apply(this,arguments)}})()"""
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
      await pg.evaluate(SPY)
      tap=lambda x,y: pg.touchscreen.tap(x,y)
      btn=lambda sel: pg.evaluate(f"(()=>{{const R=document.querySelector('#upanel {sel}').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]}})()")
      res={}
      setup="""((tip)=>{const S=__TD.SV;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:1,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];S.auto=false;S.udTip=tip?0:1;__TD.startStage(3);const G=__TD.G;G.paused=true;G.dp=60;
        let a=null,g=null;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(!a&&__TD.canPlace('yan',c,r)&&c>1)a=[c,r];if(!g&&__TD.canPlace('shuo',c,r)&&c>2)g=[c,r]}return {a,g,ta:__TD.tileCenter(a[0],a[1]),tg:__TD.tileCenter(g[0],g[1])}})"""
      pos=await pg.evaluate(setup+"(true)")
      # 1 one-time toast on the first deploy, saved
      await pg.evaluate(f"__TD.deploy('shuo',{pos['g'][0]},{pos['g'][1]})");await pg.wait_for_timeout(250)
      t1=await pg.evaluate("[document.getElementById('toast').textContent,document.getElementById('toast').classList.contains('on'),JSON.parse(localStorage.getItem('fltd_save')).udTip]")
      res['tip']='撤回' in t1[0] and t1[1] and t1[2]==1
      await pg.screenshot(path=f'/tmp/tdundo_{name}_tip.png')
      # 2 ring drawn on the map for an undoable unit
      await pg.evaluate("window.__spy.n=0;__TD.G.paused=false");await pg.wait_for_timeout(400);await pg.evaluate("__TD.G.paused=true")
      res['ring']=await pg.evaluate("window.__spy.n")>0
      # 3 tap the unit: card shows the blue undo button, geometry ok
      dp0=await pg.evaluate("__TD.G.dp")
      await tap(*pos['tg']);await pg.wait_for_timeout(450)
      g=await pg.evaluate("""(()=>{const p=document.getElementById('upanel');if(p.classList.contains('hide'))return null;const P=p.getBoundingClientRect(),rt=p.querySelector('.uRt');
        const bs=[...p.querySelectorAll('.ux,.uSk,.uRt')].map(b=>b.getBoundingClientRect());let bo=0;for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const A=bs[i],B=bs[j];bo+=Math.max(0,Math.min(A.right,B.right)-Math.max(A.left,B.left))*Math.max(0,Math.min(A.bottom,B.bottom)-Math.max(A.top,B.top))}
        const R=rt.getBoundingClientRect();return {ud:rt.classList.contains('ud'),txt:rt.textContent,bo,small:bs.filter(b=>Math.min(b.width,b.height)<43.5).length,clip:rt.scrollWidth>rt.clientWidth+1,in:P.left>=-1&&P.top>=-1&&P.right<=innerWidth+1&&P.bottom<=innerHeight+1&&R.bottom<=innerHeight+1}})()""")
      await pg.screenshot(path=f'/tmp/tdundo_{name}_card.png')
      res['card']=bool(g) and g['ud'] and '撤回' in g['txt'] and '全额' in g['txt'] and g['bo']==0 and g['small']==0 and g['in'] and not g['clip']
      # 4 paused time does not count
      u0=await pg.evaluate("__TD.G.units.find(u=>u.id==='shuo').uw");await pg.wait_for_timeout(900)
      u1=await pg.evaluate("__TD.G.units.find(u=>u.id==='shuo').uw");res['pause']=abs(u0-u1)<1e-9 and u0>4.5
      # 5 one tap undoes: full refund, no cooldown, card usable again
      r=await btn('.uRt');await tap(*r);await pg.wait_for_timeout(300)
      st=await pg.evaluate(f"[__TD.G.units.some(u=>u.id==='shuo'),__TD.G.dp-{dp0},__TD.G.cd.shuo||0,document.getElementById('upanel').classList.contains('hide'),document.querySelector('.dc[data-id=shuo]').classList.contains('no'),__TD.HC.shuo.cost,__TD.G.blkDep]")
      res['undo']=(not st[0]) and abs(st[1]-st[5])<0.01 and st[2]==0 and st[3] and (not st[4]) and st[6]==0
      # 6 second deploy: no toast again; window drains in real time while running
      await pg.evaluate("document.getElementById('toast').classList.remove('on')")
      await pg.evaluate(f"__TD.deploy('shuo',{pos['g'][0]},{pos['g'][1]})");await pg.wait_for_timeout(200)
      res['tip1']=not await pg.evaluate("document.getElementById('toast').classList.contains('on')")
      await pg.evaluate("__TD.G.paused=false");await pg.wait_for_timeout(1500);await pg.evaluate("__TD.G.paused=true")
      uw=await pg.evaluate("__TD.G.units.find(u=>u.id==='shuo').uw");S=await pg.evaluate("__TD.UNDO_S")
      res['drain']=S-2.3<uw<S-0.9
      # 7 window expires -> normal two-tap retreat, half refund + cooldown; ring gone
      await pg.evaluate("__TD.G.units.find(u=>u.id==='shuo').uw=.2;__TD.G.paused=false");await pg.wait_for_timeout(600);await pg.evaluate("__TD.G.paused=true")
      await pg.evaluate("window.__spy.n=0;__TD.G.paused=false");await pg.wait_for_timeout(300);await pg.evaluate("__TD.G.paused=true")
      nring=await pg.evaluate("window.__spy.n")
      await tap(*pos['tg']);await pg.wait_for_timeout(450)
      e1=await pg.evaluate("(()=>{const rt=document.querySelector('#upanel .uRt');return [document.getElementById('upanel').classList.contains('hide'),rt&&rt.classList.contains('ud'),rt&&rt.textContent]})()")
      dp1=await pg.evaluate("__TD.G.dp");r=await btn('.uRt');await tap(*r);await pg.wait_for_timeout(200)
      still=await pg.evaluate("__TD.G.units.some(u=>u.id==='shuo')");await tap(*r);await pg.wait_for_timeout(250)
      st2=await pg.evaluate(f"[__TD.G.units.some(u=>u.id==='shuo'),__TD.G.dp-{dp1},__TD.G.cd.shuo||0]")
      half=await pg.evaluate("Math.floor(__TD.HC.shuo.cost/2)")
      res['expire']=nring==0 and (not e1[0]) and (not e1[1]) and '撤退' in e1[2] and still and (not st2[0]) and abs(st2[1]-half)<0.01 and st2[2]>20
      # 8 engaged unit (hit) cannot be undone
      await pg.evaluate(f"__TD.deploy('yan',{pos['a'][0]},{pos['a'][1]})")
      c0=await pg.evaluate("__TD.canUndo(__TD.G.units.find(u=>u.id==='yan'))")
      await pg.evaluate("(()=>{const u=__TD.G.units.find(u=>u.id==='yan');__TD.dmgU(u,1,null)})()")
      await tap(*pos['ta']);await pg.wait_for_timeout(450)
      e2=await pg.evaluate("[__TD.canUndo(__TD.G.units.find(u=>u.id==='yan')),document.querySelector('#upanel .uRt').classList.contains('ud'),__TD.undoU(__TD.G.units.find(u=>u.id==='yan')),__TD.G.units.some(u=>u.id==='yan')]")
      res['engaged']=c0 and (not e2[0]) and (not e2[1]) and (not e2[2]) and e2[3]
      res['noerr']=not errs
      bad=[k for k,v in res.items() if not v];fails+=len(bad)
      print(name,'OK' if not bad else 'FAIL '+','.join(bad),errs[:2])
      await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
