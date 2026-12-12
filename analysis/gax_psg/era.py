import os; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json, re, numpy as np, collections
res=json.load(open('analysis.json')); meta=json.load(open('meta.json'))
readme=open(ROOT + '/gax/README.md').read()
def norm(t): return re.sub(r'[^a-z0-9]','',t.lower())
yr={}
for m in re.finditer(r'^\| (.+?) \| (.+?) \| ', readme, re.M):
    y=re.search(r'\((\d{4})-\d\d',m.group(2))
    if y: yr[norm(m.group(1))]=int(y.group(1)); yr[norm(re.sub(r'\s*[\(\[].*$','',m.group(2)))]=int(y.group(1))
keep=[]
for r in sorted(res,key=lambda r:-r['songs']):
    h=set(r['sample_detail'])
    if any(len(h & set(k['sample_detail']))/max(1,min(len(h),len(k['sample_detail'])))>0.8 and norm(k['game'])[:6]==norm(r['game'])[:6] for k in keep): continue
    keep.append(r)
def era(r):
    m=meta.get(r['game'],{}); v=m.get('ver'); y=m.get('year') or yr.get(norm(r['game']))
    if v: e='A' if (v.startswith('1.') or v.startswith('2.0')) else 'B' if v.startswith('2.') else 'D' if v.startswith('3.05') else 'C'
    elif r['ver']==2: e='A' if (y and y<=2001) else 'B'
    else: e='C' if (y and y<=2003) else 'D'
    return e,v,y
for r in keep: r['era'],r['gaxver'],r['year']=era(r)
json.dump(keep,open('analysis_dedup.json','w'))
E=collections.defaultdict(list)
for r in keep: E[r['era']].append(r)
summ={}
for e in 'ABCD':
    L=E[e]; mt=np.array([r['moved_time'] for r in L])
    tot=lambda k: sum(r['instruments'].get(k,0) for r in L)
    allI=sum(sum(r['instruments'].values()) for r in L)
    summ[e]=dict(games=len(L),songs=sum(r['songs'] for r in L),moved_med=float(np.median(mt)),moved_mean=float(mt.mean()),
        pulse_share=tot('pulse')/allI,noise_share=tot('noise')/allI,pcm_before=float(np.mean([r['pcm_mean_before'] for r in L])),
        pcm_after=float(np.mean([r['pcm_mean_after'] for r in L])),nch=float(np.mean([r['nch'] for r in L])),
        freed_kb=float(np.mean([r['freed_bytes']/1024 for r in L])),sample_kb=float(np.mean([r['sample_bytes']/1024 for r in L])),
        sq_free=float(np.mean([r['sq_free'] for r in L])),nz_free=float(np.mean([r['nz_free'] for r in L])),
        fits=float(np.mean([r['fits'] for r in L])), duties=dict(sum((collections.Counter(r['duties']) for r in L),collections.Counter())))
    print(e, {k:(round(v,3) if isinstance(v,float) else v) for k,v in summ[e].items()})
json.dump(summ,open('era_summary.json','w'),indent=1)
mt=np.array([r['moved_time'] for r in keep]); print('ALL',len(keep),sum(r['songs'] for r in keep),'median %.3f mean %.3f >0 %d >=.1 %d >=.25 %d'%(np.median(mt),mt.mean(),(mt>0).sum(),(mt>=.1).sum(),(mt>=.25).sum()))
