"""bddk/haftalik.csv -> bddk/npl.csv: tutar milyar TL; oran = takip / (kredi + takip) %."""
import csv
r=list(csv.DictReader(open('bddk/haftalik.csv')))
M={'konut':('2.0.10','1.0.4'),'tasit':('2.0.11','1.0.5'),'ihtiyac':('2.0.12','1.0.6'),'kart':('2.0.3','1.0.8'),'bireysel':('2.0.9','1.0.2'),'ticari':('2.0.5','1.0.12'),'kobi':('2.0.4','1.0.11'),'toplam':('2.0.1','1.0.1')}
o=[]
for x in r:
    d={'tarih':x['tarih']}
    for k,(a,b) in M.items():
        n,l=float(x[a]),float(x[b]);d[k+'_mr']=round(n/1000,2);d[k+'_oran']=round(n/(n+l)*100,3)
    d['karsilik_mr']=round(float(x['2.0.6'])/1000,2);d['karsilik_oran']=round(float(x['2.0.6'])/float(x['2.0.1'])*100,2);o.append(d)
with open('bddk/npl.csv','w',newline='') as f:
    w=csv.DictWriter(f,o[0]);w.writeheader();w.writerows(o)
