exec(open('make.py',encoding='utf-8').read().split("N=10")[0])
N=10
lib('lib-mix',[(OH,1000),(O2M,1000)],N); lib('lib-low',[(OH,100),(O2M,100)],N)
names=[]
def cfg(tag,l,chem,m,o2,us,end):
    for p in range(N):
        n=f'{tag}-{p}'; names.append(n)
        (W/'cfg'/f's-early-{p}.txt').write_text(f'# time_ns packet_index dx_um dy_um dz_um\n0 {p} 0 0 0\n')
        (W/'cfg'/(n+'.cfg')).write_text('\n'.join(['mode = deterministic',f'libraryDir = {(W/("lib-"+l)).as_posix()}',f'scheduleFile = {(W/"cfg"/f"s-early-{p}.txt").as_posix()}',f'endpointNs = {end:.0f}','halfBoxUm = 2','worldHalfSideUm = 3',f'chemistry = {chem}',f'bulkReactions = {m}','pH = 7',f'o2Percent = {o2}',f'partnerSearchUs = {us}',f'chemistrySeed = {500+p}','gridPointsPerDecade = 10'])+'\n')
for us in(1,3,10,30,0): cfg(f'A_uhdr_fast_0_{us}','mix','UhdrExample','fast',0,us,1e6)
cfg('A_uhdr_full_0_1','mix','UhdrExample','full',0,1,1e6)
for o in(0,21): cfg(f'A_ton_fast_{o}_1','mix','Tonneau2025','fast',o,1,1e6)
cfg('A_ton_full_21_1','mix','Tonneau2025','full',21,1,1e6)
cfg('A_uhdr_fast_21_1','mix','UhdrExample','fast',21,1,1e6)
for us in(1,10,0): cfg(f'L_uhdr_fast_0_{us}','low','UhdrExample','fast',0,us,1e7)
cfg('L_uhdr_full_0_1','low','UhdrExample','full',0,1,1e7)
Path('names.txt').write_text('\n'.join(names)+'\n')
