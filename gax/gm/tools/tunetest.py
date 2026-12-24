"""plays every pitched preset of the fonts at three keys and measures the pitch: tunetest.py <dir> <k>/<n> [game]"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,json,subprocess,tempfile,time,numpy as np; sys.path[:0]=[GM,GAX,os.path.dirname(os.path.abspath(__file__))]; import mido,pitch as P,soundfile as sf
S=os.environ.get('GM_WORK','.'); ON=.7; GAP=.35; SR=22050
def run(d,part,only=None):
    a,b=map(int,part.split('/')); out=[]
    for g in [os.path.basename(p)[:-4] for p in sorted(glob.glob(S+'/use/*.pkl'))][a::b]:
        f='%s/%s/meta.json'%(d,g)
        if only and only.lower() not in g.lower() or not os.path.exists(f): continue
        M=json.load(open(f)); J=[]
        for r in M['rows']:
            if r['kind'] not in('sample','macro') or r['pk'] not in('note','var') or not r['ok'] or r['cls']>=113: continue
            lo,hi=r['keys']; ks=sorted({lo,int(round(r['med'])),hi}) if r['n'] else [int(round(r['med']))]
            for k in ks:
                if 24<=k<=108: J.append((r,k))
        m=mido.MidiFile(ticks_per_beat=480); t=mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo',tempo=500000)); gap=int(GAP*960); on=int(ON*960)
        for r,k in J:
            b_,p_=r['slot']; t.append(mido.Message('control_change',control=0,value=b_,time=gap)); t.append(mido.Message('program_change',program=p_)); t.append(mido.Message('note_on',note=k,velocity=110)); t.append(mido.Message('note_off',note=k,time=on)); t.append(mido.Message('control_change',control=120,value=0,time=0))
        w=tempfile.mktemp('.wav',dir=S+'/tmp'); q=w[:-4]+'.mid'; m.save(q); subprocess.run(['fluidsynth','-ni','-R','0','-C','0','-g','0.5','-r',str(SR),'-F',w,'%s/%s/%s GM.sf2'%(d,g,g),q],capture_output=True); y,_=sf.read(w,dtype='float32',always_2d=True); y=y.mean(1); os.remove(w); os.remove(q)
        for i,(r,k) in enumerate(J):
            x=y[int((GAP+i*(GAP+ON))*SR):][:int(ON*SR)]; pk=np.abs(x).max() if len(x) else 0
            if pk<1e-4: out.append(dict(g=g,name=r['name'],slot=r['slot'],ent=r['ent'],macro=r['macro'],k=k,n=r['n'],silent=1)); continue
            a0=int(.06*SR); e=np.where(np.abs(x)>pk*.05)[0][-1]; s=x[a0:max(a0+1200,min(e,a0+int(.5*SR)))]; per,c=P.periods(s,SR)
            v=None if per is None else 69+12*np.log2(SR/per/440)-k; out.append(dict(g=g,name=r['name'],cls=r['cls'],slot=r['slot'],ent=r['ent'],macro=r['macro'],k=k,n=r['n'],d=None if v is None else round(float(v),2),c=round(float(c),2),pk=round(float(pk),3),clear=r['clear']))
    json.dump(out,open(S+'/logs/tune_%d.json'%a,'w'))
if __name__=='__main__':
    if sys.argv[1]!='show': run(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)
    else:
        R=[x for p in glob.glob(S+'/logs/tune_*.json') for x in json.load(open(p))]; ok=[x for x in R if x.get('d') is not None and x['c']>.8 and x['clear']>.8]; cents=np.array([100*(x['d']-12*round(x['d']/12)) for x in ok]); print(len(R),'notes played',sum('silent' in x for x in R),'silent',len(ok),'with a clear pitch; within 10 cents %.1f %%, 25 %.1f, 50 %.1f; median error %.1f'%tuple([100*(np.abs(cents)<q).mean() for q in (10,25,50)]+[np.median(np.abs(cents))]))
        for x in R:
            if 'silent' in x: print('SILENT',x)
        for x,c in sorted(zip(ok,cents),key=lambda z:-abs(z[1])*(1+(z[0]['n']>0)*3))[:int(sys.argv[2]) if len(sys.argv)>2 else 60]: print('%s%d %-20s %s key %d n%d off %+.0f cents (%+.1f) c%.2f %s'%('M' if x['macro'] else '#',x['ent'],x['name'],x['slot'],x['k'],x['n'],c,x['d'],x['c'],x['g'][:26]))
