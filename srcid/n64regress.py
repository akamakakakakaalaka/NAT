import sys,json,collections; sys.path.insert(0,'.')
import importlib, n64banks as nb
base=json.load(open('n64/regress_base.json'))
for t in sys.argv[1:] or base:
    rom=open(f'n64/insp/{t}.rom','rb').read(); ram=open(f'n64/insp/{t}.ram','rb').read()
    r=nb.n64_exact2(rom,ram); u=len({x[:4096].tobytes() for _,x,_ in r})
    lay=dict(collections.Counter(m['layout'] for _,_,m in r)); b=base.get(t,{})
    flag='' if u>=b.get('uniq',0) else '  <-- REGRESSION'
    print(f"{t:8s} before {b.get('uniq')} {b.get('lay')}  after {u} {lay}{flag}",flush=True)
