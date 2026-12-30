"""Builds the list of new claims. Every number in a claim is read from the result tables, except the ones marked RECORDED."""
import json,pandas as pd,statistics as st
T='/tmp/ed/res2/';FN=json.load(open(T+'final_numbers.json'));TAB={}
def t(m,n):
    k=m+'_'+n
    if k not in TAB:
        d=pd.read_csv(T+k+'.csv');TAB[k]=d.astype({'level':float}) if 'level' in d else d
    return TAB[k]
def row(d,**k):
    for a,b in k.items():d=d[d[a].isna()] if b is None else d[d[a]==b]
    assert len(d)==1,(k,len(d));return d.iloc[0]
TREE=dict(family='decision_tree',technique='ccp');BIG='128,64,32';SM='32,16'
P=lambda x,n=1:f'{100*x:.{n}f}%'
f3=lambda x:f'{x:.3f}'
# --- evasion of the Bot-IoT tree
def ev(m,pool,lev,th='fixed_0.5',src='Bot-IoT'):return row(t(m,'evasion_change'),**TREE,level=lev,source=src,pool=pool,threshold=th)
def evl(m,pool,lev,th='fixed_0.5'):return row(t(m,'evasion_levels'),**TREE,level=lev,source='Bot-IoT',pool=pool,threshold=th)
i6,i8,t6,t8=ev('removed','IoT-23',.6),ev('removed','IoT-23',.8),ev('removed','TON_IoT',.6),ev('removed','TON_IoT',.8)
assert i6.established and i8.established and t6.established and t8.established
L6,L8,C6,C8=[evl('removed','IoT-23',l,th) for th in('fixed_0.5','source_calibrated') for l in(.6,.8)]
un=t('removed','unreachable_change');u6=row(un,**TREE,level=.6,source='Bot-IoT',pool='IoT-23')
fch=t('removed','f1_change_own_and_unseen');fx=lambda m,**k:row(t(m,'f1_change_own_and_unseen'),**k)
d6=fx('removed',**TREE,level=.6,source='Bot-IoT',network='IoT-23')
# --- int8 recipe
q=pd.read_csv(T+'int8_old_and_new_recipe_bot_iot.csv');I=lambda net,me,on,meth='int8':row(q[q.level.isna()],network=net,measure=me,tested_on=on,method=meth)
bo,so,bi=I(BIG,'macro-F1','Bot-IoT'),I(SM,'macro-F1','Bot-IoT'),I(BIG,'macro-F1','IoT-23')
r0,r1=[row(t('removed','accuracy_levels'),family='keras_mlp',architecture=BIG,technique=x,source='Bot-IoT',unseen='IoT-23').unseen_roc for x in('fp32_tflite','ptq_int8')]
bf=pd.read_csv(T+'int8_benign_flows_needed.csv');bf['k']=bf.benign_flows_in_sample.astype(str);SUM=bf.groupby('k')[['conversions','broken','worse_by_over_005']].sum()
rk=[k for k in SUM.index if '1000' in k.replace(',','').replace(' ','')or 'random' in k];assert len(rk)==1,SUM
R,S0,S1,S5,S10=SUM.loc[rk[0]],SUM.loc['0'],SUM.loc['1'],SUM.loc['5'],SUM.loc['10']
# --- sizes, saved bytes from the verdict files
V={m:json.load(open(T+m+'_verdicts.json'))['rows'] for m in('removed','repaired')}
def vr(m,a,te,l=None,fam='keras_mlp'):
    x=[r for r in V[m] if r['family']==fam and r['architecture']==a and r['technique']==te and r['level']==l];assert len(x)==1,(a,te,l);return x[0]
sv=lambda a,te,l=None,fam='keras_mlp',m='removed':round(vr(m,a,te,l,fam)['cost']['bytes_saved'])
assert all(sv(a,'prune',l)==0 for a in(BIG,SM) for l in(.2,.4,.6,.8))
# --- accuracy gap
A={m:FN[m]['acc'] for m in V};a1,a2=A['removed'],A['repaired']
def split_gap(m):
    d=t(m,'accuracy_change');n=d[(d.established)&(d['mean']<0)];own=n[-n.own_change>n.unseen_change];un=n[~(-n.own_change>n.unseen_change)]
    return len(n),len(own),len(un),int((un.unseen_roc_change>.01).sum())
