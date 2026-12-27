"""review sheets for SNES samples: ssheet.py out.png hash hash ...  (or: list of index numbers)"""
import sys,pickle,json,numpy as np,re; sys.path[:0]=['work/gm/bin','/home/user/NAT/gax/gm','/home/user/NAT/port/kceo_sf']
from PIL import Image,ImageDraw,ImageFont; import sheet as SH
FN=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11); SR=22050; nm=SH.nm
W,HH=250,214
def cell(k,h,s,p,names,lab=''):
    im=Image.new('RGB',(W,HH),'white'); d=ImageDraw.Draw(im); y=s['clip'].astype(np.float32)/32768; y=np.pad(y,(0,max(0,35280-len(y)))); sw,sh=170,112; im.paste(Image.fromarray(SH.spec(y,sw,sh)),(0,44)); f0=s['f0']; mk=69+12*np.log2(f0/440) if f0 else 0
    o=np.argsort(-p)[:4]; U=s['uses']; n=sum(u['n'] for u in U.values()); d.text((2,1),'#%d'%k,fill=(200,0,0),font=FN); d.text((46,1),'n%d %s g%.2f %s'%(n,'m%.0f'%mk if f0 else 'unp',np.median([u['gate'] for u in U.values()]),'loop%d'%(16*(s['n']-s['loop'])) if s['loop']>=0 else 'once'),fill=0,font=FN); d.text((200,1),lab[:8],fill=(160,0,160),font=FN)
    d.text((2,15),' '.join('%s.%02d'%(nm(int(c)),min(99,round(p[c]*100))) for c in o[:2]),fill=(0,0,160),font=FN); d.text((2,29),' '.join('%s.%02d'%(nm(int(c)),min(99,round(p[c]*100))) for c in o[2:4]),fill=(0,0,160),font=FN)
    yy=lambda f:44+sh-1-int(np.log(f/45)/np.log(10500/45)*sh)
    if f0 and 45<f0<10500: d.line([(0,yy(f0)),(7,yy(f0))],fill=(0,255,120),width=2)
    e0=np.sqrt(np.convolve(y**2,np.ones(220)/220,'same')); mx=e0.max()+1e-9; d.line([(i,44+sh+38-int(36*e0[min(len(e0)-1,int(i/sw*1.25*SR))]/mx)) for i in range(sw)],fill=(30,30,30)); km=int(np.argmax(abs(y)))
    if f0:
        a=int(.08*SR); a=a if e0[min(len(e0)-1,a+1500)]>.05*mx else km; q=y[a:a+4096]; q=np.pad(q,(0,4096-len(q)))*np.hanning(4096); P=abs(np.fft.rfft(q,16384)); fr=SR/16384; hh=[]
        for i in range(1,21): c=i*f0; r=max(8,.02*c); hh.append(P[int(max(0,(c-r)/fr)):int((c+r)/fr)+1].max() if c<10800 else 0)
        m=max(hh)+1e-9
        for i,v in enumerate(hh): b=max(0,50+20*np.log10(v/m+1e-6))/50*52; d.rectangle([174+i*3.7,44+54-b,174+i*3.7+2.5,98],fill=(20,90,200) if i%2==0 else (220,120,20))
        L=max(24,min(int(3*SR/f0),2200)); q=y[a:a+L]
    else: q=y[km:km+900]
    m=abs(q).max()+1e-9 if len(q) else 1; pts=[(174+i/max(1,len(q))*74,132-q[i]/m*24) for i in range(0,len(q),max(1,len(q)//300))]
    if len(pts)>1: d.line(pts,fill=0)
    for j,g in enumerate(list(U)[:4]): d.text((174,157+j*13),names[g][:13],fill=(90,90,90),font=FN)
    d.rectangle([0,0,W-1,HH-1],outline=(200,200,200)); return im
def sheet(path,ks,S,K,Q,cols=7,labs={}):
    L=json.load(open('snes_index.json')); names={i:x['name'] for i,x in enumerate(L)}; R=(len(ks)+cols-1)//cols; im=Image.new('RGB',(W*cols,HH*R),'white')
    for j,k in enumerate(ks): h=K[k]; im.paste(cell(k,h,S[h],Q[S[h]['x']],names,labs.get(h,'')),(j%cols*W,j//cols*HH))
    im.save(path)
if __name__=='__main__':
    S=pickle.load(open('snd.pkl','rb')); K=sorted(S,key=lambda h:S[h]['x']); Q=np.load('cls_snes.npz')['both']; sheet(sys.argv[1],[int(x) for x in sys.argv[2:]],S,K,Q)
