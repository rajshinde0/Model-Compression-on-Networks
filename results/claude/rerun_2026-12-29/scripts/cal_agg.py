import json,glob,csv,statistics as st
R=[r for a in(0,5,10,15) for r in json.load(open(f'/tmp/r2/cal_{a}.json'))]
w=csv.writer(open('/tmp/r2/deliver/cal.csv','w',newline=''));w.writerow('split variant calibrated_threshold network threshold evadable macro_f1 share_flagged_attacks false_alarm_rate'.split())
for r in R:
    for p in('Bot-IoT','IoT-23','TON_IoT'):
        for n in('fixed','calibrated'):x=r[p][n];w.writerow([r['split'],r['variant'],r['thr'],p+(' (own)' if p=='Bot-IoT' else ''),n,round(x['ev'],4),round(x['f1'],4),round(x['detected'],4),round(x['false_alarm'],4)])
for v in('full','ccp40','ccp60','ccp80'):
    S=[r for r in R if r['variant']==v]
    print(v,len(S),'thr min/med/max',min(r['thr'] for r in S),st.median(r['thr'] for r in S),max(r['thr'] for r in S))
    for p in('Bot-IoT','IoT-23','TON_IoT'):
        for n in('fixed','calibrated'):
            e=[r[p][n]['ev'] for r in S];print('   ',p,n,'ev mean %.3f >95%%:%d <5%%:%d'%(st.fmean(e),sum(x>.95 for x in e),sum(x<.05 for x in e)),'F1 %.3f det %.3f FA %.3f'%tuple(st.fmean(r[p][n][k] for r in S) for k in('f1','detected','false_alarm')))
for r in R:
    if r['split']==11:print(r['variant'],r['thr'],{p:{n:{k:round(z,3) for k,z in r[p][n].items()} for n in r[p]} for p in('Bot-IoT','IoT-23')})
