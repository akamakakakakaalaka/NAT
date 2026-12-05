import json,sys,urllib.request,urllib.parse,time
from concurrent.futures import ThreadPoolExecutor
API='https://chiptune.app/api/browse?path='
def ls(p):
    for t in range(5):
        try:
            import subprocess
            r=subprocess.run(['curl','-s','-f','-m','60',API+urllib.parse.quote(p)],capture_output=True)
            if r.returncode==0: return json.loads(r.stdout)
            raise IOError(r.returncode)
        except Exception as e: time.sleep(2*(t+1))
    print('FAIL',p,file=sys.stderr); return []
def crawl(root,skip=()):
    files=[]; todo=[root]
    with ThreadPoolExecutor(4) as ex:
        while todo:
            res=list(ex.map(ls,todo)); todo=[]
            for d in res:
                for e in d:
                    if e['type']=='directory':
                        if not any(s in e['path'] for s in skip): todo.append(e['path'])
                    else: files.append(dict(path=e['path'],href=e['href'],size=e.get('size')))
            print(root,len(files),len(todo),flush=True)
    return files
if __name__=='__main__':
    root=sys.argv[1]; out=sys.argv[2]
    json.dump(crawl(root,skip=('- Arranged -',)),open(out,'w'))
