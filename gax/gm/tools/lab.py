"""my labels: lab.py <file with 'id:class[/alt...][shift][?]' or 'id@note:class' items>; classes 0-127, NNN.B, d0-d127, phNN or words -> logs/labels.json keyed by sample hash / macro key"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import sys,json,pickle,os,re,hashlib
S=os.environ.get('GM_WORK','.'); F=S+'/logs/labels.json'
def key(e): return 'M'+hashlib.sha1(repr(e['key'][2:]).encode()+repr([x['h'] for x in e['uses'][:1]]).encode()).hexdigest()[:16] if e['key'][0]=='M' else e['uses'][0]['h']
def keys(e):
    """every key under which this sound is stored"""
    return [key(e)] if e['key'][0]=='M' else sorted({x['h'] for x in e['uses']})
WORDS={'sine','saw','sqr','pul','tri','vox','dloop','mloop','sfx','out','ask'}
def parse(c):
    if c in WORDS or re.fullmatch(r'ph\d+',c): return c
    if re.fullmatch(r'\d+\.\d+',c): a,b=map(int,c.split('.')); assert 0<=a<=127 and 0<=b<=127; return c
    if re.fullmatch(r'd\d+',c): v=int(c[1:]); assert 0<=v<=127; return 128+v
    v=int(c); assert 0<=v<=127; return v
def load(): return json.load(open(F)) if os.path.exists(F) else {}
def name(r):
    """a label record as it is typed"""
    f=lambda c: c if isinstance(c,str) else 'd%d'%(c-128) if c>127 else str(c)
    s='/'.join(f(c) for c in r['c']); s+=('=%g'%r['midi'] if r.get('midi') else '%+g'%r['rot'] if r.get('rot') else '')+'?'*r['doubt']
    return s+''.join(' @%s:%s'%(k,'/'.join(map(f,v))) for k,v in (r.get('at') or {}).items())
def put(E,L,text,by='single'):
    n=ch=0
    for tok in re.split(r'[\s,]+',re.sub(r'#.*','',text)):
        if not tok: continue
        a=re.fullmatch(r'(\d+)@(-?\d+):([a-z0-9/.]+)(\?*)',tok); m=re.fullmatch(r'(\d+):([a-z0-9/.]+)([+-]\d+(?:\.\d+)?|=\d+(?:\.\d+)?)?(\?*)',tok)
        if a:
            for k in keys(E[int(a[1])]): L[k].setdefault('at',{})[a[2]]=[parse(x) for x in a[3].split('/')]
            n+=1; continue
        if not m: print('cannot read',tok); sys.exit(1)
        e=E[int(m[1])]; r=dict(c=[parse(x) for x in m[2].split('/')],doubt=len(m[4]),rot=float(m[3]) if m[3] and m[3][0]!='=' else 0,midi=float(m[3][1:]) if m[3] and m[3][0]=='=' else 0,by=by)
        for k in keys(e):
            q=L.get(k)
            if q and q.get('at'): r['at']=q['at']
            if q and (q['c'],q.get('rot',0),q.get('midi',0))!=(r['c'],r['rot'],r['midi']): ch+=1
            L[k]=dict(r)
        n+=1
    return n,ch
if __name__=='__main__':
    E=pickle.load(open(S+'/logs/ents.pkl','rb')); L=load(); t=open(sys.argv[1]).read() if os.path.exists(sys.argv[1]) else ' '.join(sys.argv[1:]); n,ch=put(E,L,t); json.dump(L,open(F,'w')); open(S+'/logs/review.txt','a').write('single %s\n'%' '.join(t.split()))
    have=sum(all(k in L for k in keys(e)) for e in E); print(n,'read,',ch,'changed;',have,'of',len(E),'sounds labelled')
def pitch_at(r,e,u):
    """an absolute label pitch holds for the middle key of the use with the most notes; other uses read the recording at another rate"""
    import math; f=max((x['u'] for x in e['uses']),key=lambda u:u['n']).get('fs'); return r['midi']+(12*math.log2(u['fs']/f) if f and u.get('fs') else 0)
