"""figs.py MODE OUTDIR  (MODE: orig|drop|mag)
Paper Fig. 2, 3 and 4 redrawn from the result files of one duration fix. Same data rules, colours and file names as
make_figures.py. Layout changes only: no in-image "F1/F2/F3" titles (they clash with the paper's numbering), larger text,
a marker shape per model as well as a colour, no clipped legend, and the network and seed named in Fig. 3."""
import sys,json,os,re
from collections import defaultdict
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
m,O=sys.argv[1:3];os.makedirs(O,exist_ok=True)
D=f'/tmp/r2/fx/{m}/DOCUMENTATION/';J=lambda p:json.load(open(D+p))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'axes.titlesize':8,'axes.labelsize':7.5,'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#666'})
COL={('decision_tree','default'):'#c44e52',('keras_mlp','128,64,32'):'#4c72b0',('keras_mlp','32,16'):'#55a868'}
MK={('decision_tree','default'):'s',('keras_mlp','128,64,32'):'o',('keras_mlp','32,16'):'^'}
NAME={('decision_tree','default'):'Decision tree',('keras_mlp','128,64,32'):'MLP (128,64,32)',('keras_mlp','32,16'):'MLP (32,16)',('logistic_regression','default'):'Logistic regression'}
P={}
# ---- Fig. 2
C=J('Phase 3/scripts/results_phase3_summary.json')['cells']
fig,ax=plt.subplots(2,2,figsize=(7.16,5.0))
for a,d in zip(ax.ravel(),['Bot-IoT->IoT-23','Bot-IoT->TON_IoT','NF-BoT-IoT->NF-ToN-IoT','NF-ToN-IoT->NF-CIC2018']):
    c=[x for x in C if x['direction']==d];k=lambda x:(x['family'],x['architecture'])
    par={k(x):x['mean_gap_fp32'] for x in c if x['technique'] in('fp32','fp32_tflite')}
    for t in('ccp','prune','prune_then_int8'):
        g=defaultdict(list)
        for x in c:
            if x['technique']==t:g[k(x)].append((x['level'],x['mean_gap_variant'],x['detectable_conservative']))
        for q,p in sorted(g.items()):
            p.sort();X=[0]+[i[0] for i in p];Y=[par[q]]+[i[1] for i in p]
            a.plot(X,Y,'--' if t=='prune_then_int8' else '-',color=COL[q],marker=MK[q],ms=4.2,lw=1.5,zorder=3)
            e=[i for i in p if i[2]];a.scatter([i[0] for i in e],[i[1] for i in e],s=85,facecolors='none',edgecolors='#111',lw=1.3,zorder=5)
            P[f'Fig2 {d} {NAME[q]} {t}']=dict(levels=X,gaps=[round(y,4) for y in Y],established=[i[0] for i in e])
    a.set_title(d.replace('->',' → ')+(' (Panel 2)' if 'CIC' in d else ''));a.axhline(0,color='#999',lw=.7,ls=':');a.grid(alpha=.2,lw=.5);a.set_xticks([0,.2,.4,.6,.8])
fig.supxlabel('Compression level (0 = uncompressed)',fontsize=7.5,y=.1);fig.supylabel('Gap (own-network minus unseen-network macro-F1)',fontsize=7.5,x=.012)
h=[Line2D([],[],color=COL[q],marker=MK[q],ms=4.5,lw=1.5,label=NAME[q]) for q in COL]+[Line2D([],[],color='#555',lw=1.5,label='Pruned'),Line2D([],[],color='#555',lw=1.5,ls='--',label='Pruned, then int8'),Line2D([],[],color='none',marker='o',ms=8,markerfacecolor='none',markeredgecolor='#111',markeredgewidth=1.3,label='Established (conservative floor)')]
fig.legend(handles=h,loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=(.02,.115,1,1),h_pad=1.2)
fig.savefig(f'{O}/F1_gap_vs_level.png',dpi=300);plt.close(fig)
# ---- Fig. 3
E=J('Security/scripts/results_evasion_records.json');G=E['budget_grid'];cv=defaultdict(dict)
for r in E['records']:
    if r.get('direction')=='all' and r.get('eps') and r['eps']>0:cv[(r['family'],r['architecture'],r['technique'],r['level'],r['source'],r['pool'],r['kind'],r['threshold'],r['seed'])][r['eps']]=r['evasion_rate']
