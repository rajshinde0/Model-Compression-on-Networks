"""sens_table.py RESDIR: how many benign flows the int8 calibration sample needs (Bot-IoT, 20 splits)."""
import json,glob,csv,sys,statistics as st
R=[r for f in glob.glob('/tmp/ed/sens_mlp*_?.json') for r in json.load(open(f))];rows=[]
for net in('128,64,32','32,16'):
    base={r['split']:r['own_f1'] for r in R if r['network']==net and r['sample']=='uncompressed'};assert len(base)==20
    for k in('uncompressed','0','1','2','3','5','10','20','r1000'):
        x=[r for r in R if r['network']==net and r['sample']==k]
        rows.append(dict(network=net,benign_flows_in_sample={'r1000':'plain random 1,000 flows'}.get(k,k),conversions=len(x),broken=sum(r['own_f1']<.55 for r in x),splits_broken_at_least_once=len({r['split'] for r in x if r['own_f1']<.55}),own_f1=round(st.fmean(r['own_f1'] for r in x),3),lowest=min(r['own_f1'] for r in x),
          worse_by_over_005=sum(base[r['split']]-r['own_f1']>.05 for r in x),mean_benign_called_attack=round(st.fmean(r['benign_called_attack'] for r in x),3)));print(rows[-1])
w=csv.DictWriter(open(sys.argv[1]+'/int8_benign_flows_needed.csv','w',newline=''),list(rows[0]));w.writeheader();w.writerows(rows)
