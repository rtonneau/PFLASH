import csv,collections,numpy as np,glob,os
V=64e-15;NA=6.02214076e23
from scipy.integrate import solve_ivp
def sol(a,b,t):
    f=lambda t,y:[-(1.07e10*y[0]*y[1]+2*5.5e9*y[0]*y[0])/(NA*V),-(1.07e10*y[0]*y[1])/(NA*V)]
    return solve_ivp(f,(0,t),[a,b],rtol=1e-9).y[:,-1]
for l,(a,b) in(('oh',(2000,0)),('mix',(1000,1000))):
  print(l,'ODE 1 ms: OH %.0f O2- %.0f'%tuple(sol(a,b,1e-3)))
  for tn in('early','late'):
    for m in('legacy','full','fast'):
      F=[];ex=collections.Counter();ob=collections.Counter();E=collections.defaultdict(list)
      for p in range(10):
        d=f'out/{l}-{m}-{tn}-{p}'
        if not os.path.exists(d+'/species.csv'): continue
        t0=0 if tn=='early' else 1e8
        c=collections.defaultdict(dict)
        for r in csv.DictReader(open(d+'/species.csv',encoding='utf-8')): c[r['species']][float(r['timeNs'])-t0]=int(r['count'])
        T=np.array(sorted(x for x in c['°OH^0'] if x>0)); oh=np.array([c['°OH^0'][x] for x in T],float); o2=np.array([c['O_2^-1'].get(x,0) for x in T],float)
        F.append((oh[-1],o2[-1],c['H2O2^0'][T[-1]]))
        ev=[(float(r['timeNs'])-t0,sorted((r['reactantA'],r['reactantB']))) for r in csv.DictReader(open(d+'/reactions.csv',encoding='utf-8'))]
        for w in((1e3,1e5),(1e5,1e6)):
          s=(T>=w[0]*.98)&(T<=w[1]*1.02);tt=T[s]
          for n,y,pr in(('OH+O2-',oh*o2,['O_2^-1','°OH^0']),('OH+OH',oh*(oh-1)/2,['°OH^0','°OH^0'])):
            ex[w,n]+=np.sum((y[s][1:]+y[s][:-1])/2*np.diff(tt))*1e-9/(NA*V); ob[w,n]+=sum(tt[0]<t<=tt[-1] and sorted(pr)==q for t,q in ev)
      if not F: continue
      F=np.array(F); print(f' {tn:5} {m:6} n={len(F)} OH %.0f±%.0f O2- %.0f H2O2 %.0f |'%(F[:,0].mean(),F[:,0].std(ddof=1)/len(F)**.5,F[:,1].mean(),F[:,2].mean()),' '.join(f'{n}[{w[0]:g}-{w[1]:g}]={ob[w,n]/ex[w,n]:.2e}±{ob[w,n]**.5/ex[w,n]:.0e}' for w,n in ex if ex[w,n]))
