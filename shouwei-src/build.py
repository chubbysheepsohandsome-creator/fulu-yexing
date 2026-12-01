import json
H=json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'heroes.json')));A=json.load(open('art.json'))
keep=['id','name','full','rar','el','role','glow','icon','hp','atk','spd','skill','skillDesc','ult','ultDesc','skillKind','ultKind','quote']
import base64,os
snd={f[:-4]:base64.b64encode(open('snd/'+f,'rb').read()).decode() for f in sorted(os.listdir('snd'))}
h=open('src.html').read().replace('__SND__',json.dumps(snd)).replace('__HEROES__',json.dumps([{k:x[k] for k in keep} for x in H],ensure_ascii=False)).replace('__ART__',json.dumps(A))
import os;os.makedirs('dist',exist_ok=True);h=h.replace('__ASSETS__',open('assets.json').read()).replace('__ICONS__',open('icons.json').read());open('dist/index.html','w').write(h);print(len(h)//1024,'KB')
