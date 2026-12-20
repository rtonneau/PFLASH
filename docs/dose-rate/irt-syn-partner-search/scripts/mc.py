# independent IRT-with-restarts in a reflecting box: free-space pair probability per interval
import numpy as np,math,sys
from numba import njit
from multiprocessing import Pool
@njit(cache=True)
def run(seed,T,images,n=100,L=4.0,tend=1e4):
    np.random.seed(seed)
    P=np.random.random((2*n,3))*L; al=np.ones(2*n,np.bool_)
    D=np.empty(2*n); D[:n]=2.2e-3; D[n:]=1.75e-3          # um2/us
    NA=6.02214076e23
    def_=0.0
    Rx=1.07e10*1e-3/NA*1e18/(4*math.pi*3.95e-9*1e0)*1e-0   # k[m3/s]/(4 pi D[m2/s]) in m *1e18 -> see below
    kx=1.07e10*1e-3/NA; ks=1.1e10*1e-3/NA
    Rx=kx/(4*math.pi*3.95e-9)*1e6; Rs=ks/(4*math.pi*4.4e-9)*1e6   # um
    steps=int(tend/T)
    for s in range(steps):
        for i in range(n):
            if not al[i]: continue
            for j in range(i+1,2*n):
                if not al[j] or not al[i]: continue
                R=Rs if j<n else Rx; a=2*math.sqrt((D[i]+D[j])*T); cut=4*a; p=0.0
                d0=P[i,0]-P[j,0];d1=P[i,1]-P[j,1];d2=P[i,2]-P[j,2]
                if not images:
                    if abs(d0)>cut or abs(d1)>cut or abs(d2)>cut: continue
                    r=math.sqrt(d0*d0+d1*d1+d2*d2)
                    if r>R: p=R/r*math.erfc((r-R)/a)
                else:
                    for ax in range(3):
                        pass
                    xs=((d0,-P[i,0]-P[j,0],2*L-P[i,0]-P[j,0]),(d1,-P[i,1]-P[j,1],2*L-P[i,1]-P[j,1]),(d2,-P[i,2]-P[j,2],2*L-P[i,2]-P[j,2]))
                    q0=(P[i,0]-P[j,0],P[i,0]+P[j,0],P[i,0]-(2*L-P[j,0]))
                    q1=(P[i,1]-P[j,1],P[i,1]+P[j,1],P[i,1]-(2*L-P[j,1]))
                    q2=(P[i,2]-P[j,2],P[i,2]+P[j,2],P[i,2]-(2*L-P[j,2]))
                    for u in q0:
                        if abs(u)>cut: continue
                        for v in q1:
                            if abs(v)>cut: continue
                            for w in q2:
                                if abs(w)>cut: continue
                                r=math.sqrt(u*u+v*v+w*w)
                                if r>R: p+=R/r*math.erfc((r-R)/a)
                if p>0 and np.random.random()<p: al[i]=False; al[j]=False
        for i in range(2*n):
            if al[i]:
                g=math.sqrt(2*D[i]*T)
                for k in range(3):
                    x=P[i,k]+np.random.normal()*g
                    if x<0: x=-x
                    if x>L: x=2*L-x
                    P[i,k]=x
    c=0
    for i in range(n): c+=al[i]
    return c
def f(a): return run(*a)
if __name__=='__main__':
    exact=100-62.46
    with Pool(16) as P:
        for T,N in((3.,2000),(1.,1500),(.3,400)):
            for im in(False,True):
                x=np.array(P.map(f,[(s+1,T,im) for s in range(N)],chunksize=10))
                print(f'T {T} us images {im}: reacted/exact {(100-x.mean())/exact:.3f}±{x.std()/N**.5/exact:.3f}',flush=True)
