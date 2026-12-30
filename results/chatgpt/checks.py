"""Companion diagnostics on saved inputs and reductions. Run after records.py."""
from records import *
def table(n):return pd.read_csv(out/(n+'.csv'))
x=pd.DataFrame(get(3,'phase3_records')['records'])
p=pd.DataFrame(get(1,'phase1_matrix'))
q=x[(x.technique=='fp32_tflite')&(x.kind=='cross')].merge(p,left_on=['parent_base_model_id','target'],right_on=['base_model_id','target'],validate='one_to_one')
q['auc_change']=q.roc_auc_x-q.roc_auc_y
q['pass_changed']=q.pass_rule6!=q['pass']
print('pass changed',q.pass_changed.sum(),q.auc_change.abs().max())
q[['variant_id','target','macro_f1_at_0.5_y','macro_f1_at_0.5_x','trivial_baseline_x','roc_auc_y','roc_auc_x','auc_change','pass_changed']].to_csv(out/'exports.csv',index=False)
# Recompute Gate 2 on the seven recorded candidates, identical rounding convention.
g=p[~p.same_network].groupby(['source','target','family','architecture'])[['macro_f1_at_0.5','trivial_baseline','roc_auc']].mean()
ok=g['macro_f1_at_0.5'].gt(g.trivial_baseline+.02)&g.roc_auc.gt(.55)
g.assign(passed=ok).to_csv(out/'gate.csv')
for (s,t),h in ok.groupby(level=[0,1]):
    print('Gate2',s,t,bool(h[s,t,'decision_tree','default'] and (h[s,t,'logistic_regression','default'] or h[s,t,'keras_mlp','128,64,32'])))
# Selection policy in Security criterion 5.
ev=get('Security','evasion_records')['records']
key=['family','architecture','source','pool']
base=pd.DataFrame([r for r in ev if r['technique'] in fp and r['threshold']=='fixed_0.5' and r['direction'] is None])
un=pd.DataFrame([r for r in ev if r['technique'] in fp and r['threshold']=='fixed_0.5' and r['direction']=='all_union'])
B=base.groupby(key)[['macro_f1','roc_auc','trivial_baseline']].mean()
B['rate']=un.groupby(key).evasion_rate.mean()
B['pass']=(B.macro_f1>B.trivial_baseline+.02)&(B.roc_auc>.55)
B.to_csv(out/'family.csv')
print('failed',B[~B['pass']])
print('pass only',B[B['pass']].groupby(level=[0,1]).rate.mean())
print('common pools',B.groupby(level=[2,3]).filter(lambda a:a['pass'].all()).groupby(level=[0,1]).rate.mean())
print('pooled',B.groupby(level=[0,1]).rate.mean())
c=table('curves')
d=c[(c.threshold=='fixed_0.5')&(c.pool=='TON_IoT')&c.variant.str.contains('ccp-40')]
print('union ratios',list(d.union/d.best),list(d.union/d['last']))
t=table('tree_metrics')
print(t[(t.subset=='full')&(t.level==0)&(t.source!=t.target)][['source','target','time_path','seed']])
print('all same/cross',len(t[t.subset=='full']))
print('clean overlap cross',table('overlap').query("kind=='final' and y=='all'").to_string(index=False))
print('pools rows',table('pools').rows.sum())
f=table('features')
nf=f[(f.feature=='duration')&f.dataset.str.startswith('NF-')]
print('nf',nf.n.sum(),(nf.n-nf.zero).sum(),nf.min_positive.min(),nf['max'].max())
print(nf.groupby(['pool','dataset']).agg({'min_positive':'min','max':'max','zero':'sum','n':'sum'}))
iot=f[(f.pool=='target')&(f.dataset=='IoT-23')&(f.feature=='src_bytes')]
print('IoT-23 zero bytes',iot.zero.sum()/iot.n.sum(),iot[iot.y==1].zero.sum()/iot[iot.y==1].n.sum())
bot=table('pools').query("pool=='target' and dataset=='Bot-IoT'").iloc[0]
print('bot natural fraction',1-bot.benign/bot.rows)
print('metrics flags',f[['negative','missing','blank']].sum(),f[f.feature.str.endswith(('bytes','pkts'))].fractional.sum())
print('security counts',len(set(r['variant_id'] for r in ev)&set(x.variant_id)))
a=table('pi')
b=a[(a.method=='ccp')&(a.level==.8)].iloc[0]; ml=a[(a.method=='ptq_int8')&(a.arch=='128,64,32')].iloc[0]
print('paired timing ratios',b.us/ml.us,b.batch/ml.batch,a.us.max()/a[(a.method=='ptq_int8')&(a.arch=='32,16')].us.iloc[0])
print('plain prune min max deviation pct',((a[a.method=='prune'].ratio-1).abs()*100).agg(['min','max']))
print('seed sensitivity')
sec=table('security_gaps')
print(sec[(sec.axis=='all') & sec.passes].to_string(index=False))
print('tree stages')
print(table('tree_gaps').query("cross_subset=='full' and positive").to_string(index=False))
print('mlp shrink rates',1-ml.ratio)

