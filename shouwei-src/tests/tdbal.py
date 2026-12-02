# Balance sweep: a simple bot plays every stage headlessly (fast-forwarded update()).
# Prints win / leaks / life per stage for several squad strengths.
import asyncio,os,json,sys
from playwright.async_api import async_playwright
BOT=r"""(args)=>{const {stage,squad,lv,pot,seed}=args;let s=seed;Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647};
const TD=__TD;TD.SV.owned={};for(const id of squad)TD.SV.owned[id]={lv,pot};TD.SV.squad=squad.slice();TD.SV.auto=true;TD.SV.spd=1;
TD.startStage(stage);const G=TD.G,R=G.map.length,C=G.map[0].length;
const path=[];for(let r=0;r<R;r++)for(let c=0;c<C;c++)if(G.dist[r][c]<1e8)path.push([c,r]);
const score=(id,c,r)=>{const cl=CLS[TD.HC[id].cls];if(cl.ground){const d=G.dist[r][c];if(d<1||d>=1e8)return -1;let hi=0;for(const u of G.units)if(Math.hypot(u.c-c,u.r-r)<=3)hi++;return 10-d*.15+hi+(G.units.some(u=>u.cls.block&&u.c===c&&u.r===r)?-99:0)}
 let n=0;for(const[pc,pr]of path)if(Math.hypot(pc-c,pr-r)<=cl.range)n+=1+2/(1+G.dist[pr][pc]*.2);if(cl.heal){n=0;for(const u of G.units)if(u.cls.ground&&Math.hypot(u.c-c,u.r-r)<=cl.range)n+=5}return n};
const order=squad.slice().sort((a,b)=>(CLS[TD.HC[b].cls].ground-CLS[TD.HC[a].cls].ground));
let t=0;while(!G.over&&t<600){for(const id of order){const h=TD.HC[id];if(G.units.find(u=>u.id===id)||(G.cd[id]||0)>0||G.dp<h.cost)continue;
  if(CLS[h.cls].heal&&!G.units.some(u=>u.cls.ground))continue;
  let best=null,bs=0;for(let r=0;r<R;r++)for(let c=0;c<C;c++)if(TD.canPlace(id,c,r)){const v=score(id,c,r);if(v>bs){bs=v;best=[c,r]}}if(best)TD.deploy(id,best[0],best[1]);break}
 TD.update(.05);t+=.05}
return {stage:G.st.n,win:G.life>0&&G.over,life:G.life,leak:G.leak,killed:G.killed,total:G.total,t:Math.round(t)}}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg=await b.new_page(viewport={'width':844,'height':390})
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(os.environ.get('TD','file://'+os.path.abspath('dist/index.html')));await pg.wait_for_timeout(1200)
    await pg.evaluate("window.__CLS=undefined")  # placeholder
    cfgs=json.loads(sys.argv[1]) if len(sys.argv)>1 else [
      ["starter lv1",['yan','qing','shuo'],1,0,[0,1,2]],
      ["3+4star lv lv(c)",['shuo','shan','xiuning','yan','ling','qing','jinyuan','xuan'],None,1,list(range(18))],
    ]
    for name,sq,lv,pot,stages in cfgs:
      for st in stages:
        L=lv if lv else [3,8,14][st//6]+ (st%6)
        res=[]
        for seed in (7,11,23):
          r=await pg.evaluate("(a)=>("+BOT+")(a)",{'stage':st,'squad':sq,'lv':L,'pot':pot,'seed':seed})
          res.append(r)
        print(name,'lv',L,res[0]['stage'],'wins',sum(r['win'] for r in res),'/3 leaks',[r['leak'] for r in res],'life',[r['life'] for r in res],flush=True)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
