"""checks the MIDI files: hanging or doubled notes, notes before a program, drum keys outside 27-87: midicheck.py <build dir>"""
import sys,glob,os,mido,collections
D=sys.argv[1]; bad=collections.Counter(); n=0; hi=0; big=0; ch=collections.Counter(); errs=[]
for p in glob.glob(D+'/*/MIDI/*.mid'):
    try: m=mido.MidiFile(p)
    except Exception as e: errs.append((p,repr(e))); continue
    n+=1; prog={}; bank={}; on=collections.Counter(); used=set()
    for t in m.tracks:
        on=collections.Counter(); now=0
        for x in t:
            now+=x.time
            if x.type=='note_on' and x.velocity:
                used.add(x.channel)
                if x.channel!=9 and x.channel not in prog: bad['note before program']+=1
                if x.channel==9 and not 27<=x.note<=87: bad['drum key outside 27-87']+=1
                if x.channel==9: bad['drum notes']+=1
                on[(x.channel,x.note)]+=1
                if on[(x.channel,x.note)]>1: bad['double note']+=1
            elif x.type in('note_off','note_on'): on[(x.channel,x.note)]-=1; bad['stray off']+=on[(x.channel,x.note)]<0; on[(x.channel,x.note)]=max(0,on[(x.channel,x.note)])
            elif x.type=='program_change': prog[x.channel]=x.program
        bad['hanging note']+=sum(on.values())
    ch[len(used)]+=1
print(n,'files',dict(bad),'channels',sorted(ch.items()),'unreadable',errs[:5])
