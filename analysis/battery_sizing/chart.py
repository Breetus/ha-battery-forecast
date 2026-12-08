import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=pd.read_csv('table.csv').set_index('C'); T=T[T.index<=50]
B1,B2,TXT,SEC,GRID='#257de0','#f47230','#1a1a1a','#6b6b6b','#e6e6e6'
plt.rcParams.update({'font.size':10,'axes.edgecolor':GRID,'axes.labelcolor':SEC,'xtick.color':SEC,'ytick.color':SEC})
fig,(a,b)=plt.subplots(1,2,figsize=(12,4.6),dpi=200)
REAL=0.682
a.plot(T.index,T.save_vs_none,color=B1,lw=2,marker='o',ms=5,label='Perfect-foresight dispatch')
a.plot(T.index,T.save_vs_none*REAL,color=B2,lw=2,marker='o',ms=5,label='Realistic (×0.68, your measured capture)')
a.axvline(20,color=SEC,lw=1,ls=':'); a.text(20.5,2300,'your battery\n(20 kWh)',color=SEC,fontsize=9)
a.axvspan(30,50,color='#f2f2f2',zorder=0); a.text(31,700,'beyond SH10RS limit\n(needs 2nd inverter)',color=SEC,fontsize=9)
a.set_title('Annual bill saving vs no battery',loc='left',color=TXT,fontsize=11)
a.set_xlabel('Usable battery capacity (kWh)'); a.set_ylabel('$ per year (Dec 2024–Nov 2026 average)')
a.grid(axis='y',color=GRID); a.legend(frameon=False,fontsize=9,loc='lower right',bbox_to_anchor=(1,0.05))
for s in ['top','right']: a.spines[s].set_visible(False)
M=T.loc[[25,30,35,40]]
x=range(len(M)); lab=['20→25','25→30','30→35','35→40']
b.bar([i-0.2 for i in x],M.marg_per_5*7.12,width=0.38,color=B1,label='Perfect foresight')
b.bar([i+0.2 for i in x],M.marg_pv10,width=0.38,color=B2,label='Realistic')
b.axhspan(1550,1970,color='#fde3d6',zorder=0); b.text(-0.4,1800,'Estimated cost of one module after rebate: \$1,550–\$1,970',color=SEC,fontsize=9)
b.set_xticks(list(x)); b.set_xticklabels(lab); b.set_xlabel('Each extra 5 kWh module (kWh)')
b.set_ylabel('10-yr present value of savings ($)'); b.set_title('What one more module is worth',loc='left',color=TXT,fontsize=11)
for i,v in zip(x,M.marg_pv10): b.text(i+0.2,v+30,f'\${v:,.0f}',ha='center',fontsize=8,color=TXT)
b.grid(axis='y',color=GRID); b.legend(frameon=False,fontsize=9,loc='upper right',bbox_to_anchor=(1,0.75))
for s in ['top','right']: b.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig('/mnt/project-files/battery-sizing/battery_size_savings.png')
