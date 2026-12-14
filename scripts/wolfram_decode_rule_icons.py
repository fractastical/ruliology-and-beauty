from PIL import Image; import numpy as np, json, sys
a=np.array(Image.open(sys.argv[1]).convert("RGB")).astype(float)
X0=[512,551.5,591,630.5,670,709,748.5,787]; Y0=[343+32*i for i in range(16)]
pts=[(11,11.7),(20.7,11.7),(30.3,11.7),(20.7,23.7)]
def samp(x,y): x,y=int(round(x)),int(round(y)); return a[y-1:y+2,x-1:x+2].reshape(-1,3).mean(0)
S=[]
for r in range(16):
    for c in range(8):
        if len(S)==125: break
        S.append([samp(X0[c]+dx,Y0[r]+dy) for dx,dy in pts])
S=np.array(S)   # 125 x 4 x 3
cols=S.reshape(-1,3)
# cluster into 5 colours
from itertools import product
cent=np.array([[255,255,255],[123,75,255],[255,200,0],[240,80,0],[0,210,170]],float)
for _ in range(20):
    lab=np.argmin(((cols[:,None]-cent[None])**2).sum(2),1)
    cent=np.array([cols[lab==k].mean(0) for k in range(5)])
d=np.sqrt(((cols[:,None]-cent[None])**2).sum(2)).min(1)
print("centres",cent.round()); print("max dist to centre",d.max().round(1),"counts",np.bincount(lab))
L=lab.reshape(125,4)
tab={}
for l,c,r,o in L: 
    k=(l,c,r)
    if k in tab and tab[k]!=o: print("conflict",k)
    tab[k]=o
print("distinct neighbourhoods",len(tab))
sym=all(tab.get((l,c,r))==tab.get((r,c,l)) for (l,c,r) in tab)
print("symmetric",sym)
json.dump({"centres":cent.round().tolist(),"table":[[int(l),int(c),int(r),int(o)] for (l,c,r),o in tab.items()]},open(sys.argv[2],"w"))
