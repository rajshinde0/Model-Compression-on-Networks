import json,glob,statistics as st,csv
R=[r for f in glob.glob('splits/*.json') for r in json.load(open(f))]
fam={'lr':'Logistic regression','tree':'Decision tree','32-16':'MLP (32,16)','128-64-32':'MLP (128,64,32)'}
out=[]
for mode in('asis','drop','mag'):
    print('==',mode)
    S={}
    for f in fam:
        per=[]
        for s in range(20):
            v=[]
            src3=[('Bot-IoT','asis'),('NF-BoT-IoT',mode),('NF-ToN-IoT',mode)]
            for so,m in src3:
                r=[x for x in R if x['family']==f and x['source']==so and x['mode']==m and x['variant']=='full' and x['split']==s]
                if r:v+=[d['ev'] for k,d in r[0].items() if isinstance(d,dict) and d['ev'] is not None]
            if v:per.append((s,st.fmean(v),len(v)))
        S[f]=dict((s,x) for s,x,_ in per)
        a=[x for _,x,_ in per]
        print(fam[f],len(a),'pools',per[0][2],'mean %.1f min %.1f max %.1f'%(100*st.fmean(a),100*min(a),100*max(a)),'split11',round(100*S[f].get(11,float('nan')),1))
        out.append([mode,fam[f],len(a),round(100*st.fmean(a),1),round(100*min(a),1),round(100*max(a),1)])
    c=[s for s in range(10)]
    print('ranking per split 0-9:');
    from collections import Counter
    print(Counter(tuple(sorted(fam,key=lambda f:S[f][s])) for s in c))
    print('lr lowest',sum(min(fam,key=lambda f:S[f][s])=='lr' for s in c),'128 highest of LR/tree/128',sum(S['128-64-32'][s]>max(S['tree'][s],S['lr'][s]) for s in c),'tree beats 128',sum(S['tree'][s]>S['128-64-32'][s] for s in c), 'tree mean over 0-9',round(100*st.fmean(S['tree'][s] for s in c),1))
w=csv.writer(open('splits_family_ranking.csv','w',newline=''));w.writerow('data model splits evadable_mean_pct min_pct max_pct'.split());w.writerows(out)
