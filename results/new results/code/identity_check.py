"""The rerun must change int8-after-training results only. Everything else has to be identical to the finished run."""
import json,glob,os
from collections import Counter
C=Counter();D=[]
for f in sorted(glob.glob('/tmp/ed/out2/*.json')):
    a=json.load(open('/tmp/ed/out/'+os.path.basename(f)));b=json.load(open(f))
    for part in('accounting','accuracy','evasion','margin'):
        A,B=a[part],b[part];assert len(A)==len(B),(f,part)
        for x,y in zip(A,B):
            t=x['technique'];g='int8 after training' if t in('ptq_int8','ptq_int8_io','prune_then_int8') else 'untouched';same=json.dumps(x)==json.dumps(y);C[part,g,'same' if same else 'changed']+=1
            if g=='untouched' and not same:D.append((f,part,x,y))
for k,v in sorted(C.items()):print(*k,v)
print('files',len(glob.glob('/tmp/ed/out2/*.json')),'| untouched records that changed:',len(D));[print(d) for d in D[:3]]
