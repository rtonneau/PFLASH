import csv,glob,collections,re,numpy as np
V=64e-15*6.02214076e23
K={'uhdr':(1.07e10,5.5e9),'ton':(8.0e9,5.5e9)}
def ode(n,net,t):
    k,s=K[net];a=b=float(n);N=20000;h=t/N;p=0
    for _ in range(N):
        c=k*a*b/V*h;d=s*a*a/V*h;a-=c+2*d;b-=c;p+=d
    return a,b,p
for tag in sorted({re.sub(r'-\d+$','',x) for x in (l.strip() for l in open('names.txt'))}):
    F=[]
    for p in range(10):
        e=collections.defaultdict(dict)
        for r in csv.DictReader(open(f'out/{tag}-{p}/species.csv',encoding='utf-8')): e[float(r['timeNs'])][r['species']]=int(r['count'])
        z=e[max(e)]; F.append([z['°OH^0'],z['O_2^-1']+z.get('HO_2°^0',0),z['H2O2^0']])
    F=np.array(F,float); n=1000 if tag[0]=='A' else 100; x=ode(n,tag.split('_')[1],1e-3 if tag[0]=='A' else 1e-2)
    m=F.mean(0);s=F.std(0,ddof=1)/10**.5
    print(f'{tag:18}',' '.join(f'{q} {a:.1f}±{b:.1f} ({c:.1f})' for q,a,b,c in zip(('OH','O2-','H2O2'),m,s,x)),f'| reacted OH/expected {(n-m[0])/(n-x[0]):.3f}±{s[0]/(n-x[0]):.3f}')
