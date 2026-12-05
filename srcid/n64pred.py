import numpy as np
def predictor_rows(buf,tol=3):
    """positions (2-aligned) of 16 s16 big-endian values forming one order-2 VADPCM predictor (rows for x[-2], x[-1])"""
    n=len(buf)//2*2; v=np.frombuffer(buf[:n],'>i2').astype(np.int64); N=len(v)-16
    if N<=0: return np.zeros(0,int)
    c0=[v[j:j+N] for j in range(8)]; c1=[v[8+j:8+j+N] for j in range(8)]
    a2=c0[0]/2048.; a1=c1[0]/2048.
    ok=(np.abs(c1[0])>64)&(np.abs(c1[0])<8192)&(np.abs(c0[0])<4096)&(c0[0]!=0)
    # row x[-1]: c1[1]=a1*c1[0]+a2*2048 ; c1[j]=a1*c1[j-1]+a2*c1[j-2]
    e=np.abs(c1[1]-(a1*c1[0]+a2*2048)); ok&=e<=tol+0.01*np.abs(c1[1])
    for j in range(2,8):
        ok&=np.abs(c1[j]-(a1*c1[j-1]+a2*c1[j-2]))<=tol+0.01*np.abs(c1[j])
    ok&=np.abs(c0[1]-a1*c0[0])<=tol+0.01*np.abs(c0[1])
    for j in range(2,8):
        ok&=np.abs(c0[j]-(a1*c0[j-1]+a2*c0[j-2]))<=tol+0.01*np.abs(c0[j])
    return np.nonzero(ok)[0]*2
