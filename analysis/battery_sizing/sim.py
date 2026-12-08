import pandas as pd, numpy as np, sys
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, csr_matrix
S=pd.read_pickle('S.pkl')
tz='Australia/Brisbane'
S.index=S.index.tz_convert(tz)
start=pd.Timestamp('2024-12-01',tz=tz); end=pd.Timestamp('2026-12-01',tz=tz)
S=S[start-pd.Timedelta('0h'):end+pd.Timedelta('48h')].copy()
# fill gaps: same hour on neighbouring days
for c in ['L','P','B','F']:
    s=S[c]
    for k in [1,-1,2,-2,7,-7]:
        s=s.fillna(S[c].shift(24*k))
    S[c]=s.interpolate(limit_direction='both')
ETA=float(sys.argv[2]) if len(sys.argv)>2 else 0.94   # each way -> RT ~0.88
WEAR=float(sys.argv[3]) if len(sys.argv)>3 else 0.03
CAP=float(sys.argv[4]) if len(sys.argv)>4 else 1e9   # price cap $/kWh for sensitivity
PC,PD,INV,IMP,EXPL=10.0,10.0,10.0,15.0,10.0
def solve(L,P,B,F,C,s0):
    T=len(L); n=6  # imp exp c d pv soc
    # var index
    I=lambda k,t:k*T+t
    N=n*T
    cost=np.zeros(N)
    cost[0*T:1*T]=B; cost[1*T:2*T]=-F; cost[3*T:4*T]=WEAR
    cost[2*T:3*T]+=1e-5
    bounds=[(0,IMP)]*T+[(0,EXPL)]*T+[(0,PC if C>0 else 0)]*T+[(0,PD if C>0 else 0)]*T+[(0,p) for p in P]+[(0,C)]*T
    Aeq=lil_matrix((2*T,N)); beq=np.zeros(2*T)
    for t in range(T):
        # pv + imp + d = L + exp + c
        Aeq[t,I(4,t)]=1;Aeq[t,I(0,t)]=1;Aeq[t,I(3,t)]=1;Aeq[t,I(1,t)]=-1;Aeq[t,I(2,t)]=-1; beq[t]=L[t]
        # soc_t = soc_{t-1} + eta c - d/eta
        r=T+t; Aeq[r,I(5,t)]=1; Aeq[r,I(2,t)]=-ETA; Aeq[r,I(3,t)]=1/ETA
        if t>0: Aeq[r,I(5,t-1)]=-1
        else: beq[r]=s0
    Aub=lil_matrix((2*T,N)); bub=np.zeros(2*T)
    for t in range(T):
        # inverter AC out: pv + d - c <= INV ; AC in: c - pv <= INV
        Aub[t,I(4,t)]=1;Aub[t,I(3,t)]=1;Aub[t,I(2,t)]=-1;bub[t]=INV
        Aub[T+t,I(2,t)]=1;Aub[T+t,I(4,t)]=-1;bub[T+t]=INV
    r=linprog(cost,A_ub=csr_matrix(Aub),b_ub=bub,A_eq=csr_matrix(Aeq),b_eq=beq,bounds=bounds,method='highs')
    assert r.status==0,r.message
    x=r.x.reshape(n,T); return x
def run(C):
    days=pd.date_range(start,end,freq='D',inclusive='left')
    soc=C/2; out=[]
    Bv=S.B.clip(upper=CAP).values; Fv=S.F.clip(upper=CAP).values
    for d in days:
        i=S.index.get_indexer([d])[0]
        sl=slice(i,i+48)
        x=solve(S.L.values[sl],S.P.values[sl],Bv[sl],Fv[sl],C,soc)
        x=x[:,:24]; soc=x[5,-1]
        out.append(pd.DataFrame(x.T,columns=['imp','exp','c','d','pv','soc'],index=S.index[i:i+24]))
    R=pd.concat(out); R['B']=S.B; R['F']=S.F; R['L']=S.L; R['P']=S.P
    R['cost']=R.imp*R.B-R.exp*R.F
    return R
if __name__=='__main__':
    C=float(sys.argv[1]); R=run(C)
    tag=f"C{C:g}_e{ETA}_w{WEAR}_cap{CAP:g}"
    R.to_pickle(f'res/{tag}.pkl')
    yr=R.cost.groupby((R.index>=pd.Timestamp('2025-12-01',tz=tz))).sum()
    print(tag, 'cost y1 %.0f y2 %.0f'%(yr.iloc[0],yr.iloc[1]), 'dis/yr %.0f'%(R.d.sum()/2), 'curt %.0f'%((R.P-R.pv).sum()/2), flush=True)
