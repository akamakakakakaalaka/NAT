import tempo,audio,json,sys
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
    J=[('3',i+1) for i in range(46) if audio.L['3'][i]['sec']<=9]
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(tempo.one,J))
    json.dump(R,open('tempo_3s.json','w'))
    for r in R: print(r)