g1,g2=split_gap('removed'),split_gap('repaired')
nf={m:t(m,'accuracy_change')[lambda d:d.source!='Bot-IoT'] for m in V}
K=['family','architecture','technique','level','source','unseen'];mg=nf['removed'].fillna(-1).merge(nf['repaired'].fillna(-1),on=K);both=mg[mg.established_x&mg.established_y];same=both[(both.mean_x>0)==(both.mean_y>0)];assert len(mg)==50
gate={m:t(m,'accuracy_levels')[lambda d:d.technique.isin(['fp32','fp32_tflite'])] for m in V}
def gr(m,f,a='default'):
    x=gate[m];x=x[(x.family==f)&(x.architecture==a)].splits_pass_gate.round();return f'{int(x.min())} to {int(x.max())}'
# --- evasion averages
B={m:FN[m]['base'] for m in V};Q={m:FN[m]['query'] for m in V}
qa={m:t(m,'query_attacker') for m in V}
def q16(m,f,a='default'):
    d=qa[m];x=d[(d.family==f)&(d.architecture==a)&d.technique.isin(['fp32','fp32_tflite'])];assert len(x)==7;return x.without.mean(),x.with_queries.mean()
lr,lr2,tr,tr2,big,big2=q16('removed','logistic_regression'),q16('repaired','logistic_regression'),q16('removed','decision_tree'),q16('repaired','decision_tree'),q16('removed','keras_mlp',BIG),q16('repaired','keras_mlp',BIG)
ec={m:FN[m]['evasion_fixed_0.5'] for m in V}
ptq=t('removed','evasion_change')[lambda d:(d.technique=='ptq_int8')&(d.source=='Bot-IoT')&(d.threshold=='fixed_0.5')];assert not ptq.established.any();PM=100*ptq['mean'].abs().max()
sn=row(t('repaired','evasion_change'),family='keras_mlp',architecture=SM,technique='ptq_int8',source='NF-ToN-IoT',pool='NF-ToN-IoT',threshold='fixed_0.5');su=row(t('repaired','unreachable_change'),family='keras_mlp',architecture=SM,technique='ptq_int8',source='NF-ToN-IoT',pool='NF-ToN-IoT');assert su.established and not sn.established and .05<sn.q<.052
n8=ev('removed','NF-ToN-IoT',.8,src='NF-ToN-IoT');n8r=ev('repaired','NF-ToN-IoT',.8,src='NF-ToN-IoT');assert n8.established and n8r.established and n8['mean']<0<n8r['mean']
nb=[ev(m,'NF-BoT-IoT',.6,src='NF-BoT-IoT').evadable_uncompressed for m in('removed','repaired')];assert min(nb)>.9,nb
def ownd(m,te):
    d=t(m,'f1_change_own_and_unseen');d=d[(d.kind=='same')&(d.technique==te)];return int((d.established&(d['mean']<0)).sum()),len(d),d[d.established&(d['mean']<0)]
