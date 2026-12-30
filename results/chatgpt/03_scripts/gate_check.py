"""Post-freeze check. Run after neural.py on the repaired copy, with a disjoint seed list per worker."""
import sys
seeds=list(map(int,sys.argv[1:]))
assert all(3<=x<=9 for x in seeds)
sys.argv=['neural.py','REPAIRED','train','0','0']
import neural as n
n.out=n.home/'step4'
n.out.mkdir(exist_ok=True)
for k in seeds:
    n.run(n.U,'128,64,32',k,'train')
    n.gc.collect()

