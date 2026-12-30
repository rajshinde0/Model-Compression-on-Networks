"""own_check.py trees|nets SOURCE MODE SEED_FROM SEED_TO
A second implementation that imports nothing from the project: own split, preprocessing, metrics, attack, neural network
(numpy), int8 quantization and pruning. Only the tree fitting itself comes from scikit-learn.
Every repeat uses a NEW train/test split as well as a new model seed (the project fixes the split at 11)."""
import os,sys,json,numpy as np,pandas as pd
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
what,src,mode,a,b=sys.argv[1:6];a,b=int(a),int(b)
B='/tmp/r2/clean/DOCUMENTATION/Phase 0/frozen/';N=['duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
TG={'Bot-IoT':['IoT-23','TON_IoT'],'NF-BoT-IoT':['NF-ToN-IoT'],'NF-ToN-IoT':['NF-CIC2018']}[src]
EPS=[.12,.45,1.6,5.6,20.,69.]
def load(kind,n):
    d=pd.read_parquet(f'{B}{kind}_{n}.parquet')
    p=d.proto.astype(str).values;c=np.select([p=='tcp',p=='udp',p=='icmp'],[0,1,2],3).astype(float)
    X=np.column_stack([c]+[d[k].values.astype(float) for k in N]);y=d.y.values.astype(int);t=X[:,1]
    if mode in('removed','removed_keep_duplicates'):X[:,1]=0
    elif mode=='repaired':w=t>4000;X[w,1]=np.maximum(2**32/1e6-t[w],0)
    elif mode=='zero_or_not':X[:,1]=(t>0).astype(float)
    if kind=='source' and mode in('removed','repaired','zero_or_not'):
        _,i=np.unique(np.column_stack([X,y]),axis=0,return_index=True);i.sort();X,y=X[i],y[i]
    return X,y
def split(y,s):
    r=np.random.default_rng(1000+s);te=[]
    for c in(0,1):
        i=np.flatnonzero(y==c);r.shuffle(i);te.append(i[:round(.1*len(i))])
    m=np.zeros(len(y),bool);m[np.concatenate(te)]=True;return ~m,m
def f1(y,p):
    o=0
    for c in(0,1):
        tp=((p==c)&(y==c)).sum();q=(p==c).sum()+(y==c).sum();o+=2*tp/q if q else 0
    return o/2
def auc(y,s):
    u,inv,n=np.unique(s,return_inverse=True,return_counts=True);r=np.cumsum(n)-(n-1)/2
    n1=y.sum();return (r[inv][y==1].sum()-n1*(n1+1)/2)/(n1*(len(y)-n1))
def attack(X,e):
    Z=X.copy()
    if not mode.startswith('removed'):Z[:,1]=X[:,1]*(1+e)+e
    Z[:,4]=np.round(X[:,4]*(1+e)+e)
    Z[:,2]=np.maximum(X[:,2]*(1+e)+100*e,X[:,2]+(Z[:,4]-X[:,4]));return Z
def evadable(score,X,y):
    A=X[y==1];d=score(A)>=.5;A=A[d]
    if not len(A):return None
    ev=np.zeros(len(A),bool)
    for e in EPS:ev|=score(attack(A,e))<.5
    return float(ev.mean())
S=load('source',src);T={t:load('target',t) for t in TG};out=[]
def rec(seed,name,score,Xs,ys,sec=True,**k):
    r=dict(seed=seed,variant=name,**k)
    for n,(X,y) in dict(same=(Xs,ys),**T).items():
        p=score(X);r[n]=dict(f1=f1(y,(p>=.5).astype(int)),auc=auc(y,p),base=max(f1(y,np.ones_like(y)),f1(y,np.zeros_like(y))),benign=int((y==0).sum()),ev=evadable(score,X,y) if sec and mode!='zero_or_not' else None)
    out.append(r)
if what=='trees':
    from sklearn.tree import DecisionTreeClassifier as DT
    for s in range(a,b):
        tr,te=split(S[1],s);X,y=S[0][tr],S[1][tr];kw=dict(max_depth=8,class_weight='balanced',random_state=s)
        full=DT(**kw).fit(X,y);n0=full.tree_.node_count
        C=[(DT(ccp_alpha=al,**kw).fit(X,y)) for al in full.cost_complexity_pruning_path(X,y).ccp_alphas if al>0]
        for name,t in [('full',full)]+[(f'ccp{int(q*100)}',min(C,key=lambda c:abs(1-c.tree_.node_count/n0-q))) for q in(.4,.6,.8)]:
            rec(s,name,lambda Z,t=t:t.predict_proba(Z)[:,1],S[0][te],S[1][te],nodes=int(t.tree_.node_count))
else:
    def smooth(X):return np.column_stack([X[:,0]==c for c in range(4)]+[np.log1p(np.maximum(X[:,1:],0))]).astype(np.float32)
    sig=lambda z:1/(1+np.exp(-np.clip(z,-40,40)))
    def fwd(W,X,Q=None):
        h=[X];q=(lambda i,v:v) if Q is None else Q
        x=q(0,X)
        for i,(w,b_) in enumerate(W):
            x=x@w+b_
            if i<len(W)-1:x=q(i+1,np.maximum(x,0));h.append(x)
        return h,x[:,0]
    def train(W,X,y,cw,rng,epochs,val=None,mask=None,lr=1e-3,bs=256):
        m=[[np.zeros_like(p) for p in w] for w in W];v=[[np.zeros_like(p) for p in w] for w in W];t=0;best=(9e9,None);bad=0
        for ep in range(epochs):
            o=rng.permutation(len(X))
            for j in range(0,len(o),bs):
                i=o[j:j+bs];h,z=fwd(W,X[i]);g=((sig(z)-y[i])*cw[y[i]]/len(i)).astype(np.float32)[:,None];t+=1
                for L in range(len(W)-1,-1,-1):
                    gw,gb=h[L].T@g,g.sum(0)
                    if L:gn=(g@W[L][0].T)*(h[L]>0)
                    if mask is not None:gw*=mask[L]
                    for k,gr in((0,gw),(1,gb)):
                        m[L][k]=.9*m[L][k]+.1*gr;v[L][k]=.999*v[L][k]+.001*gr*gr
                        W[L][k]-=(lr*(m[L][k]/(1-.9**t))/(np.sqrt(v[L][k]/(1-.999**t))+1e-7)).astype(np.float32)
                    if L:g=gn
            if val is not None:
                z=fwd(W,val[0])[1];p=np.clip(sig(z),1e-7,1-1e-7);l=-(val[1]*np.log(p)+(1-val[1])*np.log(1-p)).mean()
                if l<best[0]:best=(l,[[p.copy() for p in w] for w in W]);bad=0
                else:
                    bad+=1
                    if bad>=8:break
        return best[1] if val is not None else W
    def quant(W,cal):
        """int8: symmetric per-output-channel weights, asymmetric min-max activations from source calibration rows."""
        h,_=fwd(W,cal);R=[(min(float(x.min()),0),max(float(x.max()),1e-6)) for x in h]
        def qa(i,x):
            lo,hi=R[i];s=(hi-lo)/255;return (np.clip(np.round((x-lo)/s),0,255)*s+lo).astype(np.float32)
        WQ=[]
        for w,b_ in W:
            s=np.abs(w).max(0)/127;s[s==0]=1;WQ.append([(np.round(w/s)*s).astype(np.float32),b_])
        return lambda X:sig(fwd(WQ,X,qa)[1])
    for s in range(a,b):
        tr,te=split(S[1],s);F=smooth(S[0]);mu,sd=F[tr].mean(0),F[tr].std(0);sd[sd==0]=1;P=lambda X:(smooth(X)-mu)/sd
        X,y=P(S[0][tr]),S[1][tr];n=len(y);cw=np.array([n/(2*(y==0).sum()),n/(2*(y==1).sum())],np.float32);cal=P(S[0][te]);cal=cal[np.random.default_rng(0).permutation(len(cal))[:200]]
        for arch in((128,64,32),(32,16)):
            rng=np.random.default_rng(s);sz=[9,*arch,1];W=[[rng.uniform(-1,1,(p,q)).astype(np.float32)*np.sqrt(6/(p+q)).astype(np.float32),np.zeros(q,np.float32)] for p,q in zip(sz,sz[1:])]
            o=rng.permutation(n);k=n//10;W=train(W,X[o[k:]],y[o[k:]],cw,rng,120,val=(X[o[:k]],y[o[:k]]))
            A='-'.join(map(str,arch));f=lambda G:(lambda Z:sig(fwd(G,P(Z))[1]))
            rec(s,f'{A} full',f(W),S[0][te],S[1][te]);q=quant(W,cal);rec(s,f'{A} int8',lambda Z:q(P(Z)),S[0][te],S[1][te])
            M=[(np.abs(w)>=np.quantile(np.abs(w),.8)).astype(np.float32) for w,_ in W];G=[[w*mm,b_.copy()] for (w,b_),mm in zip(W,M)]
            G=train(G,X,y,cw,rng,15,mask=M);rec(s,f'{A} pruned80',f(G),S[0][te],S[1][te]);qg=quant(G,cal);rec(s,f'{A} pruned80 int8',lambda Z:qg(P(Z)),S[0][te],S[1][te])
            json.dump(out,open(f'/tmp/r2/indep/{what}_{src}_{mode}_{a}.json','w'))
        print(s,flush=True)
json.dump(out,open(f'/tmp/r2/indep/{what}_{src}_{mode}_{a}.json','w'));print('DONE')
