"""Expected value of information, decomposed by source of uncertainty.

Four quantities are uncertain to the controller:
  A    anthesis delay after emergence      (data: 19-21 d, SD ~0.9)
  R    lit nights needed to induce         (literature: mean 32, SD 4)
  REST recovery length before next cycle   (assumed: U(25,45))
  W    night temperature                   (observed, forecast with 1 C error)

The adaptive controller currently forecasts A and nothing else. We give it perfect
knowledge of one quantity at a time and measure how much of the oracle's advantage
that unlocks. This says which quantity is worth predicting."""
import numpy as np, pandas as pd
from scipy import stats
F='/mnt/user-data/attachments/2dbf90b5-e477-591e-a028-c75d24d7fdc5/90a56d3a-pitaya.xlsx'
P19=float((pd.read_excel(F,0).query('Days==19').State==519).mean())
_w=pd.read_csv('weather_clean.csv'); W=_w.T2M_MIN.values.astype(float); WD=_w.T2M_MAX.values.astype(float); NW=len(W)
Q=dict(day_gate=None,ind_mean=32,ind_sd=4,rest_lo=25,rest_hi=45,gate=18.0,T=300,R=10,P=200,hours=5,watts=15,
       A_const=20,rest_const=35,K=10,fc_sd=1.0)

def sim(know=(), sigma_A=0.0, seed=0, oracle=False, **o):
    """know: subset of {'A','R','REST','W'} the controller knows exactly."""
    q={**Q,**o}; R,P,T,K=q['R'],q['P'],q['T'],q['K']
    rng=np.random.default_rng(seed); rng2=np.random.default_rng(seed+10_000)
    st=rng.integers(0,NW,R)
    Tn=np.stack([np.take(W,(st[r]+np.arange(T))%NW) for r in range(R)])
    Td=np.stack([np.take(WD,(st[r]+np.arange(T))%NW) for r in range(R)])
    # controller's view of temperature: exact if W known, else 1 C forecast error
    Tf=Tn.copy() if 'W' in know else Tn+rng2.normal(0,q['fc_sd'],(R,T))
    Rind=np.maximum(5,rng.normal(q['ind_mean'],q['ind_sd'],(R,P,K)))
    A_all=np.where(rng.random((R,P,K))<P19,19,rng.choice([20,21],(R,P,K))).astype(float)
    rest_all=rng.uniform(q['rest_lo'],q['rest_hi'],(R,P,K))
    rest_init=rng.uniform(q['rest_lo'],q['rest_hi'],(R,P)); restd=rng.uniform(0,1,(R,P))*rest_init
    eps=rng2.standard_normal((R,P,K))
    c=np.zeros((R,P),int); g=lambda a: np.take_along_axis(a,np.minimum(c,K-1)[...,None],2)[...,0]
    state=np.full((R,P),2); rest_cur=rest_init.copy(); cnt=np.zeros((R,P)); bud=np.zeros((R,P))
    cyc=np.zeros((R,P)); lamp=np.zeros((R,P)); nxt=np.zeros((R,P)); emn=np.full((R,P),-1.0); seen=np.zeros((R,P),bool)
    for n in range(T):
        tn=Tn[:,n][:,None]; tf=Tf[:,n][:,None]; ready=state==0
        dayok=True if q['day_gate'] is None else (Td[:,n][:,None]>=q['day_gate'])
        Ri=g(Rind); A=g(A_all); RE=g(rest_all)
        if oracle:
            on=ready&(tn>=q['gate'])&dayok
        elif 'STATE' in know:
            on=ready&(tf>=q['gate'])&dayok   # observes readiness, still only forecasts temperature
        else:
            newly=(state==1)&(emn>=0)&(emn<n)&(~seen)
            if newly.any():
                Ah = A if 'A' in know else (A+sigma_A*g(eps) if sigma_A>0 else np.full((R,P),float(q['A_const'])))
                REh= RE if 'REST' in know else np.full((R,P),float(q['rest_const']))
                nxt=np.where(newly,emn+1+Ah+REh,nxt); seen=seen|newly
            on=(n>=nxt)&(tf>=q['gate'])
            if 'R' in know:
                # knowing the induction requirement: stop lighting once this cycle's quota is met
                on=on&(cnt<Ri)
        prog=ready&on&(tn>=q['gate'])&dayok; lamp+=on; cnt+=prog
        em=ready&(cnt>=Ri); state=np.where(em,1,state); bud=np.where(em,0,bud)
        emn=np.where(em,n,emn); seen=np.where(em,False,seen); cnt=np.where(em,0,cnt)
        isb=(state==1)&~em; bud=np.where(isb,bud+1,bud); done=isb&(bud>=A); cyc+=done
        rest_cur=np.where(done,RE,rest_cur); state=np.where(done,2,state); restd=np.where(done,0,restd)
        isr=(state==2)&~done; restd=np.where(isr,restd+1,restd); back=isr&(restd>=rest_cur)
        c=c+back; state=np.where(back,0,state)
    cy=cyc.sum(1); ln=lamp.sum(1)
    return float(np.mean(ln/np.maximum(cy,1))), float(cy.mean()/P)
