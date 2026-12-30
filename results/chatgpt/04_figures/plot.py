"""Run from any directory next to the five exported CSVs. No training or project imports."""
import os,csv,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix='edi_charts_'))
out.mkdir(exist_ok=True,parents=True)
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
os.environ['MPLCONFIGDIR']=str(out/'mpl')
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection
from matplotlib.ticker import PercentFormatter,NullLocator,StrMethodFormatter,MaxNLocator
from collections import Counter
import numpy as np
ink='#152c40';slate='#486075';grid='#d6e0e5';teal='#007a70';orange='#b74517';blue='#2558a3';grey='#8595a4';purple='#72499c'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':ink,'axes.labelcolor':slate,'xtick.color':slate,'ytick.color':slate,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.major.size':0,'ytick.major.size':0,'pdf.fonttype':42,'axes.titlecolor':ink,'axes.axisbelow':True})
def table(name):return list(csv.DictReader((base/(name+'.csv')).open(encoding='utf-8-sig')))
def read(name):return [r for r in table(name) if r['version']==mode]
def page(n,title,subtitle,h=6.9):
 f=plt.figure(figsize=(12,h),facecolor='white')
 f.text(.056,.93,title,size=18,weight='bold')
 f.text(.95,.935,mode,size=11,ha='right',color=teal,weight='bold')
 f.text(.056,.882,subtitle,size=11,color=slate)
 return f
def export(f,name):
 d=out/mode;d.mkdir(exist_ok=True)
 for ext in ['png','pdf']:
  f.savefig(d/(name+'.'+ext),dpi=300,facecolor='white')
 plt.close(f)
def line(c,label,sty='-',mark=None):
 return Line2D([],[],color=c,lw=2,ls=sty,label=label,marker=mark,markersize=5)
def f1():
 data=read('clean')
 f=page(1,'Generalization gap by compression level','Same-network minus cross-network macro-F1 at a fixed 0.5 threshold. Rings mark changes exceeding the floor in absolute value.',8.4)
 axs=f.subplots(2,2)
 f.subplots_adjust(left=.08,bottom=.18,right=.975,top=.796,wspace=.21,hspace=.5)
 pairs=[('Bot-IoT','IoT-23'),('Bot-IoT','TON_IoT'),('NF-BoT-IoT','NF-ToN-IoT'),('NF-ToN-IoT','NF-CIC2018')]
 arms=[('default',orange,'Tree','o'),('128,64,32',blue,'MLP (128, 64, 32)','s'),('32,16',teal,'MLP (32, 16)','^')]
 for ax,(s,t) in zip(axs.flat,pairs):
  ax.set_title(s+'  →  '+t,loc='left',size=12,weight='bold',pad=10)
  ax.grid(axis='y',color=grid,lw=.7)
  for arch,color,label,mk in arms:
   group=[r for r in data if r['source']==s and r['target_or_pool']==t and r['architecture']==arch and r['family']!='logistic_regression']
   parent=next(x for x in group if x['technique'].startswith('fp32'))
   for method in (['ccp'] if arch=='default' else ['prune','prune_then_int8']):
    z=[parent]+sorted([r for r in group if r['technique']==method],key=lambda r:float(r['level']))
    assert len(z)==5
    xx=[float(r['level'] or 0) for r in z];yy=[float(r['gap']) for r in z]
    for r,y in zip(z,yy):assert abs(y-yy[0]-float(r['delta']))<1e-10
    ax.plot(xx,yy,ls='--' if method=='prune_then_int8' else '-',lw=1.9,marker=mk,ms=5,color=color)
    for x,y,r in zip(xx,yy,z):
     if int(r['established']):ax.scatter([x],[y],s=138,facecolors='none',edgecolors=ink,lw=1.3,zorder=6)
  ax.margins(x=.06,y=.12);ax.yaxis.set_major_locator(MaxNLocator(5))
  if ax.get_ylim()[0]<0:ax.axhline(0,color=slate,lw=1,ls=':')
  ax.set_xticks([0,.2,.4,.6,.8],['FP32','20%','40%','60%','80%'])
  ax.set_ylabel('Macro-F1 gap')
 f.legend(handles=[line(c,n,'-',mk) for a,c,n,mk in arms]+[line(slate,'Pruning + int8','--')],ncol=4,frameon=False,loc='lower center',bbox_to_anchor=(.5,.078))
 f.text(.5,.045,'Horizontal axis shows target pruning level. Solid lines show pruning alone. NF models use three seeds per arm.',ha='center',size=10,color=slate)
 export(f,'F1_gap_vs_level')
