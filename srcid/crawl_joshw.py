import re,sys,json,subprocess,html,urllib.parse
from concurrent.futures import ThreadPoolExecutor
def get(u):
    for t in range(4):
        r=subprocess.run(['curl','-s','-f','-m','90',u],capture_output=True)
        if r.returncode==0: return r.stdout.decode('utf8','replace')
    print('FAIL',u,file=sys.stderr); return ''
def crawl(host):
    root=f'https://{host}/'; files=[]; todo=[root]
    with ThreadPoolExecutor(4) as ex:
        while todo:
            pages=list(ex.map(get,todo)); nt=[]
            for u,p in zip(todo,pages):
                for m in re.finditer(r'<a href="([^"?][^"]*)">[^<]*</a>\s+(\S+ \S+)\s+(\S+)',p):
                    h=html.unescape(m.group(1))
                    if h.startswith('/') or h.startswith('..'): continue
                    full=urllib.parse.urljoin(u,h)
                    if h.endswith('/'): nt.append(full)
                    else: files.append(dict(path=urllib.parse.unquote(full[len(root):]),href=full,size=m.group(3).strip()))
            todo=nt; print(host,len(files),len(todo),flush=True)
    return files
if __name__=='__main__':
    for h in sys.argv[1:]:
        json.dump(crawl(h),open(f'cat/{h.split(".")[0]}.json','w'))
