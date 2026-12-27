import sys,arr,voices,ref
def P(m): return 'C C#D D#E F F#G G#A A#B '[2*(m%12):2*(m%12)+2].strip()+str(m//12-1)
k,p=sys.argv[1],int(sys.argv[2]); a,b=int(sys.argv[3]),int(sys.argv[4])
r=voices.load(k,ref.ids(k,p)); o=arr.arrange(k,p); print(k,p,'loop',r.loop,'end',r.end,'tempo',r.tempo[:3],'sel',[tuple(x) for x in zip(*o.sel)][:24] if o.sel and isinstance(o.sel[0],list) else o.sel)
print('in ',{t:len(N) for t,N in r.tr.items()},'lag',r.lag)
for t in sorted(r.tr): print('  %-5s'%t,r.tr[t][0].sec[:9].ljust(9),' '.join('%d:%s/%d'%(n.t,P(round(n.midi)),round(n.net or 0)) for n in r.tr[t] if a<=n.t<b))
for c in('sq2','sq1','wave'): print('  >%-5s'%c,' '.join('%d:%s/%d%s'%(e.t,P(e.n+(24 if c=='wave' else 36)),e.vol,'' if e.src[:2]!='fi' else 'f') for e in o.tr[c] if a<=e.t<b))