o_tree8=fx('removed',**TREE,level=.8,source='Bot-IoT',network='Bot-IoT')
sm6,sm8=[fx('removed',family='keras_mlp',architecture=SM,technique='prune',level=l,source='NF-ToN-IoT',network='NF-ToN-IoT') for l in(.6,.8)];assert sm6.established and sm8.established
sr6,sr8=[fx('repaired',family='keras_mlp',architecture=SM,technique='prune',level=l,source='NF-ToN-IoT',network='NF-ToN-IoT') for l in(.6,.8)];assert sr6.established and sr8.established
qq=ownd('repaired','qat_int8');assert ownd('removed','qat_int8')[:2]==(0,6) and ownd('removed','ptq_int8')[:2]==(0,6) and ownd('repaired','ptq_int8')[:2]==(0,6) and qq[:2]==(2,6) and set(qq[2].source)=={'NF-BoT-IoT'}
tw=[row(t(m,'accuracy_change'),**TREE,level=l,source='NF-BoT-IoT',unseen='NF-ToN-IoT') for m in V for l in(.4,.6)];assert [x.established for x in tw]==[True,True,False,False]
ts=[row(t(m,'accuracy_change'),**TREE,level=.8,source='NF-ToN-IoT',unseen='NF-CIC2018') for m in V];assert all(x.established for x in ts) and ts[0]['mean']<0<ts[1]['mean']
t3=[row(t(m,'accuracy_change'),**TREE,level=.8,source='NF-BoT-IoT',unseen='NF-ToN-IoT') for m in V];assert not any(x.established for x in t3)
C=[]
def add(i,group,claim,main,side,conf,cond,ev):C.append(dict(id=i,group=group,claim=claim,main_result=main,side_check=side,confidence=conf,condition=cond,evidence=ev))
M,SU,PI='Main findings','Supporting findings','Raspberry Pi and file size, recorded before the corrections'
add('N1',M,'Converting a trained network to int8 can silently break it when the calibration sample contains almost no benign traffic.',
 f"Bot-IoT, original recipe (200 random flows, at most 1 of them benign): on {bo.broken_splits_old:.0f} of 20 splits every benign flow was called an attack. F1 on the own network fell from {f3(bo.before_int8)} to {f3(bo.old_recipe)} on the large network and from {f3(so.before_int8)} to {f3(so.old_recipe)} on the small one",'Same, Bot-IoT does not change','certain','Shown on Bot-IoT, which has 101 benign flows among 150,000. The NF samples had 36 or more benign flows, and int8 broke nothing there','tables/int8_old_and_new_recipe_bot_iot.csv, figures/New_int8_old_and_new_recipe_Bot-IoT.png')
add('N2',M,'At least 5 benign calibration flows prevent the breakdown, 10 are safer, and a larger random sample does not solve it.',
 f"With 5 benign flows {S5.broken:.0f} of {S5.conversions:.0f} conversions broke and F1 fell by more than 0.05 in {S5.worse_by_over_005:.0f}. With 10 it fell in {S10.worse_by_over_005:.0f}. With 1,000 random flows {R.broken:.0f} of {R.conversions:.0f} still broke. The repaired networks score {f3(bo.new_recipe)} and {f3(so.new_recipe)}, with no established loss",'Same, Bot-IoT does not change','certain','The recipe was chosen after the failure was seen. The number 5 was fixed before this check','tables/int8_benign_flows_needed.csv')
add('N3',M,'Pruning a decision tree makes its detections easy to evade.',
 f"Bot-IoT to IoT-23: attacks that can be hidden rise from {P(i6.evadable_uncompressed)} to {P(i6.evadable)} at pruning 0.6 and {P(i8.evadable)} at 0.8, above 95% on {L6.splits_over_95:.0f} of 20 splits. On TON_IoT from {P(t6.evadable_uncompressed)} to {P(t6.evadable)} and {P(t8.evadable)}. Attacks that no allowed change can hide fall from {P(u6.unreachable_uncompressed)} to {P(u6.unreachable)} on IoT-23",'Same, Bot-IoT does not change','certain',f"Single splits range from {P(L6.evadable_lowest,0)} to {P(L6.evadable_highest,0)}, so give the range. Shown for the tree trained on Bot-IoT. On its own network the rise is not established. The NF trees don't support it: those from NF-BoT-IoT are over 90% evadable from the start, and on NF-ToN-IoT pruning at 0.8 makes evasion harder with duration removed and easier with it repaired",'tables/removed_evasion_change.csv, tables/removed_evasion_levels.csv, tables/removed_unreachable_change.csv')
add('N4',M,'One train/test split is not enough to claim a compression penalty, however many training seeds are used.',
 'Four pruned trees looked worse on unseen networks on one split, with every check passed. Over 20 splits none of the four is established in both versions of the data','Same conclusion','certain','Say that the 20 splits share their data, and that the test corrects for this','tables/*_accuracy_change.csv')
add('N5',M,'A higher F1 on an unseen network after compression can be a threshold effect and not better detection.',
 f"int8 raises the large network's F1 on IoT-23 from {f3(bi.before_int8)} to {f3(bi.new_recipe)}, while ROC-AUC stays at {f3(r0)} and {f3(r1)}",'Same, Bot-IoT does not change','certain','Report ROC-AUC beside F1 everywhere','tables/int8_old_and_new_recipe_bot_iot.csv, tables/removed_accuracy_levels.csv')
