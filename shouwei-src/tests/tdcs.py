# Chapter star rewards: each chapter header on the stage page shows ★ got/18, a progress bar and 3 reward buttons
# (6★ ✦200, 12★ ✦300, 18★ ✦500). Buttons >=44px, on screen, never overlapping each other / the chapter name / stage
# cards, text not clipped, on 3 phone sizes + tablet. State matches stars (locked / 领取 / 已领). A real tap on 领取
# adds exactly the reward once and is saved across reload; tapping again or a locked one only toasts and changes
# nothing. The 关卡 tab has a red dot only while something is claimable. Winning a battle that crosses a threshold
# shows one toast on returning home. Screenshots /tmp/tdcs_*.png. RESULT 0 failures.
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
GEOM="""()=>{const h=document.getElementById('home'),vw=innerWidth,vh=innerHeight;const out=[];
 const rot=document.body.classList.contains('rot');
 document.querySelectorAll('.chap').forEach((ch,c)=>{ch.scrollIntoView({block:'nearest'});const nm=ch.querySelector('.cn').getBoundingClientRect();const bs=[...ch.querySelectorAll('.csb')];
  const R=bs.map(b=>b.getBoundingClientRect());const cards=[...ch.querySelectorAll('.stg')].map(e=>e.getBoundingClientRect());
  const ov=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;let o=0;
  for(let i=0;i<R.length;i++){if(ov(R[i],nm))o++;for(const s of cards)if(ov(R[i],s))o++;for(let j=i+1;j<R.length;j++)if(ov(R[i],R[j]))o++}
  const small=R.some(a=>Math.min(a.width,a.height)<44);const clip=bs.some(b=>[...b.children].some(k=>k.scrollWidth>k.clientWidth+1)||b.scrollWidth>b.clientWidth+1);
  const nclip=ch.querySelector('.cn').scrollWidth>ch.querySelector('.cn').clientWidth+1;
  const hb=h.getBoundingClientRect();const off=R.some(a=>a.left<hb.left-1||a.right>hb.right+1);
  out.push({c,o,small,clip,nclip,off,st:bs.map(b=>b.className.match(/\\b(no|ok|got)\\b/)[1]),txt:bs.map(b=>b.textContent)})});
 const dot=!!document.querySelector('[data-t="stage"] .dot');return {out,dot,rot}}"""
