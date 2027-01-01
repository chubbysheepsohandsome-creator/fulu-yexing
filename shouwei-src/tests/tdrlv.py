# 推荐练度：每个关卡卡片右下角显示推荐等级 Lv.X（普通：一章 3 起、二章 8 起、三章 14 起，每关 +1；险境 +4，封顶 40），
# 未通关且编队平均等级比推荐低 3 级以上时标红；Lv 标签在卡片内、不压关名/敌潮/星星/挑战标、不截断；
# 战前情报多一个「推荐 Lv.X · 编队 Lv.Y」标签，充足绿 / 略低（差 1–2 级）橙 / 偏低红，偏低且没有别的编队警告时多一条 ⚠ 升级提醒；
# 情报卡仍然完整可见不滚动、文字不截断、按钮 ≥44px 不重叠；战败时练度不足的第一条提示是推荐等级，练度够则没有；
# 真实触摸从关卡页进入；3 种手机尺寸 + 平板；无 pageerror。RESULT 行必须 0 failures。
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('promax',932,430),('portrait',390,844),('tablet',1024,768)]
fails=[]
def chk(c,m):
  if not c: fails.append(m);print('FAIL',m)
def ov(a,b): return a[0]<b[2]-.5 and b[0]<a[2]-.5 and a[1]<b[3]-.5 and b[1]<a[3]-.5
def inside(a,b): return a[0]>=b[0]-.5 and a[1]>=b[1]-.5 and a[2]<=b[2]+.5 and a[3]<=b[3]+.5
def exp(i,hd): return min(40,[3,8,14][i//6]+i%6+(4 if hd else 0))
STAGE="""()=>{const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};return [...document.querySelectorAll('.stg')].map(s=>{const l=s.querySelector('.rlv');
 return {id:+s.dataset.s,lock:s.classList.contains('lock'),card:R(s),lv:l?R(l):null,t:l?l.textContent:'',lo:l?l.classList.contains('lo'):false,fs:l?parseFloat(getComputedStyle(l).fontSize):0,clip:l?l.scrollWidth>l.clientWidth+1:true,
  parts:[...s.querySelectorAll(':scope>b,:scope>small,.st,.go')].map(e=>{const r=document.createRange();r.selectNodeContents(e);const q=r.getBoundingClientRect();return [q.left,q.top,q.right,q.bottom]})}})}"""
GEOM="""()=>{const b=document.getElementById('brf');if(!b||b.classList.contains('hide'))return null;const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};
 const c=b.querySelector('.bc'),ch=b.querySelector('.bf .rcl');
 return {card:R(c),scroll:c.scrollHeight>c.clientHeight+1,list:(()=>{const l=b.querySelector('.bl');return l.scrollHeight>l.clientHeight+1})(),btn:[...b.querySelectorAll('.btn')].map(R),
  clip:[...b.querySelectorAll('.be b,.bt p,.bh h2,.bf span')].some(n=>n.scrollWidth>n.clientWidth+1),chip:ch?{r:R(ch),t:ch.textContent,k:+ch.dataset.rk,cls:ch.className}:null,
  warn:[...b.querySelectorAll('.bt p.w')].map(p=>p.textContent),vw:innerWidth,vh:innerHeight}}"""
async def run(b,name,w,h):
  ctx=await b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=1)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  cdp=await ctx.new_cdp_session(pg)
  async def tap(x,y):
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});await pg.wait_for_timeout(60)
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
  async def tapSel(sel):
    await pg.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block:'center'}})");await pg.wait_for_timeout(100)
    r=await pg.evaluate(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}})()");await tap(*r)
  await pg.goto(URL);await pg.wait_for_timeout(900)
  # pure function
  r=await pg.evaluate("()=>[...Array(18).keys()].map(i=>[__TD.recLv(i,0),__TD.recLv(i,1)])")
  chk(all(r[i]==[exp(i,0),exp(i,1)] for i in range(18)),f'{name}: recLv wrong {r}')
  SQ="['shuo','shan','yan','ling','qing','jinyuan']"
  async def setup(n,lv,hd=0):
    await pg.evaluate(f"""([n,lv,hd])=>{{const S=__TD.SV;S.tut=1;S.stars={{}};for(let i=0;i<n;i++)S.stars[i]=2;S.hs={{}};if(hd){{for(let i=0;i<18;i++)S.stars[i]=3;for(let i=0;i<n;i++)S.hs[i]=2}}
      S.owned={{}};for(const id of {SQ})S.owned[id]={{lv,pot:0}};S.squad={SQ};__TD.HM=hd;__TD.home()}}""",[n,lv,hd]);await pg.wait_for_timeout(250)
  for hd in (0,1):
    for lv in (1,12,40):
      await setup(8,lv,hd)
      S=await pg.evaluate(STAGE);tag=f'{name} hd{hd} lv{lv}'
      chk(len(S)==18,f'{tag}: {len(S)} stage cards')
      for s in S:
        t=f"{tag} stage{s['id']}"
        if not s['lv']: chk(False,t+': no Lv label');continue
        chk(s['t']==f"Lv.{exp(s['id'],hd)}",f"{t}: label {s['t']}")
        chk(inside(s['lv'],s['card']),f"{t}: label outside card {s['lv']} {s['card']}")
        chk(not any(ov(s['lv'],p) for p in s['parts']),f"{t}: label overlaps card text")
        chk(not s['clip'] and s['fs']>=10,f"{t}: label clipped/small {s['fs']}")
        done=s['id']<8 if not hd else s['id']<8
        want=(not s['lock']) and not done and lv<exp(s['id'],hd)-2
        chk(s['lo']==want,f"{t}: red={s['lo']} want {want}")
  # briefing states: 2-3 (id 8, rec 10): lv10 ok, lv 9 near, lv 5 low
  for lv,k in ((10,0),(9,1),(8,1),(5,2)):
    for sid,hd in ((8,0),(3,1)):
      await setup(sid,lv if not hd else lv-3,hd);tag=f'{name} brief s{sid} hd{hd} lv{lv}'
      await tapSel('.stg.cur');await pg.wait_for_timeout(400)
      g=await pg.evaluate(GEOM)
      chk(g is not None,tag+': no briefing')
      if not g: continue
      rec=exp(sid,hd);a=lv if not hd else lv-3;kk=0 if a>=rec else 1 if a>=rec-2 else 2
      c=g['card'];vw,vh=g['vw'],g['vh']
      chk(c[0]>=-1 and c[1]>=-1 and c[2]<=vw+1 and c[3]<=vh+1,f'{tag}: card off screen {c}')
      chk(not g['scroll'] and not g['list'],f'{tag}: needs scrolling')
      chk(not g['clip'],f'{tag}: text clipped')
      ch=g['chip'];chk(ch is not None,tag+': no chip')
      if ch:
        chk(ch['k']==kk and f'r{kk}' in ch['cls'],f"{tag}: chip state {ch['k']} want {kk}")
        chk(ch['t'].startswith(f'推荐 Lv.{rec} · 编队 Lv.{a}'),f"{tag}: chip text {ch['t']}")
        chk(('偏低' in ch['t'])==(kk==2) and ('略低' in ch['t'])==(kk==1),f"{tag}: chip wording {ch['t']}")
        chk(inside(ch['r'],c),f'{tag}: chip outside card')
      if kk==2: chk(any('比推荐低' in x for x in g['warn']),f"{tag}: no low-level warning {g['warn']}")
      else: chk(not any('比推荐低' in x for x in g['warn']),f"{tag}: warning when not low {g['warn']}")
      B=g['btn'];chk(all(min(x[2]-x[0],x[3]-x[1])>=44 for x in B),f'{tag}: small button')
      chk(not any(ov(B[i],B[j]) for i in range(len(B)) for j in range(i+1,len(B))),f'{tag}: buttons overlap')
      if lv==5 and hd==0: await pg.screenshot(path=f'/tmp/tdrlv_{name}_brief.png')
      await tapSel('#brGo');await pg.wait_for_timeout(300)
      # defeat tips
      await pg.evaluate("()=>{const G=__TD.G;G.life=0;__TD.end(false);__TD.G.fin=null}");await pg.wait_for_timeout(2200)
      tips=await pg.evaluate("()=>{const r=document.getElementById('res');return r.classList.contains('hide')?null:[...r.querySelectorAll('.tip p')].map(p=>p.textContent)}")
      chk(tips is not None,tag+': no result card')
      if tips is not None:
        has=bool(tips) and '本关推荐 Lv.' in tips[0]
        chk(has==(kk>0),f'{tag}: defeat tip {tips}')
        if kk>0: chk(f'Lv.{rec}' in tips[0] and f'Lv.{a}' in tips[0],f'{tag}: defeat tip numbers {tips[0]}')
        cl=await pg.evaluate("()=>{const r=document.querySelector('#res .rc').getBoundingClientRect();const c=document.querySelector('#res .rc');return [r.left,r.top,r.right,r.bottom,c.scrollHeight>c.clientHeight+1,innerWidth,innerHeight]}")
        chk(cl[0]>=-1 and cl[1]>=-1 and cl[2]<=cl[5]+1 and cl[3]<=cl[6]+1 and not cl[4],f'{tag}: result card off screen/scrolls {cl}')
        if lv==5 and hd==0: await pg.screenshot(path=f'/tmp/tdrlv_{name}_lose.png')
        await tapSel('#rB')
      chk(await pg.evaluate("document.getElementById('res').classList.contains('hide')&&!__TD.G"),f'{tag}: 返回 did not go home')
  await setup(8,5,0);await pg.screenshot(path=f'/tmp/tdrlv_{name}_stage.png')
  chk(not errs,f'{name} pageerror {errs[:3]}')
  await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for n,w,h in SIZES: await run(b,n,w,h)
    await b.close()
  print('RESULT',len(fails),'failures')
asyncio.run(main())
