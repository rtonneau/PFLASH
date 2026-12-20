src=open('make2.py',encoding='utf-8').read()
src=src.split("lib('lib-mix'")[0].replace('N=10','N=510')
exec(src)
lib('lib-low3',[(OH,100),(O2M,100)],N)
names=[]
exec(open('make2.py',encoding='utf-8').read().split('names=[]\n')[1].split("for us in(1,3")[0])
cfg('N_uhdr_fast_0_1','low3','UhdrExample','fast',0,1,1e7)
Path('names7.txt').write_text('\n'.join(n for n in names if int(n.split('-')[-1])>=110)+'\n')
