src=open('make2.py',encoding='utf-8').read()
src=src.split("lib('lib-mix'")[0].replace('N=10','N=110')
exec(src)
lib('lib-low2',[(OH,100),(O2M,100)],N)
names=[]
exec(open('make2.py',encoding='utf-8').read().split('names=[]\n')[1].split("for us in(1,3")[0])
for m in('fast','full'): cfg(f'M_uhdr_{m}_0_1','low2','UhdrExample',m,0,1,1e7)
Path('names3.txt').write_text('\n'.join(n for n in names if int(n.split('-')[-1])>=10)+'\n')
