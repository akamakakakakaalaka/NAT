"""run the exact pipeline on every set that previously needed the approximate fallback; report and dump strings near codebooks"""
import sys,json,subprocess,tempfile,shutil,collections,re; sys.path.insert(0,'.')
import scanlib, n64survey as sv, n64banks as nb
prev={json.loads(l)['_path']:json.loads(l) for l in open('hits_n64.jsonl')}
items={ 'usf/'+x['path']:x for x in json.load(open('cat/usf.json')) if x['path'].endswith('.7z') and 'zzz_old' not in x['path']}
todo=[p for p,r in prev.items() if any(k.startswith('approx') for k in (r.get('layouts') or {}))]
out=open('n64/batch2.jsonl','w')
for p in todo:
    it=items[p]; t=tempfile.mkdtemp(dir='tmp')
    try:
        scanlib.fetch(it['href'],t+'/a.7z'); subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
        rom,rams,tags,nm=sv.load_states(t+'/x')
        ram=rams[0] if rams else b''
        r=nb.n64_exact2(rom,ram); lay=collections.Counter(m['layout'] for _,_,m in r)
        strs=collections.Counter()
        for buf in (rom,ram):
            for b in nb.books_any(buf)[:400]:
                seg=buf[max(0,b['rows']-0x200):b['rows']]
                for m in re.finditer(rb'[ -~]{6,}',seg): strs[m.group().decode()]+=1
        rec=dict(path=p,exact=len(r),layouts=dict(lay),books_rom=len(nb.books_any(rom)),books_ram=len(nb.books_any(ram)),states=len(rams),strings=strs.most_common(6))
    except Exception as e: rec=dict(path=p,error=repr(e)[:200])
    finally: shutil.rmtree(t,ignore_errors=True)
    out.write(json.dumps(rec)+'\n'); out.flush()
    print(re.sub(r'\s*[\[(].*','',p.split('/')[-1])[:34], rec.get('exact'),rec.get('layouts'),'books',rec.get('books_rom'),rec.get('books_ram'),rec.get('strings',[])[:3],flush=True)
