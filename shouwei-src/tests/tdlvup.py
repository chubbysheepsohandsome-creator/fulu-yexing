# 连升：角色详情卡里，星砂够升 2 级以上时出现「连升至 Lv.X · N✦」，一点升到星砂够的最高等级（最多 10 级、不超过 Lv.40）。
# 3 种手机尺寸 + 平板，真实触摸。按钮 ≥44px、在卡片内、互不重叠、操作区不用滚动可见、文字不截断；标签中的等级和花费
# 与独立计算一致；点按后等级 +n、星砂恰好减少花费、弹出提示；只够 1 级 / 星砂为 0 / Lv.39 / 满级 / 未获得角色时不出现；
# 接近满级时不超过 Lv.40；单级「升级」仍然正常。RESULT 行必须为 0 failures。
import asyncio,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('TD','file://'+os.path.abspath('dist/index.html'))
SIZES=[('se',667,375),('pm',932,430),('port',390,844),('pad',1024,768)]
fails=[]
def chk(ok,msg):
    if not ok: fails.append(msg);print('FAIL',msg)
def cost(lv): return round(60*pow(lv,1.35))
def multi(lv,sand):
    n=c=0
    while n<10 and lv+n<40 and c+cost(lv+n)<=sand: c+=cost(lv+n);n+=1
    return n,c
GEOM="""()=>{const S=document.getElementById('hs');if(S.classList.contains('hide'))return {open:false};
 const vw=innerWidth,vh=innerHeight,c=S.querySelector('.hcard').getBoundingClientRect();
 const inside=r=>r.left>=-1&&r.top>=-1&&r.right<=vw+1&&r.bottom<=vh+1;
 const bs=[...S.querySelectorAll('button')].map(b=>b.getBoundingClientRect());let ov=0;
 for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const a=bs[i],b=bs[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)ov++}
 const B=document.getElementById('lvMax');const br=B&&B.getBoundingClientRect();
 const act=S.querySelector('.act').getBoundingClientRect(),inf=S.querySelector('.inf').getBoundingClientRect();
 return {open:true,card:inside(c),ov,small:bs.some(r=>Math.min(r.width,r.height)<43.5),
  allin:bs.every(r=>r.left>=c.left-1&&r.right<=c.right+1&&r.top>=c.top-1&&r.bottom<=c.bottom+1),
  actVis:act.bottom<=inf.bottom+1&&act.top>=inf.top-1,has:!!B,txt:B?B.textContent:'',
  clip:B?(B.scrollWidth>B.clientWidth+1||B.scrollHeight>B.clientHeight+2):false,lv:S.querySelector('h2 small').textContent}}"""
async def tap(pg,sel):
    x,y=await pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}",sel)
    await pg.touchscreen.tap(x,y);await pg.wait_for_timeout(300)
async def closeHS(pg):
    if await pg.evaluate("!document.getElementById('hs').classList.contains('hide')"): await tap(pg,'#hsX')
