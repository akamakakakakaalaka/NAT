"""download a USF set by name fragment, save swapped ROM/RAM to n64/insp/<tag>.rom/.ram (scratchpad only)"""
import sys,json,subprocess,tempfile,shutil,re
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
import scanlib, n64survey as sv
items=[x for x in json.load(open(S+'/cat/usf.json')) if x['path'].endswith('.7z') and 'zzz_old' not in x['path']]
for frag,tag in zip(sys.argv[1::2],sys.argv[2::2]):
    it=[x for x in items if frag.lower() in x['path'].lower()][0]
    t=tempfile.mkdtemp(dir=S+'/tmp')
    scanlib.fetch(it['href'],t+'/a.7z'); subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
    rom,ram,tags,nm=sv.load_set(t+'/x')
    open(f'{S}/n64/insp/{tag}.rom','wb').write(rom); open(f'{S}/n64/insp/{tag}.ram','wb').write(ram)
    print(tag,it['path'][:60],len(rom),len(ram)); shutil.rmtree(t,ignore_errors=True)
