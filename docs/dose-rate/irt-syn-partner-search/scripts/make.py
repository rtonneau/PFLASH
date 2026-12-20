import random,sys
from pathlib import Path
W=Path(__file__).resolve().parent
TAG='drs1_geant4-11.4.3_G4EmDNAPhysics_option2_PureWater_pH7_IRT_syn_age1ps'
OH=('°OH' if len(sys.argv)<2 else sys.argv[1],0,[2,2,2,3,0]); O2M=('O_2' if len(sys.argv)<3 else sys.argv[2],-1,[])
def lib(name,mix,packets):
    d=W/name; d.mkdir(exist_ok=True)
    rows=['packetIndex,file,physicsSeed,primaryParticle,primaryEnergyEv,energyDepositEv,escapedEnergyEv,energyResidualEv,moleculeCount']
    for p in range(packets):
        rng=random.Random(1000+p); L=[]
        for (n,q,occ),k in mix:
            for _ in range(k):
                pos=[rng.uniform(-1999.9,1999.9).hex() for _ in range(3)]
                L.append(' '.join(['molecule',n,str(q),'0',str(len(occ)),*map(str,occ),*pos,'0x1p+0','0x0p+0','0x0p+0',(1e-3).hex(),'0x0p+0','0x0p+0','-0x1p+0','0x1.3b8d338eb39bbp-5']))
        t=[f'DRS-PRECURSOR-PACKET 1',f'compatibilityTag {TAG}','primaryParticle e-',f'primaryEnergy_eV {1000.0.hex()}',f'energyDeposit_eV {1000.0.hex()}',f'escapedEnergy_eV {0.0.hex()}',f'captureHalfSide_nm {2000.0.hex()}',f'captureTime_ns {1e-3.hex()}',f'moleculeCount {len(L)}',*L,'end']
        (d/f'packet-{p:05d}.txt').write_text('\n'.join(t)+'\n',encoding='utf-8',newline='\n')
        rows.append(f'{p},packet-{p:05d}.txt,{p+1},e-,1000,1000,0,0,{len(L)}')
    (d/'library.csv').write_text('\n'.join(rows)+'\n',encoding='utf-8',newline='\n')
    (d/'capture.json').write_text('{"format": "drs-capture-summary", "captureHalfSide_nm": 2000, "skippedEmptyEvents": []}')
N=10
lib('lib-oh',[(OH,2000)],N); lib('lib-mix',[(OH,1000),(O2M,1000)],N)
(W/'cfg').mkdir(exist_ok=True)
for l in('oh','mix'):
  for m in('fast','full','legacy'):
    for tn,t in(('early',0),('late',1e8)):
      for p in range(N):
        n=f'{l}-{m}-{tn}-{p}'
        (W/'cfg'/f's-{tn}-{p}.txt').write_text(f'# time_ns packet_index dx_um dy_um dz_um\n{t:.0f} {p} 0 0 0\n')
        (W/'cfg'/(n+'.cfg')).write_text('\n'.join(['mode = deterministic',f'libraryDir = {(W/("lib-"+l)).as_posix()}',f'scheduleFile = {(W/"cfg"/f"s-{tn}-{p}.txt").as_posix()}',f'endpointNs = {t+1e6:.0f}','halfBoxUm = 2','worldHalfSideUm = 3','chemistry = UhdrExample',f'bulkReactions = {m}','pH = 7','o2Percent = 0',f'chemistrySeed = {500+p}','gridPointsPerDecade = 10'])+'\n')
