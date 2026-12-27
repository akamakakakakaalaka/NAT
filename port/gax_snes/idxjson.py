import re,glob,html,urllib.parse,json,os
L=[]
for f in sorted(glob.glob('idx/*.html')):
    b=os.path.basename(f)[:-5]
    if b=='index': continue
    s=open(f,encoding='utf-8',errors='replace').read()
    for h,d,z in re.findall(r'<a href="([^"?/][^"]*\.(?:7z|zip|rar))">.*?</a></td>.*?<td align="right">([^<]*)</td>.*?<td align="right">\s*([^<]*)</td>',s,re.S)+re.findall(r'<a href="([^"?/][^"]*\.(?:7z|zip|rar))">[^<]*</a>\s+(\S+ \S+)\s+(\S+)',s):
        n=html.unescape(urllib.parse.unquote(html.unescape(h))); L.append(dict(dir=b,href=html.unescape(h),name=n,size=z.strip()))
json.dump(L,open('snes_index.json','w'),ensure_ascii=False,indent=0); print(len(L),L[0],L[700])
t=0
for x in L:
    z=x['size']; t+=float(z[:-1])*(1 if z[-1]=='K' else 1024) if z[-1:] in 'KM' else 0
print(round(t/1024),'MB in all')
