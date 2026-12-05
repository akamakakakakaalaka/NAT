import struct,sys,numpy as np
def chunks(b,o,end):
    while o<end:
        cid=b[o:o+4]; n=struct.unpack_from('<I',b,o+4)[0]; yield cid,o+8,n; o+=8+n+(n&1)
def read(path):
    b=open(path,'rb').read(); out={}
    for cid,o,n in chunks(b,12,len(b)):
        lt=b[o:o+4]
        for c2,o2,n2 in chunks(b,o+4,o+n): out[(lt,c2)]=b[o2:o2+n2]
    pdta={k[1]:v for k,v in out.items() if k[0]==b'pdta'}
    smpl=np.frombuffer(out[(b'sdta',b'smpl')],'<i2')
    shdr=[]
    for i in range(0,len(pdta[b'shdr'])-46,46):
        r=pdta[b'shdr'][i:i+46]; name=r[:20].split(b'\0')[0].decode('latin1')
        s,e,ls,le,rate=struct.unpack_from('<5I',r,20); pitch,corr=r[40],struct.unpack_from('<b',r,41)[0]
        shdr.append(dict(name=name,start=s,end=e,ls=ls,le=le,rate=rate,root=pitch,corr=corr))
    def recs(k,fmt,sz): d=pdta[k]; return [struct.unpack_from(fmt,d,i) for i in range(0,len(d),sz)]
    phdr=[(r[:20].split(b'\0')[0].decode('latin1'),)+struct.unpack_from('<3H',r,20) for r in [pdta[b'phdr'][i:i+38] for i in range(0,len(pdta[b'phdr']),38)]]
    pbag=recs(b'pbag','<2H',4); pgen=recs(b'pgen','<2H',4)
    inst=[(r[:20].split(b'\0')[0].decode('latin1'),struct.unpack_from('<H',r,20)[0]) for r in [pdta[b'inst'][i:i+22] for i in range(0,len(pdta[b'inst']),22)]]
    ibag=recs(b'ibag','<2H',4); igen=recs(b'igen','<2H',4)
    return dict(smpl=smpl,shdr=shdr,phdr=phdr,pbag=pbag,pgen=pgen,inst=inst,ibag=ibag,igen=igen,info={k[1]:v for k,v in out.items() if k[0]==b'INFO'})
def presets(d):
    """preset -> list of (instrument, [zones: dict(sample, keyrange, gens)])"""
    res=[]
    P=d['phdr']
    for i in range(len(P)-1):
        name,prog,bank,bi=P[i]; bj=P[i+1][3]; insts=[]
        for z in range(bi,bj):
            g0,g1=d['pbag'][z][0],d['pbag'][z+1][0]
            gens={op:amt for op,amt in d['pgen'][g0:g1]}
            if 41 in gens: insts.append((gens[41],gens))
        out=[]
        for ii,pg in insts:
            iname,ib=d['inst'][ii]; ie=d['inst'][ii+1][1]; zones=[]
            for z in range(ib,ie):
                g0,g1=d['ibag'][z][0],d['ibag'][z+1][0]
                gens={op:amt for op,amt in d['igen'][g0:g1]}
                if 53 in gens: zones.append(dict(sample=gens[53],kr=(gens.get(43,0x7F00)&0xFF,gens.get(43,0x7F00)>>8),gens=gens))
            out.append(dict(inst=iname,pgens=pg,zones=zones))
        res.append(dict(name=name,prog=prog,bank=bank,insts=out))
    return res
if __name__=='__main__':
    d=read(sys.argv[1])
    print({k:v[:80] for k,v in d['info'].items()})
    print(len(d['shdr'])-1,'samples',len(d['phdr'])-1,'presets', len(d['smpl']),'frames')
    for p in presets(d):
        print(f"{p['bank']:3d}:{p['prog']:3d} {p['name']:22s}", [(z['sample'],d['shdr'][z['sample']]['name']) for i in p['insts'] for z in i['zones']][:6])
