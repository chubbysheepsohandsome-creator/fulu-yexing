# Map variety: chapters 2 and 3 use their own layouts. Every stage map is 6x12, every entrance reaches an exit, every
# ground tile is reachable, entrances/exits sit on the left/right edge, each map has >= 7 useful high-ground tiles (>= 4
# route tiles within 2.2); the 6 stages of chapter 2 and of chapter 3 each use 6 different layouts and the game has >= 12
# layouts in all; boss stages keep one layout. Old "上次布阵" records of stages whose map changed are dropped once (others
# kept, mapv saved); a live battle save from an old map is not offered, a fresh one is. On 3 phone sizes + tablet every
# changed stage fits on screen, never under the HUD or the card rail, ground enemies stay on walkable tiles, a bot with
# recommended levels deploys by the 荐 scores and wins without losing more than 3 ❤. RESULT 0 failures.
import asyncio,os,json
from playwright.async_api import async_playwright
SRC=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('rot',390,844),('tab',1024,768)]
CHANGED=[8,9,10,12,13,14,15,16]
fails=[]
def chk(ok,msg):
  if not ok: fails.append(msg);print('FAIL',msg)
STATIC="""(()=>{const S=__TD.STAGES,out=[];for(const st of S){const m=st.map,R=m.length,C=m[0].length;const o={n:st.n,R,C,rect:m.every(r=>r.length===C),edge:true};
 for(let r=0;r<R;r++)for(let c=0;c<C;c++){const ch=m[r][c];if((ch==='E'||ch==='S')&&c!==0&&c!==C-1)o.edge=false}
 out.push(o)}return out})()"""
FLOW="""((sid)=>{__TD.SV.tut=1;__TD.startStage(sid);const G=__TD.G,m=G.map,R=m.length,C=m[0].length;let un=0,sp=0,spOk=0;const route={};
 for(let r=0;r<R;r++)for(let c=0;c<C;c++){const ch=m[r][c];if(ch==='.'&&!(G.dist[r][c]<1e8))un++;if(ch==='E'){sp++;if(G.dist[r][c]<1e8)spOk++}}
 for(const s of G.spawns)for(const [c,r] of __TD.routeOf(s))route[c+','+r]=1;
 let hi=0;for(let r=0;r<R;r++)for(let c=0;c<C;c++)if(m[r][c]==='#'){let n=0;for(const k in route){const i=k.indexOf(',');if(Math.hypot(+k.slice(0,i)-c,+k.slice(i+1)-r)<=2.2)n++}if(n>=4)hi++}
 return {un,sp,spOk,hi,key:m.join('/'),boss:!!G.st.boss,ch:G.st.ch}})"""
BOT="""((sid)=>{const TD=__TD,S=TD.SV;S.tut=1;S.auto=true;const sq=['shuo','shan','xiuning','yan','ling','qing','jinyuan','xuan'];const L=[3,8,14][Math.floor(sid/6)]+sid%6;
 for(const id of sq)S.owned[id]={lv:L,pot:1};S.squad=sq.slice();let s=7;const o=Math.random;Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647};
 TD.startStage(sid);const G=TD.G,ord=sq.slice().sort((a,b)=>TD.CLS[TD.HC[b].cls].ground-TD.CLS[TD.HC[a].cls].ground);let t=0,off=0;
 while(!G.over&&t<600){for(const id of ord){const h=TD.HC[id];if(G.units.find(u=>u.id===id)||(G.cd[id]||0)>0||G.dp<h.cost)continue;if(TD.CLS[h.cls].heal&&!G.units.some(u=>u.cls.ground))continue;
   const rc=TD.recTiles(id);let best=null,bs=0;for(const [c,r,v] of rc.all)if(v>bs){bs=v;best=[c,r]}if(best)TD.deploy(id,best[0],best[1]);break}
  TD.update(.05);t+=.05;for(const e of G.en){if(e.dead||e.T.fly)continue;const ch=G.map[Math.floor(e.y)]&&G.map[Math.floor(e.y)][Math.floor(e.x)];if(!(ch==='.'||ch==='E'||ch==='S'))off++}}
 while(G.fin&&t<620){TD.update(.05);t+=.05}
 Math.random=o;return {win:G.life>0&&G.over,life:G.life,max:G.st.life,off}})"""
