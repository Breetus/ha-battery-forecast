import pandas as pd, numpy as np
from model import unit
d=pd.read_pickle('mppt.pkl')
for a,b in [('2024-07','2025-05-08'),('2025-05-12','2026-12')]:
    pk=d[a:b]; pk=pk[pk.dc>8]
    print(a,b,'median V at high output',[round(pk[f'v{i}'].median()) for i in range(1,5)])
post=d['2025-05-12':]
v=[post[post.dc>8][f'v{i}'].median() for i in range(1,5)]
n=np.array(v)/sum(v)*42; print('panels est',n.round(1))
