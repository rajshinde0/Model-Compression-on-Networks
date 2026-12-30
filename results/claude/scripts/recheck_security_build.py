"""Write the repaired accounting files (variants + recalibrated thresholds) into the drop/mag work copies."""
import json,glob
for m in('drop','mag'):
    a=[];
    for s in('NF-BoT-IoT','NF-ToN-IoT'):
        for f in sorted(glob.glob(f'/tmp/lt/out/{m}_{s}_*.json')):a+=json.load(open(f))['acc']
    assert len({v['variant_id'] for v in a})==len(a)
    P=f'/tmp/lt/{m}/DOCUMENTATION/Phase 2/scripts/'
    json.dump({'variants':a},open(P+'results_compression_accounting.json','w'))
    json.dump({'variants':[]},open(P+'results_compression_accounting_mlp32.json','w'))
    print(m,len(a),sum('source_calibrated_threshold' in v for v in a if v['family']=='keras_mlp'),sum(v['family']=='keras_mlp' for v in a))