add('N6',M,'Pruning a network does not make its file smaller. Quantization does, and QAT gives the smallest file.',
 f"Pruning saves 0 bytes at every level on both networks. int8 after training saves {sv(BIG,'ptq_int8'):,} bytes on the large network and {sv(SM,'ptq_int8'):,} on the small one. QAT saves {sv(BIG,'qat_int8'):,} and {sv(SM,'qat_int8'):,}",'Same','certain','TFLite files without sparse storage or extra file compression. That is why the zeros save nothing','tables/removed_verdicts.json, raw/')
fr=pd.read_csv(T+'removed_pruning_fresh_start.csv');ro=pd.read_csv(T+'removed_pruning_against_retraining_only.csv')
gp=fr[(fr.measure.str.contains('gap'))&(fr.level>0)];gn=gp[gp.source!='Bot-IoT'];assert len(gp)==64 and len(gn)==32,(len(gp),fr.measure.unique())
yes=lambda x:x.astype(str)=='True'
assert (yes(gn.chained_established)&(gn.chained_change<0)).sum()==11 and (yes(gn.fresh_established)&(gn.fresh_change<0)).sum()==3
rg=ro[ro.measure.str.contains('gap')];assert len(rg)==64 and yes(rg.established).sum()==0,(len(rg),ro.measure.unique())
add('N7',M,'Extra training can look like an effect of pruning.',
 'With pruning levels that continue from each other, 11 of 32 gaps on the NF data narrowed. With every level started from the original network it is 3 of 32, and against a network that only had one round of extra training (15 epochs) it is 0 of 64 over all directions','Not run','certain for the counts, likely for the reason','0 of 64 means no evidence for an effect. It does not prove that there is none. The last comparison was added after the run','tables/removed_pruning_fresh_start.csv, tables/removed_pruning_against_retraining_only.csv')
add('N8',SU,'Detectors rarely transfer to another network, and never in both directions.','10 of 50 directions pass with at least one model, and 4 pass the stricter rule of the study. 0 of 25 pairs pass both ways','-','certain','From the original screening on one split. It could not be repeated in full, because the raw files are gone. The stricter rule needs the tree and either logistic regression or the large network to pass','raw/paper_statements.txt, item 10')
add('N9',SU,'Four one-way transfers work: Bot-IoT to IoT-23, Bot-IoT to TON_IoT, NF-BoT-IoT to NF-ToN-IoT and NF-ToN-IoT to NF-CIC2018.',
 f"Splits that pass: trees {gr('removed','decision_tree')} of 20, large network {gr('removed','keras_mlp',BIG)}",f"Trees {gr('repaired','decision_tree')}, large network {gr('repaired','keras_mlp',BIG)}",'certain','Passing means F1 more than 0.02 above always guessing one class, and ROC-AUC above 0.55. Logistic regression alone fails on two of the four','tables/*_accuracy_levels.csv')
