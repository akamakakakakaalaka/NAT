"""polite fetch: one set at a time with pauses; python3 fetch.py want.txt (index numbers)"""
import json,sys,os,time,random,subprocess,urllib.parse
L=json.load(open('snes_index.json')); W=[int(x) for x in open(sys.argv[1]).read().split()]; os.makedirs('rips',exist_ok=True); bad=0
for i in W:
    o='rips/%d.7z'%i
    if os.path.exists(o) and os.path.getsize(o)>1000: continue
    u='https://spc.joshw.info/%s/%s'%(L[i]['dir'],L[i]['href']); r=subprocess.run(['curl','-sS','-L','--max-time','120','-A','Mozilla/5.0','-o',o+'.part','-w','%{http_code}',u],capture_output=True,text=True)
    if r.stdout.strip()=='200' and subprocess.run(['7z','t',o+'.part'],capture_output=True).returncode==0: os.rename(o+'.part',o); bad=0; print(i,L[i]['name'],os.path.getsize(o),flush=True)
    else:
        print('FAILED',i,L[i]['name'],r.stdout,r.stderr.strip()[:100],flush=True); bad+=1
        if bad>=4: print('stopping: four failures in a row'); break
    time.sleep(random.uniform(1.8,3.2))
print('done')
