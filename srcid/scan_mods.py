import json,re,subprocess,struct,numpy as np,sys
sys.path.insert(0,''+__import__('os').environ.get('SRCID_DIR','.')+''); import scanlib
B=''+__import__('os').environ.get('SRCID_DIR','.')+'/modsmp'
def extract(f,item):
    r=subprocess.run([B,f],capture_output=True,timeout=120); b=r.stdout; o=0; out=[]
    while o<len(b):
        e=b.index(b'\n',o); name,ln,c5,flg,lps,lpe=b[o:e].decode('latin1').split('\t'); ln=int(ln); o=e+1
        out.append((name,np.frombuffer(b[o:o+4*ln],np.float32))); o+=4*ln
    g=item['path'].split('/')[1]; m=re.search(r'\((.*?),\s*(\d{4}|19xx)\)',g)
    return out,dict(game=g,platform=m and m.group(1),year=m and m.group(2))
if __name__=='__main__':
    items=json.load(open('cat/gamemods.json'))
    scanlib.run(items,extract,'hits_mods.jsonl',2)