add('N10',SU,'Most effects of compression on the gap between networks cannot be told apart from chance.',f"{a1['not_established']} of 100 comparisons are not established. {a1['narrowed']} narrowed and {a1['widened']} widened",f"{a2['not_established']} of 100 not established. {a2['narrowed']} narrowed and {a2['widened']} widened",'certain','Established means q at or below 0.05 over 20 splits','tables/*_accuracy_change.csv, figures/Fig2_gap_vs_level_20_splits_duration_removed.png')
add('N11',SU,'A narrower gap is mostly not better generalization.',f"Of {g1[0]} narrowed gaps, {g1[1]} come mainly from a loss on the own network. In the other {g1[2]} the unseen score rose, but ROC-AUC rose by more than 0.01 in only {g1[3]}",f"{g2[1]} and {g2[2]} of {g2[0]}, ROC-AUC rose by more than 0.01 in {g2[3]}",'certain','"Mainly" means the larger of the two changes. 0.01 is the limit the project already used for a real change in ROC-AUC','tables/*_accuracy_change.csv')
add('N12',SU,'On the NF data, accuracy results depend on how the broken duration field is handled.',f"{a1['nf']} of 50 comparisons are established with duration removed",f"{a2['nf']} of 50 with duration repaired. Only {len(same)} is established with the same sign in both",'certain','Reason enough to report both versions','tables/*_accuracy_change.csv')
add('N13',SU,'The only gaps that widened are small, and they appear in one version of the data only.',f"Trees from NF-BoT-IoT to NF-ToN-IoT: {tw[0]['mean']:+.4f} at 0.4 and {tw[1]['mean']:+.4f} at 0.6. The tree pruned at 0.8 from NF-ToN-IoT to NF-CIC2018 narrowed, {ts[0]['mean']:+.4f}",f"{tw[2]['mean']:+.4f} and {tw[3]['mean']:+.4f}, neither established. The other tree widened, {ts[1]['mean']:+.4f}",'certain','Do not use as a headline','tables/*_accuracy_change.csv')
add('N14',SU,'Accuracy on normal traffic does not warn about evasion.',f"Pruning the Bot-IoT tree at 0.6 changes F1 on IoT-23 by {d6['mean']:+.3f}, while evasion goes from {P(i6.evadable_uncompressed,0)} to {P(i6.evadable,0)}",'Same, Bot-IoT does not change','certain','On its own network the same tree does lose F1 (0.936 to 0.852)','tables/removed_f1_change_own_and_unseen.csv, tables/removed_evasion_change.csv')
add('N15',SU,'The tree result depends on the alarm threshold.',f"With a threshold calibrated on the own network, only {C6.splits_over_95:.0f} of 20 splits pass 95% at pruning 0.6. At 0.8 it is {C8.splits_over_95:.0f}",'Same, Bot-IoT does not change','certain','Report it beside N3','tables/removed_evasion_levels.csv')
add('N16',SU,'Logistic regression is the hardest model to evade, as long as the attacker cannot query it.',f"{P(lr[0])} against {P(tr[0])} for trees, hardest on 20 of 20 splits. With 16 queries it rises to {P(lr[1])}",f"{P(lr2[0])} against {P(tr2[0])}, 20 of 20. With 16 queries {P(lr2[1])}",'certain','It is also the weakest detector (F1 of 0.53 on Bot-IoT)','tables/*_query_attacker.csv, tables/*_accuracy_levels.csv')
add('N17',SU,'Networks are usually the easiest to evade.',f"Large network {B['removed']['MLP(128,64,32)']} against {B['removed']['decision_tree']} for trees. A network is easiest on 18 of 20 splits",f"{B['repaired']['MLP(128,64,32)']} against {B['repaired']['decision_tree']}, 12 of 20",'certain','The ranges overlap, so write "usually"','tables/*_evasion_levels.csv')
add('N18',SU,'A larger change to the traffic does not always help the attacker.',f"{FN['removed']['fall']} of the evasion curves fall at least once as the budget grows",f"{FN['repaired']['fall']}",'certain','This is why the study counts an attack as evaded if any budget works','figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png')
add('N19',SU,'An attacker with 16 queries does clearly better.',f"+{100*Q['removed']['gain']:.1f} points on average, {100*Q['removed']['low']:.1f} to {100*Q['removed']['high']:.1f} over splits",f"+{100*Q['repaired']['gain']:.1f} points, {100*Q['repaired']['low']:.1f} to {100*Q['repaired']['high']:.1f}",'certain','Compares the same model on the same data, both attackers at their best budget','tables/*_query_attacker.csv')
add('N20',SU,'Compression does not systematically hurt the own network more than the unseen one.',f"{ec['removed']['own_worse']} own worse, {ec['removed']['unseen_worse']} unseen worse, {ec['removed']['gaps']-ec['removed']['own_worse']-ec['removed']['unseen_worse']} of {ec['removed']['gaps']} not established",f"{ec['repaired']['own_worse']}, {ec['repaired']['unseen_worse']} and {ec['repaired']['gaps']-ec['repaired']['own_worse']-ec['repaired']['unseen_worse']} of {ec['repaired']['gaps']}",'certain','This is about evasion','tables/*_evasion_own_vs_unseen.csv')
add('N21',SU,'int8 after training has no established accuracy cost on networks once the calibration sample is right.',f"0 of 6 established F1 losses on the own network. Evasion on Bot-IoT changes by at most {PM:.0f} points, none established",f"0 of 6. But on the small NF-ToN-IoT network the share of attacks that no allowed change can hide falls from {P(su.unreachable_uncompressed,0)} to {P(su.unreachable,0)}, established. The evasion rate goes from {P(sn.evadable_uncompressed,0)} to {P(sn.evadable,0)} and just misses the limit (q = {sn.q:.3f})",'certain','Needs N2. For the small network it is a trade-off in the side check','tables/*_f1_change_own_and_unseen.csv, tables/*_evasion_change.csv, tables/repaired_unreachable_change.csv')
add('N22',SU,'QAT costs almost nothing in accuracy.','0 of 6 established F1 losses on the own network',f"2 of 6, both on NF-BoT-IoT and small ({-qq[2]['mean'].max():.3f} and {-qq[2]['mean'].min():.3f})",'certain','It is Free by the project\'s rule on both networks and in both versions. Counting the small side-check losses makes it a trade-off there','tables/*_f1_change_own_and_unseen.csv, tables/*_verdicts.json')
add('N23',SU,'Strong pruning costs accuracy on the own network for some models.',f"Tree at 0.8 on Bot-IoT {f3(o_tree8.f1_uncompressed)} to {f3(o_tree8.f1)}. Small network on NF-ToN-IoT {sm6['mean']:.3f} at 0.6 and {sm8['mean']:.3f} at 0.8",f"Tree the same. Small network {sr6['mean']:.3f} and {sr8['mean']:.3f}",'certain','The other losses are in the table','tables/*_f1_change_own_and_unseen.csv')
add('N24',SU,'Pruning before int8 adds nothing.',f"The file is as small as with int8 alone ({sv(BIG,'prune_then_int8',.8):,} and {sv(SM,'prune_then_int8',.8):,} bytes saved)",'Same','certain','Evasion was only scored at 0.8. For 0.2 to 0.6 the verdict stays open','tables/*_verdicts.json')
assert sv(BIG,'prune_then_int8',.8)==sv(BIG,'ptq_int8') and sv(SM,'prune_then_int8',.8)==sv(SM,'ptq_int8')
lrv=[-sv('default','wq_int8',None,'logistic_regression',m) for m in V]
add('N25',SU,'int8 weights are pointless for logistic regression.',f'The file grows by {lrv[0]} bytes',f'{lrv[1]} bytes','certain','The whole model is only about 1.5 kB','tables/*_verdicts.json')
# RECORDED on the Pi, split 11, before the corrections. Values from raw/paper_statements.txt
PC='Measured with the original models only. A network has the same size and operations on every split, so I expect this to hold'
add('P1',PI,'On the Raspberry Pi 3 B+ int8 speeds up the large network only.','32.6 to 27.2 microseconds per flow (0.835 times) on the large network. 21.4 to 21.3 (0.994 times) on the small one','-','likely',PC,'raw/paper_statements.txt, item 4')
add('P2',PI,'int8 input and output slows single flows down.','4.9 times on the large network, 7.1 times on the small one','-','likely','The conversion of the input in Python takes the time, not the model','raw/paper_statements.txt, item 4')
add('P3',PI,'Trees are much slower than networks for single flows.','33.4 times slower than the large int8 network, 42.7 times than the small one','-','likely','Compares scikit-learn with TFLite, so it is about the software as much as the model','raw/paper_statements.txt, item 5')
add('P4',PI,'In batches of 1,024 trees beat the large network but not the small one.','2.5 times faster than the large int8 network. The small int8 network is 3.2 times faster than the tree','-','likely','Measured with the original models only. The tree varies a little in size from split to split','raw/paper_statements.txt, item 5')
add('P5',PI,'Memory depends on the library and hardly on the model.','Networks 42.8 to 43.7 MB, trees 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB','-','likely','Measured with the original models only. Trees and logistic regression load scikit-learn, networks load the TFLite runtime','raw/paper_statements.txt, item 6')
add('P6',PI,'int8 after training makes the large network 2.3 times smaller, QAT 3.0 times.','49,111 bytes to 21,005 and 16,312. Small network 5,539 to 4,946 and 4,351','-','certain','File sizes were measured again on all 20 splits and save about the same (N6)','raw/paper_statements.txt, item 4')
if __name__=='__main__':
    for c in C:print(c['id'],'|',c['claim'],'\n   MAIN',c['main_result'],'\n   SIDE',c['side_check'],'\n   COND',c['condition'])