async def main():
  fails=0
  def chk(c,m):
    nonlocal fails
    if not c:fails+=1;print('FAIL',m)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,w,h in SIZES:
      pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(URL);await pg.wait_for_timeout(800)
      # ch0: 13★ (6,12 claimable), ch1: 18★ with 6 already claimed, ch2: 0★
      await pg.evaluate("""()=>{const S=__TD.SV;S.stars={};const a=[3,3,3,2,1,1];a.forEach((v,i)=>S.stars[i]=v);for(let i=6;i<12;i++)S.stars[i]=3;S.csg={3:1};S.sand=1000;S.csNew=0;__TD.home()}""")
      await pg.wait_for_timeout(400)
      g=await pg.evaluate(GEOM)
      exp=[['ok','ok','no'],['got','ok','ok'],['no','no','no']]
      for i,c in enumerate(g['out']):
        chk(c['o']==0,f'{name} ch{i} overlap {c["o"]}');chk(not c['small'],f'{name} ch{i} small');chk(not c['clip'],f'{name} ch{i} clipped {c["txt"]}')
        chk(not c['nclip'],f'{name} ch{i} name clipped');chk(not c['off'],f'{name} ch{i} off screen');chk(c['st']==exp[i],f'{name} ch{i} states {c["st"]}')
      chk(g['dot'],f'{name} no red dot')
      await pg.screenshot(path=f'/tmp/tdcs_{name}_a.png')
      # real tap claim ch0 6★
      async def tap(sel):
        await pg.evaluate("s=>document.querySelector(s).scrollIntoView({block:'center'})",sel);await pg.wait_for_timeout(250)
        bb=await pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
        await pg.touchscreen.tap(bb[0],bb[1]);await pg.wait_for_timeout(350)
      s0=await pg.evaluate("__TD.SV.sand")
      await tap('[data-cs="0,0"]')
      s1,t=await pg.evaluate("[__TD.SV.sand,document.getElementById('toast').textContent]")
      chk(s1-s0==200,f'{name} claim gave {s1-s0}');chk('200' in t,f'{name} claim toast {t!r}')
      await tap('[data-cs="0,0"]')
      s2,t=await pg.evaluate("[__TD.SV.sand,document.getElementById('toast').textContent]")
      chk(s2==s1 and '已经领取' in t,f'{name} reclaim {s2-s1} {t!r}')
      await tap('[data-cs="0,2"]')
      s3,t=await pg.evaluate("[__TD.SV.sand,document.getElementById('toast').textContent]")
      chk(s3==s2 and '再拿 5' in t,f'{name} locked tap {s3-s2} {t!r}')
      chk(not await pg.evaluate("!!__TD.G"),f'{name} tap started a battle')
      # claim all remaining
      for sel in ['[data-cs="0,1"]','[data-cs="1,1"]','[data-cs="1,2"]']:await tap(sel)
      s4=await pg.evaluate("__TD.SV.sand");chk(s4-s3==300+300+500,f'{name} claim-all gave {s4-s3}')
      g=await pg.evaluate(GEOM);chk(not g['dot'],f'{name} red dot with nothing claimable')
      chk([c['st'] for c in g['out']]==[['got','got','no'],['got','got','got'],['no','no','no']],f'{name} states after {[c["st"] for c in g["out"]]}')
      await pg.screenshot(path=f'/tmp/tdcs_{name}_b.png')
      await pg.reload();await pg.wait_for_timeout(800)
      r=await pg.evaluate("[__TD.SV.sand,JSON.stringify(__TD.SV.csg),__TD.csCan()]")
      chk(r[0]==s4 and r[2]==0 and json.loads(r[1])=={'0':1,'1':1,'3':1,'4':1,'5':1},f'{name} after reload {r}')
      # win crosses 18★ in ch0 -> toast on returning home; no toast when not crossing
      await pg.evaluate("()=>{const S=__TD.SV;S.stars[5]=1;S.stars[4]=1;S.stars[3]=3;S.csNew=0;__TD.home();__TD.startStage(4);}")
      await pg.wait_for_timeout(300);await pg.evaluate("()=>{__TD.G.leak=0;__TD.G.life=__TD.G.st.life;__TD.end(true)}");await pg.wait_for_timeout(400)
      chk(await pg.evaluate("__TD.SV.csNew")!=1,f'{name} csNew set without crossing')
      await pg.evaluate("()=>{__TD.SV.stars[5]=1;__TD.home();__TD.startStage(5)}");await pg.wait_for_timeout(300)
      await pg.evaluate("()=>{__TD.G.leak=0;__TD.G.life=__TD.G.st.life;__TD.end(true)}");await pg.wait_for_timeout(400)
      chk(await pg.evaluate("__TD.SV.stars[0]+__TD.SV.stars[1]+__TD.SV.stars[2]+__TD.SV.stars[3]+__TD.SV.stars[4]+__TD.SV.stars[5]")==18,f'{name} not 18 stars')
      chk(await pg.evaluate("__TD.SV.csNew")==1,f'{name} csNew not set')
      await pg.evaluate("document.getElementById('rB').click()");await pg.wait_for_timeout(300)
      t=await pg.evaluate("document.getElementById('toast').textContent");chk('章节星级奖励' in t,f'{name} no home toast {t!r}')
      g=await pg.evaluate(GEOM);chk(g['dot'] and g['out'][0]['st'][2]=='ok',f'{name} after win {g["dot"]} {g["out"][0]["st"]}')
      await pg.screenshot(path=f'/tmp/tdcs_{name}_c.png')
      await pg.evaluate("__TD.home()");await pg.wait_for_timeout(200)
      t2=await pg.evaluate("document.getElementById('toast').className.includes('on')&&document.getElementById('toast').textContent")
      chk(await pg.evaluate("__TD.SV.csNew")==0,f'{name} csNew not cleared')
      chk(not errs,f'{name} pageerror {errs[:2]}')
      print(name,'done',fails)
      await pg.close()
    await b.close()
  print('RESULT',fails,'failures')
asyncio.run(main())