def f2():
 rows=read('curves');n=len(rows);dec=sum(int(r['decrease']) for r in rows)
 x=[.12,.45,1.6,5.6,20,69]
 def values(r):return [float(r[str(e)]) for e in x]
 def axis(ax):
  ax.set_xscale('log');ax.set_xlim(.092,90);ax.set_ylim(-.035,1.035);ax.xaxis.set_minor_locator(NullLocator())
  ax.set_xticks(x,[str(e) for e in x]);ax.set_yticks([0,.25,.5,.75,1])
  ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0));ax.grid(axis='y',color=grid,lw=.7)
 f=page(2,'Evasion across six budget settings',f'{dec:,} of {n:,} complete curves ({dec/n:.1%}) show at least one decrease between adjacent budgets. Each curve represents one cell and seed.',7.4)
 f.text(.077,.795,'All complete curves',size=13,weight='bold')
 f.text(.541,.795,'Six largest single-step decreases',size=13,weight='bold')
 ax=f.add_axes([.077,.212,.398,.535]);axis(ax)
 for flag,c,alpha,lw in [(0,grey,.17,.68),(1,orange,.34,.85)]:
  paths=[list(zip(x,values(r))) for r in rows if int(r['decrease'])==flag]
  ax.add_collection(LineCollection(paths,colors=c,alpha=alpha,linewidths=lw))
 ax.set_ylabel('Evasion rate',labelpad=7)
 ax.legend(handles=[line(orange,'At least one decrease'),line(grey,'No decrease')],loc='upper left',bbox_to_anchor=(-.035,-.088),frameon=False,ncol=2,fontsize=9.6)
 worst=sorted(rows,key=lambda r:-float(r['largest_drop']))[:6]
 assert all(r['source']=='NF-ToN-IoT' and r['pool']=='NF-CIC2018' for r in worst)
 f.text(.541,.754,'NF-ToN-IoT  →  NF-CIC2018',color=slate,size=10.5)
 for i,r in enumerate(worst):
  y=values(r);j=int(np.argmax(-np.diff(y)))
  a=f.add_axes([.545+(i%2)*.232,.571-(i//2)*.179,.193,.102]);axis(a)
  a.set_yticks([0,1],['0','100%']);a.tick_params(labelsize=7.5,pad=2)
  if i<4:a.set_xticklabels([])
  a.plot(x,y,marker='o',ms=3,lw=1.5,color=blue)
  a.plot(x[j:j+2],y[j:j+2],marker='o',ms=3,lw=2.4,color=orange)
  name={'fp32':'Tree FP32','ccp':'Tree','prune_then_int8':'MLP + int8','fp32_tflite':'MLP FP32','ptq_int8':'MLP PTQ'}[r['technique']]
  if r['level']:name+=f" {float(r['level']):.0%}"
  th='0.5' if r['threshold']=='fixed_0.5' else 'cal.'
  a.set_title(f"{name} · {th} · s{r['seed']}",size=9,weight='bold',loc='left',pad=6)
 f.text(.541,.123,'MLP (128, 64, 32)    ·    cal. = calibrated    ·    s = seed',size=9.5,color=slate)
 f.text(.5,.064,'Perturbation budget ε on a log scale   •   Combined direction   •   NF neural seeds 0–2 and recorded Bot-IoT neural seeds 0–9',size=9.6,ha='center',color=slate)
 export(f,'F2_evasion_vs_budget')
def f3():
 rows=read('tradeoff')
 f=page(3,'Storage savings and single-flow latency','Original Raspberry Pi measurements with verdicts recalculated from the clean and security results.',7.2)
 ax=f.add_axes([.084,.224,.879,.575])
 ax.set_yscale('log');ax.set_xlim(-3000,36500);ax.set_ylim(.716,9)
 ax.set_yticks([.8,1,1.25,2,3,5,7],['0.8×','1×','1.25×','2×','3×','5×','7×'])
 ax.yaxis.set_minor_locator(NullLocator());ax.set_xticks(np.arange(0,35001,5000));ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
 ax.grid(axis='y',color=grid,lw=.7);ax.axhline(1,color=grey,lw=1);ax.axvline(0,color=grey,lw=1,ls=':')
 ax.set_ylabel('Latency relative to FP32  (log scale)',labelpad=10);ax.set_xlabel('Bytes saved relative to FP32',labelpad=9)
 colors={'NOT WORTH IT':grey,'TRADE-OFF':orange,'UNRESOLVED':purple,'FREE':teal,'BAD TRADE':'#a12252'}
 counts=Counter(r['verdict'] for r in rows)
 for r in rows:
  b,l=float(r['historical_bytes_saved']),float(r['historical_latency_ratio'])
  c=colors[r['verdict']]
  ax.scatter([b],[l],s=120 if r['verdict']=='UNRESOLVED' else 66,edgecolor='white',linewidth=.7,color=c,zorder=4 if r['verdict']=='UNRESOLVED' else 5)
  big=r['architecture']=='128,64,32';m=r['technique']
  def label(label,xx,yy,align='center'):
   ax.annotate(label,(b,l),xytext=(xx,yy),ha=align,va='center',fontsize=9.7,weight='normal',arrowprops=dict(arrowstyle='-',color=grey,shrinkB=6,lw=.9,connectionstyle='angle,angleA=180,angleB=90,rad=4' if align=='left' and yy!=l else 'arc3'))
  if m=='ptq_int8_io':label(('Large' if big else 'Small')+' MLP · int8 I/O',b+1800,l,'left')
  if m=='ccp':label(f"Tree {float(r['level']):.0%}",b,1.24)
  if m=='qat_int8':
   if big:label('Large MLP\nQAT',32799,1.37)
   else:label('Small MLP · QAT',4500,1.90,'left')
  if m=='ptq_int8':
   if big:label('Large MLP · PTQ and\npruning + int8',25000,1.48)
   else:label('Small MLP · PTQ and pruning + int8',4300,2.77,'left')
  if m=='wq_int8':label('LR and eight plain-pruning points',3550,4.04,'left')
 f.legend(handles=[Line2D([],[],ls='',marker='o',ms=8,color=c,label=v.title()+f' ({counts[v]})') for v,c in colors.items() if counts[v]],frameon=False,ncol=4,loc='lower center',bbox_to_anchor=(.5,.071))
 f.text(.5,.045,'Several points overlap. “Free” means no penalty cleared the project floor in the measured comparisons.',color=slate,size=10,ha='center')
 export(f,'F3_tradeoff_scatter')
for mode in ['REPAIRED','REMOVED']:
 f1();f2();f3()
 print(mode,'completed')

