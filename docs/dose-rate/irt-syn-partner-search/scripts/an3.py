import csv,collections,numpy as np
s=open('an2.py',encoding='utf-8').read(); exec(s.split('for tag in')[0])
x=ode(100,'uhdr',1e-2); D={}
for m in('fast','full'):
    F=[]; ex=collections.Counter(); ob=collections.Counter()
    for p in range(10,110):
        d=f'out/M_uhdr_{m}_0_1-{p}'; c=collections.defaultdict(dict)
        for r in csv.DictReader(open(d+'/species.csv',encoding='utf-8')): c[r['species']][float(r['timeNs'])]=int(r['count'])
        T=np.array(sorted(c['°OH^0'])); F.append([c[q][T[-1]] for q in('°OH^0','O_2^-1','H2O2^0')])
        for r in csv.DictReader(open(d+'/reactions.csv',encoding='utf-8')):
            if 'bulk' not in(r['reactantA'],r['reactantB']): ob['+'.join(sorted((r['reactantA'],r['reactantB'])))]+=1
        oh,o2=(np.array([c[q][t] for t in T],float) for q in('°OH^0','O_2^-1'))
        for lo,hi in((1e3,1e6),(1e6,3.2e6),(3.1e6,1e7)):
            k=(T>=lo*.98)&(T<=hi*1.02); t=T[k]; I=lambda y:np.sum((y[k][1:]+y[k][:-1])/2*np.diff(t))*1e-9/V
            ex[lo]+=1.07e10*I(oh*o2)+1.1e10*I(oh*(oh-1)/2)
            ob[lo]+=sum(t[0]<float(r['timeNs'])<=t[-1] for r in csv.DictReader(open(d+'/reactions.csv',encoding='utf-8')) if {r['reactantA'],r['reactantB']} in({'°OH^0'},{'°OH^0','O_2^-1'}))
    F=np.array(F,float); D[m]=F; n=len(F)**.5
    print(m,'left',F.mean(0).round(2),'ode',np.round(x,2),'reacted/expected %.3f ± %.3f'%((100-F[:,0].mean())/(100-x[0]),F[:,0].std(ddof=1)/n/(100-x[0])),'per-run sd %.1f'%F[:,0].std(ddof=1))
    for lo in(1e3,1e6,3.1e6): 
        if ex[lo]: print('   from %g ns: observed/expected rate %.3f ± %.3f'%(lo,ob[lo]/ex[lo],ob[lo]**.5/ex[lo]))
    print('  ',{a:b for a,b in ob.items() if isinstance(a,str)})
