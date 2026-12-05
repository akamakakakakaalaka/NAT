import sys,numpy as np,collections
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
import n64banks as nb
def refs(buf,targets,base=0x80000000):
    w=np.frombuffer(buf[:len(buf)//4*4],'>u4')
    out=collections.defaultdict(list)
    tset={base|t:t for t in targets}
    idx=np.where(np.isin(w,np.array(list(tset),np.uint32)))[0]
    for i in idx: out[tset[int(w[i])]].append(i*4)
    return out
for tag in sys.argv[1:]:
    rom=open(f'{S}/n64/insp/{tag}.rom','rb').read(); ram=open(f'{S}/n64/insp/{tag}.ram','rb').read()
    print('=====',tag,len(rom),len(ram))
    for buf,src in ((ram,'ram'),(rom,'rom')):
        bk=nb.books_any(buf); print(src,'books',len(bk),'npred',collections.Counter(b['npred'] for b in bk).most_common(4))
        if not bk: continue
        # header pattern before rows
        hdr=collections.Counter(buf[b['rows']-8:b['rows']].hex() for b in bk); print('  8 bytes before rows:',hdr.most_common(4))
        if src=='ram':
            tg=[p for b in bk for p in b['ptrs']]
            R=refs(buf,tg); print('  books referenced by KSEG0 ptr:',len({t for t in R}),'of',len(bk),'ptr kinds',collections.Counter(min(b['ptrs'],key=lambda p:abs(p-t))-b['rows'] for t in R for b in bk if t in b['ptrs']))
            shown=0
            for t,locs in list(R.items())[:3]:
                for L in locs[:1]:
                    print('   ref to',hex(t),'at',hex(L)); 
                    for o in range(L-24,L+12,4): print('     ',hex(o),buf[o:o+4].hex(), '<-' if o==L else '')
