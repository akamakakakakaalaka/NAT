import sys, soundfile as sf, numpy as np, librosa
a,sr=sf.read(sys.argv[1]); b,_=sf.read(sys.argv[2]); n=min(len(a),len(b)); a=a[:n].mean(1); b=b[:n].mean(1)
ca=librosa.feature.chroma_stft(y=a,sr=sr,hop_length=2048); cb=librosa.feature.chroma_stft(y=b,sr=sr,hop_length=2048)
m=(ca.sum(0)>0.1)&(cb.sum(0)>0.1)
cs=[np.dot(ca[:,i],cb[:,i])/np.linalg.norm(ca[:,i])/np.linalg.norm(cb[:,i]) for i in np.nonzero(m)[0]]
ea=np.sqrt(np.convolve(a**2,np.ones(1600)/1600,'same'))[::800]; eb=np.sqrt(np.convolve(b**2,np.ones(1600)/1600,'same'))[::800]
print('chroma %.3f  env corr %.3f'%(np.mean(cs), np.corrcoef(ea,eb)[0,1]))
