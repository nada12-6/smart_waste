import sys,csv,platform
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root))
from api.main import generer_poubelles,depuis_tables,pd,comparer,calcul_exact,EXACTES
from api.adapters import valider,clarke_wright,rvv,recherche_tabou
def scenario(N,h=70):
 return depuis_tables(generer_poubelles(N,42,h,150),pd.DataFrame(dict(id=[1,2,3],capacite=[800,850,900])))
out=Path(__file__).parent
with (out/'mesures.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['N','n','run','method','status','km','ms'])
 for N in (15,25,30,40,55):
  s=scenario(N)
  for i in range(10):
   for m in (['cw','tabou','rvv']+list(EXACTES) if N in (15,30,55) else ['cw','tabou','rvv']):
    r=calcul_exact(s,m) if m in EXACTES else comparer(s,m)[-1]
    w.writerow([N,len(s['poubelles']),i+1,m,r.get('status','ok'),r.get('distance',''),r['seconds']*1000]);f.flush()
with (out/'sensibilite.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['factor','value','n','volume','km'])
 for h in (70,75,80,85,90):
  s=scenario(55,h)
  for m in ['cw','tabou','rvv']:w.writerow([m,h,len(s['poubelles']),sum(s['quantite_reelle']),comparer(s,m)[-1]['distance']])
 s=scenario(55);r=clarke_wright(s)['routes']
 for seed in range(10):
  t=rvv(s,r,graine=seed)
  w.writerow(['seed',seed,16,2131.5,valider(s,t,'rvv',0)['distance']])
 for d in (1,3,5,7,10,15,20):
  t,_=recherche_tabou(s['distances'].tolist(),[0,*s['quantite_reelle']],list(s['capacites']),solution_depart=[a[:] for a in r],duree_tabou=d)
  w.writerow(['tenure',d,16,2131.5,valider(s,t,'tabou',0)['distance']])
