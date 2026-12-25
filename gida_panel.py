"""gida/*.csv -> gida/panel/*.csv (panellerin okudugu dosyalar)"""
import csv,pathlib
G='gida/';K='gida/panel/';pathlib.Path(K).mkdir(exist_ok=True)
o=lambda f:list(csv.DictReader(open(G+f)))
F={r['donem']:r for r in o('findik_aylik.csv')}
C={}
for r in o('comtrade.csv'):C.setdefault(r['donem'],{})[r['kod']]=(int(r['usd'])/1e6,int(r['kg'])/1e3)
rows=[]
for d in sorted(F):
    f=F[d];us=int(f['usd'])/1e6;x={'donem':d,'ton':f['ton'],'mn_usd':round(us,1),'kg_usd':round(int(f['usd'])/int(f['ton'])/1000,2),'naturel_mn':'','islenmis_mn':'','islenmis_pct':''}
    c=C.get(d,{})
    if '080222' in c:
        n=c['080222'][0]+c.get('080221',(0,0))[0];x.update(naturel_mn=round(n,1),islenmis_mn=round(us-n,1),islenmis_pct=round((us-n)/us*100,1))
    rows.append(x)
def yaz(f,R):
    w=csv.DictWriter(open(K+f,'w',newline=''),R[0]);w.writeheader();w.writerows(R)
yaz('findik.csv',rows)
U=o('findik_ulke.csv');T=[r for r in U if r['ulke']=='TOPLAM'][0];tr=str.maketrans('Iİ','ıi')
ad=lambda s:' '.join(p[0]+p[1:].translate(tr).lower() for p in s.split())
yaz('ulke.csv',[{'ulke':ad(r['ulke']),'ton':round(float(r['ton'])),'mn_usd':round(int(r['usd'])/1e6,1),'pay':round(int(r['usd'])/int(T['usd'])*100,1)} for r in U if r['ulke']!='TOPLAM'][:10])
E=o('emtia.csv');yaz('emtia.csv',[{'donem':e['donem'],'kakao_ton':round(float(e['kakao_kg'])*1000),'seker_dunya_ton':round(float(e['seker_dunya_kg'])*1000),'misir_ton':e['misir_ton']} for e in E if e['donem']>='2023'])
ay=sorted(d for d in {*C,*[r['donem'] for r in o('ihbir.csv')],*[r['donem'] for r in o('tim.csv')]} if d>='2023')
J={r['donem']:r for r in o('ihbir.csv')};H={r['donem']:r for r in o('tim.csv')};R=[]
for d in ay:
    c=C.get(d,{});j=J.get(d,{});f=lambda v:round(float(v)/1000,1) if v else ''
    if not(c or j):continue
    R.append({'donem':d,'jelibon_mn':f(j.get('jelibon_bin')),'sekerleme_mn':round(c['170490'][0],1) if '170490' in c else '','sekerleme_ton':round(c['170490'][1]) if '170490' in c else '','cikolata_mn':round(c['180690'][0],1) if '180690' in c else '','kakaolu_mn':f(j.get('kakaolu_bin')),'hububat_mn':f(H.get(d,{}).get('hububat_bin'))})
yaz('ihracat.csv',R)
