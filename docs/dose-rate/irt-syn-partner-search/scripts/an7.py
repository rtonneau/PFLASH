import glob,re,csv
E=U=0;n=0;R=0
for f in glob.glob('chk-N_*.log'):
    m=re.search(r'EXPECT positions (\S+) uniform (\S+)',open(f,encoding='utf-8',errors='replace').read())
    if not m: continue
    d='chk/'+f[4:-4]; n+=1;E+=float(m[1]);U+=float(m[2])
    R+=sum({r['reactantA'],r['reactantB']} in({'°OH^0'},{'°OH^0','O_2^-1'}) for r in csv.DictReader(open(d+'/reactions.csv',encoding='utf-8')) if float(r['timeNs'])>1000)
print(n,'runs; uniform %.0f, expected from positions %.0f (%.3f), observed %d (%.3f±%.3f of uniform)'%(U,E,E/U,R,R/U,R**.5/U))
