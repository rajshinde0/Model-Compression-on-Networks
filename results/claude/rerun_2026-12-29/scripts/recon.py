"""Can the seed count explain where ChatGPT and I differ? ChatGPT used network seeds 0-2, I used 0-9."""
import json,glob,sys,statistics as st
from collections import defaultdict
S='/tmp/r2/clean/DOCUMENTATION/Security/scripts/';sys.path.insert(0,S);import evasion_analyse as ea
rec=json.load(open(S+'results_evasion_records.json'))['records']
for m in('drop','mag'):
    R=[r for r in rec if r['source']=='Bot-IoT']+[r for f in sorted(glob.glob(f'/tmp/r2/sec/{m}_evasion_*.json')) for r in json.load(open(f))['records']]
    for lab,ok in(('all seeds',lambda r:1),('NF networks on seeds 0-2, Bot-IoT all',lambda r:r['source']=='Bot-IoT' or r['seed']<3),('seeds 0-2 everywhere',lambda r:r['seed']<3)):
        se=ea.build_seed_rows([r for r in R if ok({**r,'seed':r['seeds']['model']})]);ce=ea.aggregate(se);g=defaultdict(list)
        for c in ce:
            if c['technique'].startswith('fp32') and c['threshold']=='fixed_0.5':g[c['family'][:8]+c['architecture']].append(c['evasion_best'])
        print(m,lab,{k:round(100*st.fmean(v),1) for k,v in g.items()},'curves with a drop',round(100*(1-st.fmean(r['monotonic_in_eps'] for r in se)),1),len(se))
# small MLP PTQ on NF-ToN -> NF-CIC2018, repaired
for m in('drop','mag'):
    X={}
    for f in glob.glob(f'/tmp/r2/out/{m}_NF-ToN-IoT_mlp*.json'):
        for r in json.load(open(f))['records']:
            if r['architecture']=='32,16' and r['technique'] in('fp32_tflite','ptq_int8'):X[r['technique'],r['kind'],r['seeds']['model']]=r['macro_f1_at_0.5']
    d=[(X['ptq_int8','same',s]-X['ptq_int8','cross',s])-(X['fp32_tflite','same',s]-X['fp32_tflite','cross',s]) for s in range(10)]
    print(m,'small MLP PTQ gap by seed',[round(x,4) for x in d],'mean 0-9',round(st.fmean(d),4),'mean 0-2',round(st.fmean(d[:3]),4))