GEO="""(()=>{const M=__TD.map,G=__TD.G,C=G.map[0].length,R=G.map.length;const P=[__TD.toClient(M.OX,M.OY),__TD.toClient(M.OX+M.T*C,M.OY+M.T*R)],mp={l:Math.min(P[0][0],P[1][0]),t:Math.min(P[0][1],P[1][1]),r:Math.max(P[0][0],P[1][0]),b:Math.max(P[0][1],P[1][1])};
 const ov=(A,B)=>Math.max(0,Math.min(A.r,B.right)-Math.max(A.l,B.left))*Math.max(0,Math.min(A.b,B.bottom)-Math.max(A.t,B.top));
 let hud=0,rail=0;document.querySelectorAll('#hud > *').forEach(d=>{const R0=d.getBoundingClientRect();if(R0.width&&R0.height)hud+=ov(mp,R0)});document.querySelectorAll('.dc').forEach(d=>rail+=ov(mp,d.getBoundingClientRect()));
 return {in:mp.l>=-1&&mp.t>=-1&&mp.r<=innerWidth+1&&mp.b<=innerHeight+1,hud:Math.round(hud),rail:Math.round(rail),T:M.T}})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    # ---- static + flow + migration + live save (one context)
    ctx=await b.new_context(viewport={'width':844,'height':390},device_scale_factor=1,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(SRC);await pg.wait_for_timeout(900)
    st=await pg.evaluate(STATIC)
    chk(len(st)==18,f'18 stages {len(st)}')
    for o in st: chk(o['R']==6 and o['C']==12 and o['rect'] and o['edge'],f'stage {o["n"]} is 6x12 with E/S on the left/right edge {o}')
    F=[]
    for sid in range(18):
      f=await pg.evaluate(FLOW,sid);F.append(f)
      chk(f['un']==0 and f['sp']>=1 and f['sp']==f['spOk'],f'stage {sid}: all entrances reach an exit, no unreachable ground {f}')
      chk(f['hi']>=7,f'stage {sid}: >=7 useful high-ground tiles {f["hi"]}')
    for ch in (1,2):
      ks=[F[i]['key'] for i in range(ch*6,ch*6+6)]
      chk(len(set(ks))==6,f'chapter {ch+1}: 6 different layouts ({len(set(ks))})')
    chk(len(set(f['key'] for f in F))>=12,f'>=12 layouts in all ({len(set(f["key"] for f in F))})')
    chk(len(set(F[i]['key'] for i in (5,11,17)))==1,'boss stages keep one layout')
    await pg.evaluate("document.getElementById('res').classList.add('hide')")
    # migration of old layout records
    await pg.evaluate("""(()=>{localStorage.removeItem('fltd_live');const S=JSON.parse(localStorage.getItem('fltd_save')||'{}');delete S.mapv;S.lay={2:{yan:[3,2,0]},8:{yan:[3,2,0]},13:{shuo:[1,1,0]},17:{yan:[1,2,0]}};S.tut=1;localStorage.setItem('fltd_save',JSON.stringify(S))})()""")
    await pg.reload();await pg.wait_for_timeout(900)
    lay=await pg.evaluate("[Object.keys(__TD.SV.lay||{}).sort(),__TD.SV.mapv]")
    chk(lay[0]==['17','2'] and lay[1]==2,f'old records of changed stages dropped, others kept {lay}')
    await pg.evaluate("""(()=>{const S=__TD.SV;S.lay[8]={yan:[3,2,0]};localStorage.setItem('fltd_save',JSON.stringify(S))})()""")
    await pg.reload();await pg.wait_for_timeout(900)
    lay2=await pg.evaluate("Object.keys(__TD.SV.lay||{}).sort()")
    chk('8' in lay2,f'new records survive later reloads {lay2}')
    # live save from an old map is not offered
    await pg.evaluate("""(()=>{const S=__TD.SV;for(let i=0;i<18;i++)S.stars[i]=S.stars[i]||1;for(const id of ['shuo','shan','yan','ling','qing','jinyuan'])S.owned[id]=S.owned[id]||{lv:20,pot:0};S.squad=['shuo','shan','yan','ling','qing','jinyuan'];localStorage.setItem('fltd_save',JSON.stringify(S));
      __TD.startStage(9);const G=__TD.G;G.dp=99;G.t=20;__TD.update(.05);__TD.saveLive()})()""")
    sv=await pg.evaluate("JSON.parse(localStorage.getItem('fltd_live')||'null')")
    chk(sv and sv.get('mk')==F[9]['key'].replace('/',''),f'live save stores the map key {sv and sv.get("mk")}')
    good=json.dumps(sv)
    await pg.evaluate("(()=>{__TD.G.over=true})()")
    bad=dict(sv);bad['mk']='old'
    await pg.evaluate("s=>localStorage.setItem('fltd_live',s)",json.dumps(bad));await pg.reload();await pg.wait_for_timeout(1000)
    chk(await pg.evaluate("document.getElementById('rsm').classList.contains('hide')"),'a live save from another map is not offered')
    nomk=dict(sv);del nomk['mk']
    await pg.evaluate("s=>localStorage.setItem('fltd_live',s)",json.dumps(nomk));await pg.reload();await pg.wait_for_timeout(1000)
    chk(await pg.evaluate("document.getElementById('rsm').classList.contains('hide')"),'a live save without a map key (older version) is not offered')
    await pg.evaluate("s=>{const o=JSON.parse(s);o.at=Date.now();localStorage.setItem('fltd_live',JSON.stringify(o))}",good);await pg.reload();await pg.wait_for_timeout(1000)
    chk(not await pg.evaluate("document.getElementById('rsm').classList.contains('hide')"),'a live save from the current map is offered')
    await pg.evaluate("localStorage.removeItem('fltd_live')")
    # bots win every changed stage
    for sid in CHANGED:
      r=await pg.evaluate(BOT,sid)
      chk(r['win'] and r['max']-r['life']<=3 and r['off']==0,f'stage {sid}: bot wins with <=3 ❤ lost, ground enemies stay on the road {r}')
    chk(not errs,f'no pageerror {errs[:2]}')
    await ctx.close()
    # ---- phone sizes
    for name,w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(SRC);await pg.wait_for_timeout(900)
      for sid in CHANGED:
        await pg.evaluate("""(sid=>{const S=__TD.SV;S.tut=1;const sq=['shuo','shan','xiuning','yan','ling','qing','jinyuan','xuan'];for(const id of sq)S.owned[id]={lv:20,pot:1};S.squad=sq;localStorage.removeItem('fltd_live');document.getElementById('res').classList.add('hide');__TD.startStage(sid);const G=__TD.G;G.dp=99;
          for(const id of sq){const rc=__TD.recTiles(id);let best=null,bs=0;for(const [c,r,v] of rc.all)if(v>bs){bs=v;best=[c,r]}if(best)__TD.deploy(id,best[0],best[1])}G.speed=3})""",sid)
        await pg.wait_for_timeout(1800)
        g=await pg.evaluate(GEO)
        chk(g['in'] and g['hud']==0 and g['rail']==0 and g['T']>=24,f'{name} stage {sid}: map on screen, off HUD and rail {g}')
        if sid in (8,9,10,12,13,14) and name in ('se','rot','tab'):
          await pg.screenshot(path=f'/tmp/tdmap_{name}_{sid}.png')
      chk(not errs,f'{name}: no pageerror {errs[:2]}')
      await ctx.close()
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
