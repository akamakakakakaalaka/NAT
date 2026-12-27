"""review sheets of what is really used: usheet.py out_prefix first last  -- cells sorted by the wanted instrument"""
import sys,json,pickle,numpy as np; import ssheet as S,sheet as SH
from PIL import Image,ImageDraw
D=pickle.load(open('snd.pkl','rb')); Q=np.load('cls_snes.npz')['both']; U=json.load(open('used.json')); a,b=int(sys.argv[2]),int(sys.argv[3]); U=U[a:b]; U.sort(key=lambda u:(u[0],-u[2])); L=json.load(open('snes_index.json')); names={i:x['name'] for i,x in enumerate(L)}; per=42; cols=7
for q in range(0,len(U),per):
    V=U[q:q+per]; im=Image.new('RGB',(S.W*cols,S.HH*((len(V)+cols-1)//cols)),'white')
    for j,(c,h,n,s,g) in enumerate(V):
        x=S.cell(D[h]['x'],h,D[h],Q[D[h]['x']],names); d=ImageDraw.Draw(x); d.rectangle([0,28,S.W-1,43],fill=(255,240,170)); d.text((2,29),'FOR %s  x%d  %.2f'%(S.nm(c),n,s),fill=(150,0,0),font=S.FN); im.paste(x,(j%cols*S.W,j//cols*S.HH))
    im.save('%s_%02d.png'%(sys.argv[1],q//per)); print('%s_%02d.png'%(sys.argv[1],q//per),[u[1][:6] for u in V][:3])
