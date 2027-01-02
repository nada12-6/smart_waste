from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
import pandas as pd
from api.main import generer_poubelles,depuis_tables,comparer,calcul_exact
out=Path(__file__).parent
df=pd.read_csv(out/'mesures.csv')
group=df.groupby(['N','n','method'])
r=group.km.agg(['size','count','mean'])
ok=df.dropna(subset=['km']).groupby(['N','n','method']).ms
r['median_ms']=ok.median()
r['iqr_ms']=ok.quantile(.75)-ok.quantile(.25)
r.to_csv(out/'statistiques.csv')
rows=[]
for seed in [7,18,29,42,53,64]:
 s=depuis_tables(generer_poubelles(30,seed,70,150),pd.DataFrame(dict(id=[1,2,3],capacite=[800,850,900])))
 x=calcul_exact(s,'branch_and_bound')
 rows.append([seed,len(s['poubelles']),*[comparer(s,m)[-1]['distance'] for m in ['cw','tabou','rvv']],x.get('distance'),x['status']])
t=pd.DataFrame(rows,columns=['seed','n','cw','tabou','rvv','bnb','status'])
t.to_csv(out/'graines.csv',index=False)
print(t)
