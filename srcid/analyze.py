import json,re,sys,collections
sys.path.insert(0,'.')
base={int(k):v for k,v in json.load(open('baselines.json')).items()}
guard={k:max(0.875,b+0.5*(1-b)) for k,b in base.items()}
NAMES=dict((i,n) for i,n in [(0,'Moog Bass'),(1,'Pizzicatto'),(2,'Ride Cymbal'),(3,'Choir Organ 2'),(4,'Synth Bass'),(5,'Synth Bass 2'),(6,'Acoustic Bass'),(7,'Choir Organ'),(8,'Tango Accordion'),(9,'Hi-Hat'),(10,'Clap'),(11,'Snare 2'),(12,'Synth Moog'),(13,'Tom'),(14,'Glockpensiel'),(16,'Kick'),(17,'Snare'),(18,'Flute'),(20,'Marimba'),(21,'Steel Drums'),(22,'Banjo'),(23,'Synth Pad')])
def norm_date(h,src):
    if src=='mods': return str(h.get('year') or '9999')
    if src=='vgm':
        d=(h.get('date') or '9999').replace('/','-'); m=re.search(r'(\d{4})(-\d\d)?(-\d\d)?',d); return m.group(0) if m else '9999'
    return h.get('date','9999')
def load():
    H=[]
    for src,f in (('mods','hits_mods.jsonl'),('vgm','hits_vgm.jsonl'),('joshw','hits_joshw.jsonl'),('gax','hits_gax.jsonl'),('mods','s23_mods.jsonl'),('vgm','s23_vgm.jsonl'),('joshw','s23_joshw.jsonl'),('joshw','hits_n64.jsonl')):
        try:
            for l in open(f):
                r=json.loads(l)
                for h in r.get('hits',[]):
                    if not h.get('full'): continue
                    h['src']=src; h['d']=norm_date(h,src); H.append(h)
        except FileNotFoundError: pass
    return H
if __name__=='__main__':
    H=load(); thr=float(sys.argv[1]) if len(sys.argv)>1 else None
    by=collections.defaultdict(list)
    for h in H:
        if h['score']>=(thr or guard[h['target']]): by[h['target']].append(h)
    for t in sorted(NAMES):
        L=sorted(by[t],key=lambda h:(h['d'],-h['score']))
        best=max(by[t],key=lambda h:h['score']) if by[t] else None
        print(f"\n## {t} {NAMES[t]} guard={guard[t]:.3f} n={len(L)}")
        for h in L[:4]: print('  earliest',h['d'],h['score'],h['src'],h['path'][:90],'|',h['sample'][:40],'st=%.3f'%h['stretch'])
        if best: print('  best    ',best['d'],best['score'],best['src'],best['path'][:90],'|',best['sample'][:40])
