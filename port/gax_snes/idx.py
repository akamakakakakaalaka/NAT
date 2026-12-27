import urllib.request,time,re,os,ssl,subprocess
for d in ['0-9']+list('abcdefghijklmnopqrstuvwxyz')+['zzz_prototypes','zzz_unlicensed']:
    f=d+'.html'
    if os.path.exists(f): continue
    subprocess.run(['curl','-sS','-m','60','-o',f,'https://spc.joshw.info/%s/'%d],check=True); time.sleep(1.5)
