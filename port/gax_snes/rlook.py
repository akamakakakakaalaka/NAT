import json,sys,glob,collections,numpy as np
import arr as A
out=sys.argv[1]; F=sys.argv[2] if len(sys.argv)>2 else ''; B=A.bank(); T=[];M=[];Q=[]
for f in sorted(glob.glob(out+'/log/*.json')):
    if F not in f: continue
    for r in json.load(open(f)):
        if 'fail' in r: Q.append((f.split('/')[-1][:14],r['i'],r['fail'].strip().split('\n')[-1][:90]))
        if 'pal' not in r: continue
        x=[(eval(k)[2],r['home'] in B.S[h]['uses']) for k,(h,_) in r['pal'].items()]; t=[b for a,b in x if not a]; d=[b for a,b in x if a]; T.append((np.mean(t) if t else np.nan,np.mean(d) if d else np.nan,np.mean([b for _,b in x])))
        if '-v' in sys.argv: print(r['title'][:26].ljust(26),{k:r.get(k) for k in('home','fit','groove','gfit','gnew','bassbars','backbars','fig','double','parts','notes','lost','cut','samples','song') if r.get(k) not in(None,0,False)},'own %.2f'%T[-1][2])
        M.append(r)
T=np.array(T); print(out,len(M),'tracks; own-game sounds: tonal %.2f drums %.2f, all parts from it %.2f, under half %.2f'%(np.nanmean(T[:,0]),np.nanmean(T[:,1]),np.mean(T[:,2]==1),np.mean(T[:,2]<.5)),'| groove',np.mean([bool(r.get('groove')) for r in M]).round(2),'bass',np.mean([r.get('bassbars',0)>0 for r in M]).round(2),'backing',np.mean([r.get('backbars',0)>0 for r in M]).round(2),'figure',np.mean([bool(r.get('fig')) for r in M]).round(2),'double',collections.Counter(r['double'] for r in M),'lost %.4f'%(sum(r['lost'] for r in M)/sum(r['notes'] for r in M)),'fit',np.median([r['fit'] for r in M]),'failed',len(Q),Q[:4])
