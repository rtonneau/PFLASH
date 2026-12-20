import glob,re,csv,collections
S=collections.Counter();Q=[0]*4;n=0
for f in glob.glob('chk-N_*.log'):
    m=re.search(r'TRACE due (\S+) expected (\S+) prepared (\S+) quarters (\S+) (\S+) (\S+) (\S+)',open(f,encoding='utf-8',errors='replace').read())
    if not m: continue
    n+=1;S['due']+=int(m[1]);S['exp']+=float(m[2]);S['prep']+=int(m[3])
    for i in range(4):Q[i]+=float(m[4+i])
    for r in csv.DictReader(open('chk/'+f[4:-4]+'/reactions.csv',encoding='utf-8')):
        k={r['reactantA'],r['reactantB']}
        if 'bulk' in k: S['bulk']+=1
        elif k in({'°OH^0'},{'°OH^0','O_2^-1'}): S['main']+=1; S['q%d'%int((float(r['timeNs'])%1000)//250)]+=1
        else: S['other']+=1
print(n,dict(S),Q)
