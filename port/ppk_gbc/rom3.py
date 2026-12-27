import sys,glob,struct,re,os
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0]=[ROOT+'/tools/trace']
from psf import load
S=os.environ.get('PPK_SETS','sets')+'/'
G={'3':'Power Pro Kun Pocket 3*','4':'Power Pro Kun Pocket 4*','5':'Power Pro Kun Pocket 5*','6':'Power Pro Kun Pocket 6*','7':'Power Pro Kun Pocket 7*','12':'Power Pro Kun Pocket 1&2*','D':'Pawa Poke Dash*'}
if __name__=='__main__':
  for k,p in G.items():
      d=glob.glob(S+p)[0]; lib=glob.glob(glob.escape(d)+'/*.gsflib')[0]
      r=load(lib)[2]; open('gba%s.bin'%k,'wb').write(r); print(k,lib.split('/')[-1],len(r))
