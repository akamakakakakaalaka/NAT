import sys,json,pickle,collections,numpy as np,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'.')
import match, deep, refetch
T={t.i:t for t in match.TARGETS}
files=[('mods','hits_mods.jsonl'),('vgm','hits_vgm.jsonl'),('joshw','hits_joshw.jsonl'),('n64','hits_n64.jsonl')]
def find(src,frag,tgt):
    best=None
    for l in open(dict(files)[src]):
        if frag not in l: continue
        r=json.loads(l)
        if frag not in r['_path']: continue
        for h in r.get('hits',[]):
            if h['target']==tgt and (best is None or h['score']>best['score']): best=dict(h,src=src,_path=r['_path'])
    return best
cases=[('mods','BreakQuest',0,'pos'),('mods','Snakes (Amiga',18,'pos'),('mods','Chaos engine',18,'pos'),('joshw','Super Mario World [',21,'pos'),
       ('mods','Pang (Amiga',16,'neg'),('mods','Ishar 3',0,'neg'),('mods','Escape from Colditz',6,'neg'),
       ('joshw','Dokapon',16,'?'),('joshw','Thousand Arms',8,'?'),('joshw','Turf Hero',17,'?'),('joshw','Newman Haas',14,'?')]
F0={i:(json.load(open('sbm/info.json'))[i]['f0']) for i in T}
for src,frag,tgt,lab in cases:
    h=find(src,frag,tgt)
    if not h: print('no hit',frag); continue
    smp,x=refetch.get(h)
    if x is None: print('no audio',frag); continue
    o,_=deep.compare(T[tgt],x,h['stretch'],F0.get(tgt) if json.load(open('sbm/info.json'))[tgt]['voiced']>0.5 else None)
    print(f"{lab:3s} {frag[:18]:18s} T{tgt:<2d} scan={h['score']:.3f} ncc={o['ncc']:.3f} raw={o['raw']:.3f} common={o['common']:.3f} hp={o["detail_hp"]:.3f} ap={o.get("detail_ap","-")} apsh={o.get("aperiodic_share","-")} cv={o["fir_cv_snr_db"]:5.1f} ecv={o["env_fit_cv_snr_db"]:5.1f} floor={o['tgt_8bit_floor_db']:.1f} env={o['env_corr']} ev={len(o['events'])} cover={o['cover']} edge={o['cand_edge_tgt']} bits={o['cand_bits']} -> {o['verdict']}")
