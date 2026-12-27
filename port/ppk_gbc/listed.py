import glob,sys,json
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0]=[ROOT+'/port/gun_arr',ROOT+'/tools/trace',ROOT+'/port/kceo_sf',ROOT+'/port/kceo_rip']
import transcribe_all as TA
from rom3 import S,G
if __name__=='__main__':
    o={k:[dict(id=s['song_id'],label=s['label'],sec=s['seconds'],mg=s['minigsf']) for s in TA.songs_of(glob.glob(S+p)[0],None)] for k,p in G.items()}
    json.dump(o,open('listed.json','w'),indent=0); print({k:(len(v),v[0]['id'],v[-1]['id']) for k,v in o.items()})
