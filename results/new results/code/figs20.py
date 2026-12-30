"""figs20.py RESDIR FIGDIR: paper Figs 2, 3 and 4 redrawn from the 20-split results, plus one new figure on the int8 failure."""
import sys,json,os,re,shutil,statistics as st
from collections import defaultdict
RES,O=sys.argv[1:3];os.makedirs(O,exist_ok=True);sys.argv=['x',RES]
import analyse as an,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
RC={'font.family':'DejaVu Sans','font.size':7.5,'axes.titlesize':8,'axes.labelsize':7.5,'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#666'}
plt.rcParams.update(RC);BL,OR,AQ,GR='#257de0','#f47230','#00b894','#8a8a8a'
FAM=[('decision_tree','default'),('keras_mlp','128,64,32'),('keras_mlp','32,16')];NM={FAM[0]:'Decision tree',FAM[1]:'MLP (128,64,32)',FAM[2]:'MLP (32,16)',('logistic_regression','default'):'Logistic regression'}
DR=[('Bot-IoT','IoT-23'),('Bot-IoT','TON_IoT'),('NF-BoT-IoT','NF-ToN-IoT'),('NF-ToN-IoT','NF-CIC2018')]
import verdicts;V=verdicts.build()
for m,z in an.S.items():
    tag='duration_'+m;lev={(r['family'],r['architecture'],r['technique'],r['level'],r['source'],r['unseen']):r for r in z['lev']};est={(r['family'],r['architecture'],r['technique'],r['level'],r['source'],r['unseen']) for r in z['acc'] if r['established']}
    # Fig 2
    fig,ax=plt.subplots(3,4,figsize=(7.16,5.6),sharex=True,sharey=True)
    for i,f in enumerate(FAM):
        for j,(s,t) in enumerate(DR):
            a=ax[i][j];b=lev[f+(('fp32_tflite' if i else 'fp32'),None,s,t)]
            for tech,c,ls,mk in((('ccp',BL,'-','o'),) if i==0 else (('prune',BL,'-','o'),('prune_then_int8',OR,'--','s'))):
                L=[l for l in(.2,.4,.6,.8) if f+(tech,l,s,t) in lev];R=[b]+[lev[f+(tech,l,s,t)] for l in L];X=[0]+L
                a.fill_between(X,[r['gap_lowest'] for r in R],[r['gap_highest'] for r in R],color=c,alpha=.13,lw=0)
                a.plot(X,[r['gap'] for r in R],ls,color=c,marker=mk,ms=3.6,lw=1.6,zorder=4)
                e=[(l,lev[f+(tech,l,s,t)]['gap']) for l in L if f+(tech,l,s,t) in est];a.scatter([x for x,_ in e],[y for _,y in e],s=62,facecolors='none',edgecolors='#111',lw=1.1,zorder=5)
                P=[an.pub_acc[f+(tech,l,s,t)] for l in L];a.plot(X,[P[0]['mean_gap_fp32']]+[p['mean_gap_variant'] for p in P],ls,color=GR,lw=1.1,zorder=3)
            a.axhline(0,color='#999',lw=.7,ls=':');a.grid(alpha=.2,lw=.5);a.set_xticks([0,.2,.4,.6,.8])
            if i==0:a.set_title(f'{s}\n→ {t}')
            if j==0:a.set_ylabel(NM[f])
    fig.supxlabel('Compression level (0 = uncompressed)',fontsize=7.5,y=.108);fig.supylabel('Accuracy gap (own-network minus unseen-network macro-F1)',fontsize=7.5,x=.008)
    h=[Line2D([],[],color=BL,marker='o',ms=4,lw=1.6,label='Pruned, 20-split average'),Line2D([],[],color=OR,marker='s',ms=4,lw=1.6,ls='--',label='Pruned then int8, 20-split average'),Patch(color=BL,alpha=.2,label='Lowest to highest split'),Line2D([],[],color=GR,lw=1.1,label='Paper (one split), same line styles'),Line2D([],[],color='none',marker='o',ms=7.5,markerfacecolor='none',markeredgecolor='#111',markeredgewidth=1.1,label='Established change')]
    fig.legend(handles=h,loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=(.02,.115,1,1),h_pad=.8,w_pad=.6);fig.savefig(f'{O}/Fig2_gap_vs_level_20_splits_{tag}.png',dpi=300);plt.close(fig)
    # Fig 3
    G=defaultdict(dict)
    for x in an.RUN[m]:
        for r in x['evasion']:
            if r['direction']=='all' and r['evasion_rate'] is not None:G[an.VK(r)+(r['pool'],r['kind'],r['threshold'],r['split'],r['seed'])][r['eps']]=r['evasion_rate']
    E=sorted({e for c in G.values() for e in c});F={k:[c[e] for e in E] for k,c in G.items() if len(c)==len(E)};fall=lambda y:any(a>b+1e-12 for a,b in zip(y,y[1:]))
    H=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for k,y in F.items():
        for g in(k[:2],'all'):H[g][k[8]][k[:8]].append(fall(y))
    sh={g:{s:100*st.fmean(st.fmean(v) for v in c.values()) for s,c in d.items()} for g,d in H.items()}
    fig,(L,R)=plt.subplots(1,2,figsize=(7.16,3.5));O_=['all']+FAM+[('logistic_regression','default')]
    for i,g in enumerate(O_):
        v=[sh[g][s] for s in sorted(sh[g])];y=len(O_)-1-i;L.scatter(v,[y+((j%5)-2)*.07 for j in range(len(v))],s=13,color=BL,alpha=.55,lw=0,zorder=3);L.plot([st.fmean(v)]*2,[y-.27,y+.27],color='#111',lw=1.8,zorder=4);L.text(min(100,max(v))+2.5,y,f'{st.fmean(v):.0f}%',va='center',fontsize=7.5)
    L.scatter([39.9],[len(O_)-1-.38],marker='^',s=30,color=GR,zorder=5);L.set_yticks(range(len(O_)));L.set_yticklabels((['All models']+[NM[g] for g in O_[1:]])[::-1]);L.set_xlim(0,112);L.set_xticks([0,25,50,75,100]);L.set_ylim(-.6,len(O_)-.4);L.set_xlabel('Curves that fall at least once (%)');L.set_title('Share of falling curves, one dot per split');L.grid(axis='x',alpha=.2,lw=.5)
    L.legend(handles=[Line2D([],[],color='#111',lw=1.8,label='20-split average'),Line2D([],[],color=GR,marker='^',ls='',ms=5,label="Paper, one split (39.9%)")],loc='upper center',bbox_to_anchor=(.36,-.2),frameon=False,ncol=2,columnspacing=1)
    drop=lambda k:max(a-b for a,b in zip(F[k],F[k][1:]));W=[]
    for k in sorted((k for k in F if fall(F[k]) and k[7]=='fixed_0.5'),key=lambda k:-drop(k)):
        if all((k[:2],k[4])!=(w[:2],w[4]) for w in W):W.append(k)
        if len(W)==5:break
    SH={'fp32_tflite':'uncompressed','ptq_int8':'PTQ int8','qat_int8':'QAT int8','fp32':'uncompressed','ccp':'pruned','prune':'pruned','prune_then_int8':'pruned+int8'}
    for k,c,mk in zip(W,[BL,OR,AQ,'#6a4ce2','#ec4647'],'osD^v'):
        w=f'{k[4]} (own)' if k[6]=='same' else f'{k[4]} → {k[5]}';R.plot(E,F[k],marker=mk,ms=4,lw=1.4,color=c,label=f"{NM[k[:2]]} {SH[k[2]]}{'' if k[3] is None else f' {k[3]:g}'}, {w}, split {k[8]}")
    R.set_xscale('log');R.set_xticks(E);R.set_xticklabels([f'{e:g}' for e in E]);R.minorticks_off();R.set_ylim(-.03,1.04);R.grid(alpha=.2,lw=.5);R.set_xlabel('Perturbation budget ε (log scale)');R.set_ylabel('Evasion rate');R.set_title('Largest fall per model and training network (top 5)');R.legend(loc='upper center',bbox_to_anchor=(.44,-.2),frameon=False,fontsize=6,labelspacing=.3)
    fig.subplots_adjust(left=.165,right=.985,top=.93,bottom=.36,wspace=.2);fig.savefig(f'{O}/Fig3_evasion_vs_budget_20_splits_{tag}.png',dpi=300);plt.close(fig)
    # Fig 4, the project's own drawing function
    B=f'/tmp/ed/fx/{m}/DOCUMENTATION/';shutil.rmtree(f'/tmp/ed/fx/{m}',ignore_errors=True);shutil.copytree('/tmp/r2/fx/orig/DOCUMENTATION/',B)
    json.dump(dict(rule=verdicts.T.RULE,rows=V[m]),open(B+'Phase 5/scripts/results_tradeoff.json','w'),default=lambda o:o.item())
    src=open('/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts/make_figures.py').read();n0=len(src);src=re.sub(r"    ax\.set_title\('F3 — what.*?pad=12\)\n",'',src,flags=re.S);assert len(src)<n0
    for a,b in(("edgecolor='#222', lw=0.9, alpha=0.92, zorder=4)","edgecolor='#d01c1f' if any(o['established_drop'] for o in r['own_f1'].values()) else '#222',\n                   lw=2.6 if any(o['established_drop'] for o in r['own_f1'].values()) else 0.9, alpha=0.92, zorder=4)"),
        ("for v in present], fontsize=8.8","for v in present]+[Line2D([], [], marker='o', ms=9, color='none', markerfacecolor='white', markeredgecolor='#d01c1f', markeredgewidth=2.4, label='own-network accuracy falls (not in the rule)')], fontsize=8.8"),
        ("bbox_to_anchor=(0.62, 0.99)","bbox_to_anchor=(0.56, 0.99)")):
        assert src.count(a)>=1,a;i=src.rindex(a);src=src[:i]+b+src[i+len(a):]
    ns={'__name__':'x','__file__':B+'Phase 5/scripts/make_figures.py'};plt.rcdefaults();exec(compile(src,'make_figures.py','exec'),ns);ns['FIGS']=os.path.abspath(O);ns['fig3']();os.replace(f'{O}/F3_tradeoff_scatter.png',f'{O}/Fig4_tradeoff_20_splits_{tag}.png');plt.rcParams.update(RC)
    json.dump(dict(fig3_share_percent={('all models' if g=='all' else NM[g]):{str(s):round(x,2) for s,x in sorted(d.items())} for g,d in sh.items()},fig3_examples=[dict(model=' '.join(str(x) for x in k if x is not None),budgets=E,rates=[round(y,4) for y in F[k]]) for k in W]),open(f'{RES}/fig3_values_{m}.json','w'),indent=1)