F={k:[v[e] for e in G] for k,v in cv.items() if all(v.get(e) is not None for e in G)}
nm=[k for k,y in F.items() if not all(y[i]<=y[i+1]+1e-12 for i in range(len(y)-1))];S=set(nm);share=100*len(nm)/len(F)
assert abs(share/100-J('Security/scripts/results_evasion_summary.json')['frac_curves_non_monotonic'])<1e-9
fig,(L,R)=plt.subplots(1,2,figsize=(7.16,3.5))
for k,y in F.items():
    if k not in S:L.plot(G,y,color='#9a9a9a',lw=.4,alpha=.35,zorder=1)
for k in nm:L.plot(G,F[k],color='#c44e52',lw=.5,alpha=.35,zorder=2)
L.set_title(f'All {len(F):,} curves: {share:.1f}% fall at least once');L.set_ylabel('Evasion rate')
L.legend(handles=[Line2D([],[],color='#c44e52',lw=1.5,label='Falls at least once'),Line2D([],[],color='#9a9a9a',lw=1.5,label='Never falls')],loc='upper center',bbox_to_anchor=(.5,-.2),ncol=2,frameon=False)
drop=lambda k:max(F[k][i]-F[k][i+1] for i in range(len(G)-1));W=[]
for k in sorted(nm,key=lambda k:-drop(k)):   # one curve per model, setting and network, at threshold 0.5 (the calibrated tree rows are copies)
    if k[7]=='fixed_0.5' and all(k[:7]!=w[:7] for w in W):W.append(k)
    if len(W)==6:break
SH={'fp32_tflite':'fp32','ptq_int8':'PTQ int8','qat_int8':'QAT int8','fp32':'unpruned','ccp':'pruned','prune':'pruned','prune_then_int8':'pruned+int8'}
HC=['#2a78d6','#1baf7a','#eda100','#008300','#4a3aa7','#e34948'];HM=['o','s','^','D','v','P']
for i,k in enumerate(W):
    lab=f"{NAME[k[:2]]} {SH[k[2]]}{'' if k[3] is None else f' {k[3]:g}'}, {k[4]} → {k[5].replace('_',' ')}, seed {k[8]}"+('' if k[7]=='fixed_0.5' else ', calibrated')
    if k[6]=='same':lab=lab.replace(f"{k[4]} → {k[5].replace('_',' ')}",f'{k[4]} (own)')
    R.plot(G,F[k],marker=HM[i],ms=4,lw=1.4,color=HC[i],label=lab);P[f'Fig3 reversal {i+1}']=dict(label=lab,rates=[round(y,4) for y in F[k]],largest_drop=round(drop(k),4))
R.set_title('Six models with the largest falls');R.legend(loc='upper center',bbox_to_anchor=(.46,-.2),frameon=False,fontsize=6,handlelength=1.8,labelspacing=.25)
for a in(L,R):a.set_xscale('log');a.set_xticks(G);a.set_xticklabels([f'{g:g}' for g in G]);a.minorticks_off();a.set_xlabel('Perturbation budget ε (log scale)');a.grid(alpha=.2,lw=.5);a.set_ylim(-.03,1.04)
fig.subplots_adjust(left=.065,right=.985,top=.93,bottom=.38,wspace=.14);fig.savefig(f'{O}/F2_evasion_vs_budget.png',dpi=300);plt.close(fig)
P['Fig3 share']=dict(curves=len(F),falling=len(nm),percent=round(share,2))
# ---- Fig. 4: the project's own drawing function; only the in-image title is dropped
src=open('/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts/make_figures.py').read()
n0=len(src);src=re.sub(r"    ax\.set_title\('F3 — what.*?pad=12\)\n",'',src,flags=re.S);assert len(src)<n0
ns={'__name__':'x','__file__':D+'Phase 5/scripts/make_figures.py'};plt.rcdefaults();exec(compile(src,'make_figures.py','exec'),ns);ns['FIGS']=os.path.abspath(O);ns['fig3']()
T=J('Phase 5/scripts/results_tradeoff.json')['rows'];P['Fig4 verdicts']={' '.join(str(x) for x in(r['family'],r['architecture'],r['technique'],r['level'] or '')).strip():r['verdict'] for r in T}
json.dump(P,open(f'{O}/plotted_values.json','w'),indent=1);print(m,'ok',share)
