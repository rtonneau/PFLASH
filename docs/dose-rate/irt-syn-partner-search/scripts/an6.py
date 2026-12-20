import csv,collections,numpy as np,sys
s=open('an2.py',encoding='utf-8').read(); exec(s.split('for tag in')[0])
x=ode(100,'uhdr',1e-2)
# stochastic reference: exact well-mixed process (Gillespie), not the mean-field ODE
rng=np.random.default_rng(1); G=[]
for _ in range(20000):
    a=b=100;t=0
    while True:
        r1=1.07e10*a*b/V; r2=5.5e9*a*(a-1)/V; r=r1+r2
        if r==0: break
        t+=rng.exponential(1/r)
        if t>1e-2: break
        if rng.random()<r1/r: a-=1;b-=1
        else: a-=2
    G.append(a)
g=np.mean(G); print('ODE OH left %.2f, exact stochastic %.2f ± %.2f (per-run sd %.1f)'%(x[0],g,np.std(G)/141,np.std(G)))
for tag in sys.argv[1:]:
    t0=1e8 if tag[0]=='T' else 0; ex=np.zeros((2,3));ob=np.zeros((2,3));F=[]
    W=((1e4,1e6),(1e6,3.2e6),(3.1e6,1e7))
    for p in range(10,110):
        d=f'out/{tag}-{p}'; c=collections.defaultdict(dict)
        for r in csv.DictReader(open(d+'/species.csv',encoding='utf-8')): c[r['species']][float(r['timeNs'])-t0]=int(r['count'])
        T=np.array(sorted(a for a in c['°OH^0'] if a>0)); oh,o2=(np.array([c[q][t] for t in T],float) for q in('°OH^0','O_2^-1')); F.append(oh[-1])
        ev=[(float(r['timeNs'])-t0,{r['reactantA'],r['reactantB']}) for r in csv.DictReader(open(d+'/reactions.csv',encoding='utf-8'))]
        for i,(lo,hi) in enumerate(W):
            k=(T>=lo*.98)&(T<=hi*1.02); t=T[k]
            for j,(y,q) in enumerate(((1.07e10*oh*o2,{'°OH^0','O_2^-1'}),(1.1e10*oh*(oh-1)/2,{'°OH^0'}))):
                y=y[k]; ex[j,i]+=np.sum((y[1:]+y[:-1])/2*np.diff(t))*1e-9/V; ob[j,i]+=sum(t[0]<e<=t[-1] and w==q for e,w in ev)
    F=np.array(F); f=lambda a,b:f'{a/b:.3f}±{a**.5/b:.3f}'
    print(f'{tag:20} reacted/exact {(100-F.mean())/(100-g):.3f}±{F.std(ddof=1)/10/(100-g):.3f} | by time',*[f(a,b) for a,b in zip(ob.sum(0),ex.sum(0))],'| OH+O2-',f(ob[0].sum(),ex[0].sum()),'OH+OH',f(ob[1].sum(),ex[1].sum()),'all',f(ob.sum(),ex.sum()))
