import sys, pickle, json, collections, numpy as np
sys.path.insert(0,'.'); import songstats
P=pickle.load(open('pal_all.pkl','rb')); T=json.load(open('probe/tune.json')); PT=pickle.load(open('pal_tune_fixed.pkl','rb'))
def dump(game, file, rows_show=0):
    s=next(s for s in P[game]['songs'] if s['file']==file); iset=s['instruments']
    print('==',game,file,'chans',len(s['chans']),'rows/pat',s['rows'],'pats',s['patterns'],'loop',s['loop'],'vol',hex(s['volume']),'rate',s['rate'])
    order=[[p['off'] for p in ch] for ch in s['chans']]
    print(' distinct patterns per channel', [len(set(o)) for o in order], 'transposes', [sorted({p['transpose'] for p in ch}) for ch in s['chans']])
    for c,ch in enumerate(s['chans']):
        ins=collections.Counter(); fx=collections.Counter(); offs=0; vols=collections.Counter(); n=0
        for p in ch:
            for r in (p['rows'] or []):
                if r[1]=='note' and r[2]==1: offs+=1
                elif r[1]=='note': ins[r[3]]+=1; n+=1
                if r[4]: fx[r[4]]+=1
                if r[4]==12: vols[r[5]]+=1
        def nm(i):
            k=f"{game}|{iset:x}|{i}"; t=T.get(k); x=P[game]['inst'].get((iset,i)); 
            return f"{i}(t={'%.1f'%t if t is not None else ('~%.1f'%(PT[k]+68) if PT.get(k) is not None else 'perc')},{'L' if x and x['samples'][0]['loop_end'] else '1'},e{len(x['envelope']['points']) if x else 0}{'s' if x and x['envelope']['sustain']!=255 else ''}{',v' if x and any(x['vib']) else ''})"
        print(f' ch{c}: notes {n} offs {offs} ins', {nm(i):k for i,k in ins.most_common(6)}, 'fx', dict(fx.most_common(6)), 'C', dict(vols.most_common(4)))
    if rows_show:
        R=s['rows']
        for pi in range(min(rows_show, s['patterns'])):
            print(' pattern',pi)
            grid=[['.. .. ....']*len(s['chans']) for _ in range(R)]
            for c,ch in enumerate(s['chans']):
                p=ch[pi]
                for r in (p['rows'] or []):
                    grid[r[0]][c]=f"{('%3d'%r[2]) if r[2] else ' --'} {r[3] if r[3] is not None else '':>3} {r[4]:X}{r[5]:02X}" if r[1]=='note' else f"        {r[4]:X}{r[5]:02X}"
            for r in range(R): print('  %02d | '%r + ' | '.join('%-14s'%x for x in grid[r]))
dump(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv)>3 else 0)
