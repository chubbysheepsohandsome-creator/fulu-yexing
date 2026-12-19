# Unit status card: tapping a deployed unit (on the map or its card) opens a card with live HP/shield, atk/def,
# block n/max or range, this battle's stats and skill progress; fully on screen on 3 phone sizes + tablet, never covers
# its unit, the HUD or the card rail; ✕ / skill / retreat >=44px, never overlapping; retreat needs a 2nd tap within 3 s;
# tapping the same unit closes it, it closes when the unit dies; ready skill casts from it. Real touch.
import asyncio,os
from playwright.async_api import async_playwright
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('tab',1024,768)]
GEO="""(()=>{const p=document.getElementById('upanel');if(p.classList.contains('hide'))return null;const P=p.getBoundingClientRect();
 const ov=(R)=>Math.max(0,Math.min(P.right,R.right)-Math.max(P.left,R.left))*Math.max(0,Math.min(P.bottom,R.bottom)-Math.max(P.top,R.top));
 let card=0,hud=0;document.querySelectorAll('.dc').forEach(d=>card+=ov(d.getBoundingClientRect()));document.querySelectorAll('#hud > *').forEach(d=>{const R=d.getBoundingClientRect();if(R.width&&R.height)hud+=ov(R)});
 const u=__TD.G.selU,[ax,ay]=__TD.uScreen(u),[ux,uy]=__TD.toClient(ax,ay),T=__TD.map.T*.4;const cu=ov({left:ux-T,right:ux+T,top:uy-T,bottom:uy+T});
 const bs=[...p.querySelectorAll('.ux,.uSk,.uRt')].map(b=>b.getBoundingClientRect());let bo=0;for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const A=bs[i],B=bs[j];bo+=Math.max(0,Math.min(A.right,B.right)-Math.max(A.left,B.left))*Math.max(0,Math.min(A.bottom,B.bottom)-Math.max(A.top,B.top))}
 const small=bs.filter(b=>Math.min(b.width,b.height)<43.5).length;const nm=p.querySelector('.uh b');
 return {sel:u.id,card:Math.round(card),hud:Math.round(hud),cu:Math.round(cu),bo:Math.round(bo),small,clip:nm.scrollWidth>nm.clientWidth+1,
   in:P.left>=-1&&P.top>=-1&&P.right<=innerWidth+1&&P.bottom<=innerHeight+1,hp:p.querySelector('.hb span').textContent,low:p.querySelector('.hb i').classList.contains('low'),a3:p.querySelector('.ua3').textContent,ub:p.querySelector('.ub').textContent}})()"""
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
      pos=await pg.evaluate("""(()=>{const S=__TD.SV;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:1,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];S.auto=false;__TD.startStage(3);const G=__TD.G;G.paused=true;G.dp=99;
        let a=null,g=null;for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){if(!a&&__TD.canPlace('yan',c,r)&&c>1)a=[c,r];if(!g&&__TD.canPlace('shuo',c,r)&&c>2)g=[c,r]}
        __TD.deploy('yan',a[0],a[1]);__TD.deploy('shuo',g[0],g[1]);G.units.forEach(u=>u.uw=0);return {a:__TD.tileCenter(a[0],a[1]),g:__TD.tileCenter(g[0],g[1])}})()""")
      await pg.wait_for_timeout(600)
      tap=lambda x,y: pg.touchscreen.tap(x,y)
      cardc=lambda id: pg.evaluate(f"(()=>{{const R=document.querySelector('.dc[data-id={id}]').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]}})()")
      btn=lambda sel: pg.evaluate(f"(()=>{{const R=document.querySelector('#upanel {sel}').getBoundingClientRect();return [R.left+R.width/2,R.top+R.height/2]}})()")
      res={}
      # 1 map tap on the sword opens the card
      await tap(*pos['g']);await pg.wait_for_timeout(450);g1=await pg.evaluate(GEO)
      await pg.screenshot(path=f'/tmp/tdunit_{name}_map.png')
      res['map']=bool(g1) and g1['sel']=='shuo' and g1['in'] and g1['card']==0 and g1['hud']==0 and g1['cu']==0 and g1['bo']==0 and g1['small']==0 and not g1['clip'] and '/ ' in g1['a3'] and '本局' in g1['ub']
      # 2 live HP + low colour
      await pg.evaluate("(()=>{const u=__TD.G.selU;u.hp=Math.round(u.maxHp*.3);u.shield=50})()");await pg.wait_for_timeout(500);g2=await pg.evaluate(GEO)
      want=await pg.evaluate("(()=>{const u=__TD.G.selU;return Math.ceil(u.hp)+' / '+Math.round(u.maxHp)})()")
      res['live']=bool(g2) and g2['hp'].startswith(want) and '🛡' in g2['hp'] and g2['low']
      # 3 tap same unit closes
      await tap(*pos['g']);await pg.wait_for_timeout(300);res['close']=await pg.evaluate("document.getElementById('upanel').classList.contains('hide')&&!__TD.G.selU")
      # 4 card tap on the caster opens it beside/away from the rail
      c=await cardc('yan');await tap(*c);await pg.wait_for_timeout(450);g4=await pg.evaluate(GEO)
      await pg.screenshot(path=f'/tmp/tdunit_{name}_card.png')
      res['card']=bool(g4) and g4['sel']=='yan' and g4['in'] and g4['card']==0 and g4['hud']==0 and g4['cu']==0 and g4['small']==0 and '格' in g4['a3']
      # 5 retreat needs confirmation; confirmation expires
      dp0=await pg.evaluate("__TD.G.dp");r=await btn('.uRt');await tap(*r);await pg.wait_for_timeout(200)
      st=await pg.evaluate("[__TD.G.units.some(u=>u.id==='yan'),document.querySelector('#upanel .uRt').classList.contains('cf'),document.querySelector('#upanel .uRt').textContent]")
      await pg.screenshot(path=f'/tmp/tdunit_{name}_confirm.png')
      await pg.wait_for_timeout(3400);exp=await pg.evaluate("!document.querySelector('#upanel .uRt').classList.contains('cf')&&__TD.G.units.some(u=>u.id==='yan')")
      await tap(*r);await pg.wait_for_timeout(200);await tap(*r);await pg.wait_for_timeout(250)
      st2=await pg.evaluate(f"[__TD.G.units.some(u=>u.id==='yan'),__TD.G.dp-{dp0},document.getElementById('upanel').classList.contains('hide')]")
      res['retreat']=st[0] and st[1] and '确认' in st[2] and exp and (not st2[0]) and st2[1]==int(__import__('math').floor(await pg.evaluate("__TD.HC.yan.cost")/2)) and st2[2]
      # 6 ready skill casts from the card (opened via the map, since a ready card casts directly)
      await pg.evaluate("(()=>{const u=__TD.G.units.find(u=>u.id==='shuo');u.sp=u.spMax})()");await tap(*pos['g']);await pg.wait_for_timeout(450)
      rdy=await pg.evaluate("document.querySelector('#upanel .uSk').classList.contains('rdy')");await pg.screenshot(path=f'/tmp/tdunit_{name}_ready.png')
      s=await btn('.uSk');await tap(*s);await pg.wait_for_timeout(200)
      st3=await pg.evaluate("[__TD.G.units.find(u=>u.id==='shuo').sp,document.getElementById('upanel').classList.contains('hide')]")
      res['skill']=rdy and st3[0]==0 and st3[1]
      # 7 ✕ closes; dying unit closes the card
      await tap(*pos['g']);await pg.wait_for_timeout(350);x=await btn('.ux');await tap(*x);await pg.wait_for_timeout(200)
      cx=await pg.evaluate("document.getElementById('upanel').classList.contains('hide')")
      await tap(*pos['g']);await pg.wait_for_timeout(350);await pg.evaluate("(()=>{const u=__TD.G.units.find(u=>u.id==='shuo');__TD.dmgU(u,1e9)})()");await pg.wait_for_timeout(450)
      res['x_die']=cx and await pg.evaluate("document.getElementById('upanel').classList.contains('hide')&&!__TD.G.selU")
      good=all(res.values()) and not errs
      fails+=0 if good else 1
      print(name,'OK' if good else 'FAIL',res,g1,g4,errs[:3])
      await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
