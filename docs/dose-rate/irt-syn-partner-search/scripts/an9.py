import csv,numpy as np,glob,sys
g=62.46
for tag in sys.argv[1:]:
    F=[]
    for d in glob.glob(f'out/{tag}-*/species.csv'):
        F.append([int(r['count']) for r in csv.DictReader(open(d,encoding='utf-8')) if r['species']=='°OH^0'][-1])
    F=np.array(F); print(tag,len(F),'reacted/exact %.3f ± %.3f'%((100-F.mean())/(100-g),F.std(ddof=1)/len(F)**.5/(100-g)))
