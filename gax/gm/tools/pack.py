"""one zip per game: soundfont, sound list, MIDI folder -> pack.py <build dir> <zip dir>"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import sys,os,glob,zipfile
src,dst=sys.argv[1:3]; os.makedirs(dst,exist_ok=True); tot=0; n=0
for d in sorted(glob.glob(glob.escape(src)+'/*/')):
    g=os.path.basename(d.rstrip('/')); f=[d+g+' GM.sf2',d+g+' sound list.txt']; m=sorted(glob.glob(glob.escape(d)+'MIDI/*.mid')); o='%s/%s GM.zip'%(dst,g)
    if not all(map(os.path.exists,f)) or not m: print('INCOMPLETE',g); continue
    with zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in f+m: z.write(p,g+'/'+os.path.relpath(p,d))
    s=os.path.getsize(o); tot+=s; n+=1
    if s>95e6: print('BIG',g,s)
print(n,'zips',round(tot/1e6),'MB')