# New figure: int8 on Bot-IoT
if not os.environ.get('SKIP_INT8_FIGURE') and os.path.exists('/tmp/ed/ptq_benign_calibration.json'):
    X=json.load(open('/tmp/ed/ptq_benign_calibration.json'));fix={(d['architecture'],d['split']):next(r['macro_f1_at_0.5'] for r in d['accuracy'] if r['kind']=='same') for d in X};A={}
    for x in an.RUN['removed']:
        if x['source']=='Bot-IoT':
            for r in x['accuracy']:
                if r['kind']=='same' and r['family']=='keras_mlp':A[r['architecture'],r['technique'],r['level'],x['split']]=r['macro_f1_at_0.5']
    fig,ax=plt.subplots(2,1,figsize=(7.16,4.3),sharex=True,sharey=True)
    for a,n in zip(ax,('128,64,32','32,16')):
        s=range(20);o=[A[n,'fp32_tflite',None,i] for i in s];q=[A[n,'ptq_int8',None,i] for i in s];z=[fix[n,i] for i in s]
        a.axvspan(10.5,11.5,color='#000',alpha=.06,lw=0);a.axhline(.5,color='#999',lw=.8,ls=':')
        a.scatter([i-.2 for i in s],o,s=24,color=GR,marker='o',zorder=3);a.scatter(s,q,s=26,color=OR,marker='s',zorder=3);a.scatter([i+.2 for i in s],z,s=28,color=BL,marker='^',zorder=3)
        a.set_title('MLP ('+n+')',loc='left');a.set_ylabel('Own-network macro-F1');a.set_ylim(.45,.9);a.grid(axis='y',alpha=.2,lw=.5);a.set_xticks(list(s))
    ax[0].text(11,.875,"paper's split",ha='center',va='center',fontsize=7);ax[1].text(.0,.462,'0.5 = every benign flow is called an attack',fontsize=7,color='#444',va='center');ax[1].set_xlabel('Train/test split')
    fig.legend(handles=[Line2D([],[],color=GR,marker='o',ls='',ms=5,label='Uncompressed'),Line2D([],[],color=OR,marker='s',ls='',ms=5,label="int8, paper's calibration sample"),Line2D([],[],color=BL,marker='^',ls='',ms=5,label='int8, 5 benign flows added to the sample')],loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=(0,.055,1,1));fig.savefig(f'{O}/New_int8_failure_on_Bot-IoT.png',dpi=300)
print('ok',os.listdir(O))
