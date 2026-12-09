import pandas as pd, numpy as np
j=pd.read_pickle('joined.pkl')
ori={1:'Ec',2:'Ec',3:'Wc',4:'Wc'}
res={}
y=j[[m.startswith('2025') for m in j.index.get_level_values(0)]]
print('months in 2025 with good coverage:',sorted(set(y.index.get_level_values(0))))
tot_act=tot_pot=0
for i,o in ori.items():
    r=(j[f'p{i}']/j[o]).where(j[o]>3)
    cap=r.quantile(.95)
    pot=(cap*y[o]); act=y[f'p{i}']
    loss=(pot-act).clip(lower=0)
    # by hour-of-day
    byhr=loss.groupby(level=1).sum()
    res[i]=dict(cap=cap,pot=pot.sum(),act=act.sum(),loss=loss.sum())
    tot_act+=act.sum(); tot_pot+=pot.sum()
    print(f'string {i} ({o[0]}) cap~{cap:.2f} kWp  potential {pot.sum():.0f} actual {act.sum():.0f} shading loss {loss.sum():.0f} kWh ({loss.sum()/pot.sum():.0%})')
    print('   loss by hour', byhr.round(0).astype(int).to_dict())
    # by month
    bm=pd.DataFrame({'pot':pot,'act':act}).groupby(level=0).sum(); print('   act/pot by month', (bm.act/bm.pot).round(2).tolist())
print('total potential',round(tot_pot),'actual',round(tot_act))