async def openHero(pg,hid):
    await closeHS(pg);await pg.evaluate("__TD.home()");await pg.wait_for_timeout(100)
    await pg.evaluate(f"document.querySelector('.hc[data-h=\"{hid}\"]').scrollIntoView({{block:'center'}})");await pg.wait_for_timeout(150)
    await tap(pg,f'.hc[data-h="{hid}"]')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for name,w,h in SIZES:
            pg=await b.new_page(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1)
            errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto(URL);await pg.wait_for_timeout(800)
            await tap(pg,'[data-t=roster]')
            hid=await pg.evaluate("document.querySelector('.hc:not(.lock)').dataset.h")
            # 星砂 5000，Lv.1：应能连升
            await pg.evaluate(f"__TD.SV.sand=5000;__TD.SV.owned['{hid}'].lv=1")
            await openHero(pg,hid);g=await pg.evaluate(GEOM)
            n,c=multi(1,5000)
            chk(g['open'] and g['has'],f'{name} 连升按钮出现 {g}')
            chk(g['card'] and g['ov']==0 and not g['small'] and g['allin'] and g['actVis'] and not g['clip'],f'{name} 几何 {g}')
            chk(f'Lv.{1+n}' in g['txt'] and f'{c}✦' in g['txt'],f'{name} 标签 {g["txt"]} 期望 Lv.{1+n} {c}')
            jsn=await pg.evaluate(f"JSON.stringify(__TD.lvMulti(1,5000))");chk(json.loads(jsn)=={'n':n,'c':c},f'{name} lvMulti {jsn}')
            await pg.screenshot(path=f'/tmp/tdlvup_{name}_open.png')
            await tap(pg,'#lvMax');await pg.wait_for_timeout(200)
            st=await pg.evaluate(f"[__TD.SV.owned['{hid}'].lv,__TD.SV.sand,document.getElementById('toast').textContent,document.getElementById('toast').classList.contains('on'),!document.getElementById('hs').classList.contains('hide')]")
            chk(st[0]==1+n and st[1]==5000-c,f'{name} 连升结果 {st} 期望 lv{1+n} sand{5000-c}')
            chk(st[3] and f'Lv.{1+n}' in st[2] and st[4],f'{name} 提示/卡片 {st}')
            g2=await pg.evaluate(GEOM);n2,c2=multi(1+n,5000-c)
            chk(g2['has']==(n2>=2) and f'Lv.{1+n}' in g2['lv'],f'{name} 连升后刷新 {g2} n2={n2}')
            chk(g2['ov']==0 and g2['card'] and g2['actVis'],f'{name} 连升后几何 {g2}')
            # 持久化
            await pg.wait_for_timeout(200);await pg.reload();await pg.wait_for_timeout(800)
            lv=await pg.evaluate(f"__TD.SV.owned['{hid}'].lv");chk(lv==1+n,f'{name} 刷新后等级 {lv}')
            await pg.screenshot(path=f'/tmp/tdlvup_{name}_after.png')
            await tap(pg,'[data-t=roster]')
            # 只够 1 级：不出现，单级升级正常
            one=await pg.evaluate(f"__TD.lvCost(5)");await pg.evaluate(f"__TD.SV.sand={one}+3;__TD.SV.owned['{hid}'].lv=5")
            await openHero(pg,hid);g=await pg.evaluate(GEOM);chk(g['open'] and not g['has'],f'{name} 只够1级不出现 {g}')
            await tap(pg,'#lvUp');st=await pg.evaluate(f"[__TD.SV.owned['{hid}'].lv,__TD.SV.sand]");chk(st==[6,3],f'{name} 单级升级 {st}')
            # 星砂 0
            await pg.evaluate(f"__TD.SV.sand=0");await openHero(pg,hid);g=await pg.evaluate(GEOM);chk(not g['has'],f'{name} 星砂0 {g}')
            # Lv.39 / 满级
            await pg.evaluate(f"__TD.SV.sand=999999;__TD.SV.owned['{hid}'].lv=39");await openHero(pg,hid);g=await pg.evaluate(GEOM);chk(not g['has'],f'{name} Lv39 {g}')
            await pg.evaluate(f"__TD.SV.owned['{hid}'].lv=40");await openHero(pg,hid);g=await pg.evaluate(GEOM);chk(not g['has'],f'{name} 满级 {g}')
            # 接近满级不超过 40
            await pg.evaluate(f"__TD.SV.sand=999999;__TD.SV.owned['{hid}'].lv=35");await openHero(pg,hid);g=await pg.evaluate(GEOM)
            chk(g['has'] and 'Lv.40' in g['txt'] and not g['clip'],f'{name} 近满级标签 {g}')
            await tap(pg,'#lvMax');lv=await pg.evaluate(f"__TD.SV.owned['{hid}'].lv");chk(lv==40,f'{name} 近满级结果 {lv}')
            g=await pg.evaluate(GEOM);chk(not g['has'] and '已满级' in await pg.evaluate("document.getElementById('lvUp').textContent"),f'{name} 满级后 {g}')
            # 大量星砂：最多 10 级
            await pg.evaluate(f"__TD.SV.sand=999999;__TD.SV.owned['{hid}'].lv=3");await openHero(pg,hid);g=await pg.evaluate(GEOM)
            chk('Lv.13' in g['txt'] and not g['clip'] and g['ov']==0 and not g['small'],f'{name} 10级上限 {g}')
            await pg.screenshot(path=f'/tmp/tdlvup_{name}_max.png')
            # 未获得角色
            await closeHS(pg);await pg.evaluate("__TD.home()");await pg.evaluate("document.querySelector('.hc.lock').scrollIntoView({block:'center'})");await pg.wait_for_timeout(150)
            await tap(pg,'.hc.lock');g=await pg.evaluate(GEOM);chk(g['open'] and not g['has'],f'{name} 未获得 {g}')
            chk(not errs,f'{name} pageerror {errs}')
            print(name,'done',len(fails));await pg.close()
        await b.close()
    print('RESULT',len(fails),'failures')
asyncio.run(main())
