import json,glob,statistics as st
R={(r['family'],r['source'],r['mode'],r['variant'],r['split']):r for f in glob.glob('splits/*.json') for r in json.load(open(f))}
g=lambda v,s,p:R[('tree','Bot-IoT','asis',v,s)][p]
for ex in(True,False):
    S=[s for s in range(20) if not(ex and s==11)]
    print('excluding published split' if ex else 'all',len(S))
    for v in('full','ccp40','ccp60','ccp80'):
        o=[g(v,s,'same')['ev'] for s in S];u=[g(v,s,'IoT-23')['ev'] for s in S]
        print(v,'own mean %.3f min %.3f max %.3f | unseen mean %.3f <1%%: %d  >85%%: %d  ==100%%: %d'%(st.fmean(o),min(o),max(o),st.fmean(u),sum(x<.01 for x in u),sum(x>.85 for x in u),sum(x>.999 for x in u)))
    lo=[s for s in S if g('full',s,'IoT-23')['ev']<.01]
    print('low unpruned',len(lo),'of which 100% at .6',sum(g('ccp60',s,'IoT-23')['ev']>.999 for s in lo),'never',[s for s in lo if g('ccp80',s,'IoT-23')['ev']<.01])
    print('ccp40 own rise>0.2 while unseen <0.05 rise',[s for s in S if g('ccp40',s,'same')['ev']-g('full',s,'same')['ev']>.2 and g('ccp40',s,'IoT-23')['ev']-g('full',s,'IoT-23')['ev']<.05])
    print('ccp40 unchanged',sum(abs(g('ccp40',s,'same')['ev']-g('full',s,'same')['ev'])<1e-3 for s in S))
    print('own F1 full',round(st.fmean(g('full',s,'same')['f1'] for s in S),3),'split11',g('full',11,'same')['f1'],'IoT F1',round(g('full',11,'IoT-23')['f1'],3))
D=json.load(open('clean/DOCUMENTATION/Security/scripts/results_evasion_records.json'))['records']
import collections
print(D[0].keys())
