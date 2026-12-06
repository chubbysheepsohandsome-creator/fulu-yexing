# 关卡选择：每章一行 6 关（窄屏 3 列）、卡片不重叠且在屏内、当前关高亮并自动滚入视野、锁定关点击给提示不进战斗、阻挡数徽章在头像内
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('promax',932,430),('portrait',390,844),('tablet',1024,768)]
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      for prog in (0,9,18):
        pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_timeout(800)
        await pg.evaluate("(n)=>{const S=__TD.SV;S.stars={};for(let i=0;i<n;i++)S.stars[i]=(i%3)+1;__TD.home()}",prog)
        await pg.wait_for_timeout(500)
        r=await pg.evaluate("""()=>{const h=document.getElementById('home');const cards=[...h.querySelectorAll('.stg')];
          const R=cards.map(c=>c.getBoundingClientRect());let ov=0;
          for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=R[i],b=R[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)ov++}
          const rows={};document.querySelectorAll('.stages').forEach((s,i)=>{rows[i]=new Set([...s.children].map(c=>Math.round(c.offsetTop))).size});
          const cur=h.querySelector('.stg.cur');let vis=null;if(cur){const a=cur.getBoundingClientRect();const vw=innerWidth,vh=innerHeight;vis=a.left>=-1&&a.top>=-1&&a.right<=vw+1&&a.bottom<=vh+1}
          const clip=cards.some(c=>c.scrollWidth>c.clientWidth+2);const small=R.some(a=>Math.min(a.width,a.height)<44);
          return {n:cards.length,ov,rows,cur:cur?cur.dataset.s:null,vis,clip,small,locks:h.querySelectorAll('.stg.lock').length}}""")
        ok=r['n']==18 and r['ov']==0 and not r['clip'] and not r['small']
        exp_cur=None if prog>=18 else str(prog)
        ok=ok and r['cur']==exp_cur and (r['vis'] is None or r['vis'])
        ok=ok and r['locks']==max(0,17-prog)
        wide=(max(w,h) if h>w*1.1 else w)>520
        ok=ok and all(v==(1 if wide else 2) for v in r['rows'].values())
        if prog==0:
          await pg.evaluate("document.querySelector('.stg[data-s=\"3\"]').click()");await pg.wait_for_timeout(300)
          t=await pg.evaluate("[!!__TD.G, document.getElementById('toast').textContent]")
          ok=ok and (not t[0]) and '1-3' in t[1]
          await pg.evaluate("document.querySelector('.stg.cur').click()");await pg.wait_for_timeout(400)
          ok=ok and await pg.evaluate("!!__TD.G")
        await pg.screenshot(path=f'/tmp/tdstage_{name}_{prog}.png')
        ok=ok and not errs
        print(name,prog,json.dumps(r),'ERR',errs[:2],'OK' if ok else 'FAIL');fails+=0 if ok else 1
        await pg.close()
    # 阻挡数徽章：画在头像左下，不压上方单位
    pg=await b.new_page(viewport={'width':667,'height':375},has_touch=True,device_scale_factor=2)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL);await pg.wait_for_timeout(800)
    await pg.evaluate("""()=>{const S=__TD.SV;S.sand=99999;__TD.doPull(10);document.getElementById('pOk')&&document.getElementById('pOk').click();S.squad=Object.keys(S.owned).slice(0,8);S.auto=false;__TD.startStage(1);const G=__TD.G;G.dp=99;let k=0;
      for(let r=0;r<G.map.length;r++)for(let c=0;c<G.map[0].length;c++){const id=S.squad[k];if(!id)return;if(__TD.canPlace(id,c,r)){__TD.deploy(id,c,r);k++}}}""")
    await pg.evaluate("__TD.G.speed=3");await pg.wait_for_timeout(9000)
    await pg.screenshot(path='/tmp/tdstage_block.png')
    print('block ERR',errs[:2]);fails+=1 if errs else 0
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
