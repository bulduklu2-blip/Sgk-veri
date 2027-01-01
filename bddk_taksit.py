"""BDDK haftalik: bireysel kredi karti TAKSITLI bakiye (1.0.9), milyon TL. Cikti: bddk/taksit.csv, bddk/taksit_durum.json"""
import csv,json,pathlib,datetime,requests,time
from bddk_baglan import paket
o=pathlib.Path('bddk');F=o/'taksit.csv';B='https://www.bddk.org.tr';K='1.0.9'
V={r['tarih']:r['taksitli_mn'] for r in csv.DictReader(F.open())} if F.exists() else {}
eski=len(V);d={'calisma':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
try:
    s=requests.Session();s.verify=paket();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
    s.get(B+'/BultenHaftalik',timeout=90).raise_for_status()
    p=list(csv.DictReader((o/'haftalik.csv').open()))[-1]['tarih'].split('-');t=f'{p[2]}.{p[1]}.{p[0]}'
    for tur in range(40):
        for n in range(3):
            try:
                j=s.post(B+'/BultenHaftalik/tr/Home/KiyaslamaJsonGetir',data=dict(dil='tr',tarih=t,id=K,parabirimi='TRY',sutun=3,tarafKodu='10001',gun=90),headers={'X-Requested-With':'XMLHttpRequest'},timeout=60)
                j.raise_for_status();g=j.json();break
            except Exception:
                if n==2:raise
                time.sleep(5)
        ts=[]
        for x,y in zip(g['XEkseni'],g['YEkseni']):
            q=x.split('.');a=f'{q[2]}-{int(q[1]):02d}-{int(q[0]):02d}';V[a]=y;ts.append(a)
        if not ts or min(ts)<'2021-02-01' or eski>150:break
        q=min(ts).split('-');yt=f'{q[2]}.{q[1]}.{q[0]}'
        if yt==t:break
        t=yt;time.sleep(0.5)
except Exception as e:d['hata']=f'{type(e).__name__}: {str(e)[:300]}'
if len(V)>=max(eski,1):
    with F.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['tarih','taksitli_mn']);w.writerows([k,V[k]] for k in sorted(V))
d.update(satir=len(V),son=max(V) if V else None)
(o/'taksit_durum.json').write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8');print(d)
