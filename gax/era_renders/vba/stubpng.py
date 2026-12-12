# Replace utilWritePNGFile's body with a stub (old libpng internals don't compile on libpng 1.6).
import sys,re
p=sys.argv[1]; s=open(p,encoding='latin1').read()
m=re.search(r'bool utilWritePNGFile\([^)]*\)\s*\{',s)
if m:
    i=m.end(); d=1
    while d: d+= {'{':1,'}':-1}.get(s[i],0); i+=1
    s=s[:m.end()]+' return false; }'+s[i:]
s=re.sub(r'#include\s*[<"]png\.h[>"]','',s)
open(p,'w',encoding='latin1').write(s)
