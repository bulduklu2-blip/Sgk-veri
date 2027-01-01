"""Turkiye gunluk ucus sayisi (Eurocontrol), her gun. Cikti: sektor/ucus_gunluk.csv
Haftalik dosyalari sektor.py yazar; bu betik yalniz gunluk dosyaya dokunur. Eski satir silinmez."""
import csv,io,pathlib,time,requests,openpyxl
F=pathlib.Path('sektor/ucus_gunluk.csv');BAS=['gun','ucus','gecen_yil','ort7','yillik7']
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
for n in range(4):
    try:
        r=requests.get('https://www.eurocontrol.int/Economics/Download/States.xlsx',headers=UA,timeout=90);r.raise_for_status();break
    except requests.RequestException:
        if n==3:raise
        time.sleep(20*(n+1))
x=openpyxl.load_workbook(io.BytesIO(r.content),data_only=True,read_only=True)['Data'];x.reset_dimensions()
R=list(x.iter_rows(values_only=True));b=[str(c).strip() for c in R[0]]
G={q['gun']:dict(q) for q in csv.DictReader(F.open(encoding='utf-8'))} if F.exists() else {};eski=len(G)
for q in (dict(zip(b,q)) for q in R[1:]):
    if q.get('Entity')!='Türkiye' or not q.get('Flights'):continue
    g=q['Day'].strftime('%Y-%m-%d')
    G[g]={'gun':g,'ucus':int(q['Flights']),'gecen_yil':int(q['Flights Previous Year']),'ort7':round(float(q['Flights (7-day moving average)']),1),'yillik7':round(100*float(q['% vs Previous Year (7-day Moving Average)']),2)}
if len(G)<max(eski,1):raise SystemExit('satir azaldi, yazilmadi')
with F.open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,BAS);w.writeheader();w.writerows(G[k] for k in sorted(G))
print('son gun',max(G),'satir',len(G))