def ci(x):
    x=np.asarray(x); m=x.mean(); h=stats.t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x)); return m,m-h,m+h
S=20
import sys
GATE=dict(night=dict(gate=18.0,day_gate=None), daynight=dict(gate=19.0,day_gate=29.0))[sys.argv[1]]
Q.update(GATE); print('=== gate:',sys.argv[1],GATE,'===')
base=[sim(seed=i,sigma_A=0.5) for i in range(S)]           # current adaptive controller
orc =[sim(seed=i,oracle=True) for i in range(S)]           # knows everything
b_npc=np.array([x[0] for x in base]); o_npc=np.array([x[0] for x in orc])
EVPI=b_npc-o_npc
print('current adaptive  %.2f  [%.2f, %.2f]'%ci(b_npc))
print('oracle            %.2f  [%.2f, %.2f]'%ci(o_npc))
print('EVPI (total)      %.2f lamp-nights/cycle  [%.2f, %.2f]  = %.1f%% of current use\n'%(*ci(EVPI),100*EVPI.mean()/b_npc.mean()))
rows=[]
for label,know in [('anthesis delay A',('A',)),('rest duration REST',('REST',)),
                   ('night temperature W',('W',)),('A + REST (all usable params)',('A','REST')),
                   ('plot READINESS (observed)',('STATE',)),('readiness + temperature',('STATE','W'))]:
    v=np.array([sim(know=know,seed=i,sigma_A=0.5)[0] for i in range(S)])
    cyc=np.mean([sim(know=know,seed=i,sigma_A=0.5)[1] for i in range(S)])
    gain=b_npc-v; share=100*gain.mean()/EVPI.mean()
    m,lo,hi=ci(gain)
    rows.append(dict(knows=label,npc=v.mean(),gain=m,gain_lo=lo,gain_hi=hi,pct_of_EVPI=share,cycles=cyc))
    print('%-26s npc %6.2f  gain %6.2f [%6.2f,%6.2f]  = %5.1f%% of EVPI'%(label,v.mean(),m,lo,hi,share))
df=pd.DataFrame(rows); df.to_csv('evpi_decomposition.csv',index=False)
sd_tab=pd.DataFrame([dict(quantity='anthesis delay A',sd=np.std([19 if np.random.rand()<P19 else np.random.choice([20,21]) for _ in range(20000)])),
                     dict(quantity='induction requirement R',sd=4.0),
                     dict(quantity='rest duration REST',sd=(45-25)/np.sqrt(12)),
                     dict(quantity='night temperature W',sd=1.0)])
print('\nuncertainty magnitudes (days / C):'); print(sd_tab.round(2).to_string(index=False))
