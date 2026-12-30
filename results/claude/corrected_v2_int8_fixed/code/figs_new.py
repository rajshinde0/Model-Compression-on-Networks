"""figs_new.py FIGDIR: int8 recipe figure (old and new recipe) and, if finished, the fresh-start pruning figure."""
import sys,json,glob,os,statistics as st
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
O=sys.argv[1];os.makedirs(O,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'axes.titlesize':8,'axes.labelsize':7.5,'xtick.labelsize':7,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#666'})
BL,OR,GR='#257de0','#f47230','#8a8a8a'
def own(d):
    R={}
    for f in glob.glob(f'/tmp/ed/{d}/removed_*_*-*_*.json'):
        x=json.load(open(f))
        if x['part']!='sk':
            for r in x['accuracy']:R[x['source'],r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
    return R
o,n=own('out'),own('out2')
fig,ax=plt.subplots(2,2,figsize=(7.16,4.4),sharex=True,sharey=True);B='Bot-IoT'
for i,net in enumerate(('128,64,32','32,16')):
    for j,(ti,before,t,l) in enumerate((('int8 only',('fp32_tflite',None),'ptq_int8',None),('pruned at 0.8, then int8',('prune',.8),'prune_then_int8',.8))):
        a=ax[i][j];S=[s for s in range(20) if (B,net,t,l,B,s) in n];a.axvspan(10.5,11.5,color='#000',alpha=.06,lw=0);a.axhline(.5,color='#999',lw=.8,ls=':')
        a.scatter([s-.24 for s in S],[n[(B,net)+before+(B,s)] for s in S],s=15,color=GR,marker='o',zorder=3);a.scatter(S,[o[B,net,t,l,B,s] for s in S],s=16,color=OR,marker='s',zorder=3);a.scatter([s+.24 for s in S],[n[B,net,t,l,B,s] for s in S],s=18,color=BL,marker='^',zorder=3)
        a.set_title(f'MLP ({net}), {ti}',loc='left');a.set_ylim(.45,.95);a.grid(axis='y',alpha=.2,lw=.5);a.set_xticks(range(0,20));a.set_xticklabels([s if s%2==0 else '' for s in range(20)])
        if j==0:a.set_ylabel('Own-network macro-F1')
        if i:a.set_xlabel('Train/test split')
ax[0][0].text(11,.925,"paper's split",ha='center',va='center',fontsize=6.5);ax[1][0].text(-.4,.465,'0.5 = every benign flow is called an attack',fontsize=6.5,color='#444',va='center')
fig.legend(handles=[Line2D([],[],color=GR,marker='o',ls='',ms=4.5,label='Before int8'),Line2D([],[],color=OR,marker='s',ls='',ms=4.5,label="int8, paper's recipe"),Line2D([],[],color=BL,marker='^',ls='',ms=5,label='int8, new recipe (at least 5 flows of each class)')],loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=(0,.055,1,1));fig.savefig(f'{O}/New_int8_old_and_new_recipe_Bot-IoT.png',dpi=300);plt.close(fig)
F={}
for f in glob.glob('/tmp/ed/out_fresh/*.json'):
    x=json.load(open(f))
    for r in x['accuracy']:F[x['source'],r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
if len(glob.glob('/tmp/ed/out_fresh/*.json'))==120:
    SR=['Bot-IoT','NF-BoT-IoT','NF-ToN-IoT'];L=[.2,.4,.6,.8];s=range(20);C=dict(o);C.update(n)
    fig,ax=plt.subplots(2,3,figsize=(7.16,4.1),sharex=True)
    for i,net in enumerate(('128,64,32','32,16')):
        for j,src in enumerate(SR):
            a=ax[i][j];f0=[F[src,net,'fp32_tflite',None,src,k] for k in s];a.axhline(st.fmean(f0),color=GR,lw=1.2,ls='--',zorder=2)
            for D,X,c,mk,dx in((C,L,OR,'s',-.012),(F,[0]+L,BL,'^',.012)):
                v=[[D[src,net,'prune' if l else 'retrain_only',l,src,k] for k in s] for l in X];m=[st.fmean(y) for y in v]
                a.errorbar([l+dx for l in X],m,yerr=[[q-min(y) for q,y in zip(m,v)],[max(y)-q for q,y in zip(m,v)]],color=c,marker=mk,ms=4,lw=1.5,elinewidth=.8,capsize=2,zorder=4)
            a.set_title(f'{src}, MLP ({net})',loc='left');a.grid(alpha=.2,lw=.5);a.set_xticks([0]+L)
            if j==0:a.set_ylabel('Own-network macro-F1')
            if i:a.set_xlabel('Share of weights removed')
    for j in range(3):
        lo=min(a.get_ylim()[0] for a in ax[:,j]);hi=max(a.get_ylim()[1] for a in ax[:,j]);[a.set_ylim(lo,hi) for a in ax[:,j]]
    fig.legend(handles=[Line2D([],[],color=GR,lw=1.2,ls='--',label='Uncompressed'),Line2D([],[],color=OR,marker='s',ms=4,lw=1.5,label="Paper's procedure: each level continues from the last"),Line2D([],[],color=BL,marker='^',ms=4,lw=1.5,label='Each level starts fresh (0 = extra training only)')],loc='lower center',ncol=3,frameon=False,fontsize=7,columnspacing=1.2)
    fig.tight_layout(rect=(0,.06,1,1));fig.savefig(f'{O}/New_pruning_fresh_start_own_network.png',dpi=300)
print(sorted(os.listdir(O)),len(glob.glob('/tmp/ed/out_fresh/*.json')))
