import os; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys, re, glob, os, json, collections
sys.path.insert(0,ROOT + '/port/ghx_gax'); import gax3
SP=os.environ.get('GAX_SP', 'work')
libs=[l for d in ('gaxrom/sets','gaxrom/fix','gax/sets2','gaxsim/jw') for l in glob.glob(SP+'/'+d+'/**/*.gsflib',recursive=True)]
out=[]
for l in libs:
    try: rom=gax3.load_lib(l)
    except Exception as e: continue
    v=re.search(rb'GAX Sound Engine v?([0-9.]+[A-Za-z]?)',rom)
    minis=len(glob.glob(glob.escape(os.path.dirname(l))+'/*.minigsf'))
    out.append(dict(lib=l, dir=os.path.basename(os.path.dirname(l)), ver=v.group(1).decode() if v else None, size=len(rom), minis=minis))
json.dump(out,open('index.json','w'),indent=0)
print(len(out)); print(collections.Counter(o['ver'] for o in out).most_common())
