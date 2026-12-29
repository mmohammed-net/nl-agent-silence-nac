import numpy as np, json, math
# Revised 2026-12-28 after external feedback: ablations, paired sensitivity,
# partition-correlated corroboration loss, crash-only validation, f crossover.
# Synthetic only. Seeds: replicate r uses 42+1000*r (same as v1).
MODES=[("crash",0.45,6.0),("partition",0.30,2.0),("blocked",0.15,12.0),("tamper",0.10,48.0)]
BASE=dict(pi_c=0.85,mu=0.01,g=1.0,s=0.35,f=0.005,d_t=0.80,rho=0.15)
def episodes(rng,n,par,crash_only=False):
    if crash_only:
        mode=np.zeros(n,dtype=int); S=rng.exponential(6.0,n)
    else:
        u=rng.random(n); mode=np.zeros(n,dtype=int); cum=np.cumsum([m[1] for m in MODES])
        for i,c in enumerate(cum): mode[u>=c]=i+1
        mode=np.minimum(mode,3)
        means=np.array([m[2] for m in MODES])[mode]
        S=rng.exponential(means)
    comp0=rng.random(n)<par['pi_c']
    comp0=np.where(mode==3, rng.random(n)<0.10, comp0)
    flip=np.where(comp0, rng.exponential(1/par['mu'],n), 0.0)
    return mode,S,comp0,flip
def metrics(mode,S,comp0,flip,policy,T,par,rng,watchdog=True,corr=True,partition_blind=False):
    n=len(S); fq=np.zeros(n); full=np.zeros(n); deg=np.zeros(n); deg_nc=np.zeros(n)
    def noncomp_hours(a,b):
        return np.maximum(0,np.minimum(b,S)-np.maximum(a,flip))
    if policy=='P0':
        fq=np.where(comp0,1.0,0.0)
    elif policy=='P1':
        end=np.minimum(S,T); full=noncomp_hours(0,end)
        fq=np.where((S>T)&(flip>T),1.0,0.0)
    elif policy=='P2':
        g=par['g']; full=noncomp_hours(0,np.minimum(S,g))
        Q=np.full(n,np.inf)
        if watchdog:
            tam=(mode==3)&(S>1.0)&(rng.random(n)<par['d_t']); Q=np.where(tam,1.0,Q)
        if corr:
            t=g+1.0; active=(S>t)&(Q>t)
            if partition_blind: active=active&(mode!=1)
            while active.any() and t<500:
                nc=flip<=t; hit=np.zeros(n,bool)
                hit[active&nc]=rng.random((active&nc).sum())<par['s']
                hit[active&~nc]=rng.random((active&~nc).sum())<par['f']
                Q=np.where(hit,np.minimum(Q,t),Q)
                t+=1.0; active=(S>t)&(Q>t)
                if partition_blind: active=active&(mode!=1)
        deg_end=np.minimum(S,Q); deg=np.maximum(0,deg_end-g); deg_nc=noncomp_hours(g,deg_end)
        fq=np.where((Q<S)&(flip>Q),1.0,0.0)
    return dict(fq=fq.mean(),full=full.mean(),deg=deg.mean(),deg_nc=deg_nc.mean(),unsafe_eq=(full+par['rho']*deg_nc).mean())
def run_variant(par,policy='P2',T=0,reps=40,n=8000,seed=42,**kw):
    rows=[]
    for r in range(reps):
        rng=np.random.default_rng(seed+1000*r)
        ep=episodes(rng,n,par); rows.append(metrics(*ep,policy,T,par,rng,**kw))
    return {k:[float(np.mean([x[k] for x in rows])),float(1.96*np.std([x[k] for x in rows],ddof=1)/math.sqrt(reps))] for k in rows[0]}
def analytic_P1(T,lam=1/6,pi_c=0.85,mu=0.01):
    return [pi_c*math.exp(-(lam+mu)*T),(1-math.exp(-lam*T))/lam-pi_c*(1-math.exp(-(lam+mu)*T))/(lam+mu)]
if __name__=='__main__':
    out={}
    out['ablation']={
      'ttl24':run_variant(BASE,'P1',24),
      'degraded_only':run_variant(BASE,watchdog=False,corr=False),
      'degraded_watchdog':run_variant(BASE,watchdog=True,corr=False),
      'degraded_corr':run_variant(BASE,watchdog=False,corr=True),
      'full_p2':run_variant(BASE,watchdog=True,corr=True),
    }
    # f sweep / crossover vs TTL24 fq
    out['f_sweep']={}
    for f in [0.0,0.0025,0.005,0.0052,0.0075,0.01,0.02,0.05]:
        p=dict(BASE,f=f); out['f_sweep'][str(f)]=run_variant(p)
    # paired sensitivity
    out['paired_fs']={}
    for s in [0.10,0.35]:
        for f in [0.005,0.02]:
            out['paired_fs'][f's={s},f={f}']=run_variant(dict(BASE,s=s,f=f))
    out['paired_rho_g']={}
    for rho in [0.05,0.15,0.50]:
        for g in [0.0,1.0,4.0]:
            out['paired_rho_g'][f'rho={rho},g={g}']=run_variant(dict(BASE,rho=rho,g=g))
    out['partition_blind']=run_variant(BASE,partition_blind=True)
    out['mimicry_s_decay_proxy']=run_variant(dict(BASE,s=0.10))  # weak-s bound
    # crash-only validation vs analytic
    rows=[]
    for r in range(40):
        rng=np.random.default_rng(42+1000*r); ep=episodes(rng,8000,BASE,crash_only=True)
        rows.append(metrics(*ep,'P1',12,BASE,rng))
    out['crash_only_T12']={k:[float(np.mean([x[k] for x in rows])),float(1.96*np.std([x[k] for x in rows],ddof=1)/math.sqrt(40))] for k in rows[0]}
    out['analytic_T12']=analytic_P1(12)
    json.dump(out,open('results_agent_silence.json','w'),indent=1)
    for sec in out:
        print(sec)
        v=out[sec]
        if isinstance(v,dict):
            for k,x in v.items():
                if isinstance(x,dict): print(' ',k,{kk:round(vv[0],4) for kk,vv in x.items()})
                else: print(' ',k,x)
        else: print(' ',v)
