"""which samples a run used for what: used.py <out> -> used.json; prints the overview"""
import sys,json,glob,collections,re,numpy as np
sys.path[:0]=['work/gm/bin','/home/user/NAT/gax/gm','/home/user/NAT/port/kceo_sf']; import sheet as SH; nm=SH.nm
U=collections.defaultdict(lambda:[0,0.,set()]); n=0; C=collections.defaultdict(list)
for f in glob.glob(sys.argv[1]+'/log/*.json'):
    for r in json.load(open(f)):
        for k,(h,s) in r.get('pal',{}).items():
            k=eval(k); c=k[0]+128*k[2]; u=U[c,h]; u[0]+=1; u[1]+=s; u[2].add(f); n+=1; C[c].append(s)
json.dump([[c,h,u[0],round(u[1]/u[0],3),len(u[2])] for (c,h),u in sorted(U.items(),key=lambda x:-x[1][0])],open('used.json','w'))
print(n,'parts,',len(U),'class/sample pairs,',len({h for _,h in U}),'samples; score pct 5/25/50/75',np.round(np.percentile([s for v in C.values() for s in v],[5,25,50,75]),2))
w=sorted(((len(v)*(1-np.mean(v)),c,len(v),np.mean(v)) for c,v in C.items()),reverse=True); print('weakest classes:',', '.join('%s n%d %.2f'%(nm(c),n,m) for _,c,n,m in w[:40]))
