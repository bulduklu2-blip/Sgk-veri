"""BDDK haftalik bulten: Krediler (289) ve Takipteki Alacaklar (290) tablolarinin tum gecmisi.
Cikti: bddk/haftalik.csv (milyon TL, TP+YP toplami, sektor), bddk/kalemler.json, bddk/durum.json"""
import csv,json,pathlib,re,datetime,traceback,requests,html,time
from bddk_baglan import paket
o=pathlib.Path('bddk');o.mkdir(exist_ok=True);B='https://www.bddk.org.tr'
durum={'calisma':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
def temiz(x):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip()
def sayi(x):return float(x.replace('.','').replace(',','.'))
try:
    s=requests.Session();s.verify=paket();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
    r=s.get(B+'/BultenHaftalik',timeout=90);r.raise_for_status()
    kal={};veri={};tar=None
    for tablo in('289','290'):
        fm=[f for f in re.findall(r'<form action="/BultenHaftalik/" method="post">.*?</form>',r.text,re.S) if 'tabloId' in f][0]
        d={}
        for i in re.findall(r'<input[^>]+>',fm):
            n=re.search(r'name="([^"]*)"',i);v=re.search(r'value="([^"]*)"',i)
            if n:d[n[1]]=html.unescape(v[1]) if v else ''
        d['tabloId']=tablo
        r=s.post(B+'/BultenHaftalik/',data=d,timeout=90);r.raise_for_status()
        tar=re.search(r'"tarih": \'([\d.]+)\'',r.text)[1]
        for tr in re.findall(r'<tr.*?</tr>',r.text,re.S):
            m=re.search(r"ShowModalGraph\('([\d.]+)','TRY',3\)",tr)
            if not m or m[1] in kal:continue
            td=[temiz(x) for x in re.findall(r'<td.*?</td>',tr,re.S)]
            kal[m[1]]={'ad':td[1],'son':sayi(td[-1])}
    ANA=['1.0.1','1.0.2','1.0.3','1.0.4','1.0.5','1.0.6','1.0.8','1.0.12','1.0.11','2.0.1','2.0.9','2.0.2','2.0.10','2.0.11','2.0.12','2.0.3','2.0.5','2.0.4','2.0.6']
    if (o/'haftalik.csv').exists():
        for q in csv.DictReader(open(o/'haftalik.csv')):veri[q.pop('tarih')]={k:v for k,v in q.items() if v not in('',None)}
    def cek(k,tarih):
        for n in range(3):
            try:
                j=s.post(B+'/BultenHaftalik/tr/Home/KiyaslamaJsonGetir',data=dict(dil='tr',tarih=tarih,id=k,parabirimi='TRY',sutun=3,tarafKodu='10001',gun=90),headers={'X-Requested-With':'XMLHttpRequest'},timeout=60)
                j.raise_for_status();g=j.json();break
            except Exception:
                if n==2:raise
                time.sleep(5)
        ts=[]
        for x,y in zip(g['XEkseni'],g['YEkseni']):
            p=x.split('.');t=f'{p[2]}-{int(p[1]):02d}-{int(p[0]):02d}';veri.setdefault(t,{})[k]=y;ts.append(t)
        time.sleep(0.4);return min(ts) if ts else None
    basla=time.time();t=tar;durum['dur']=[]
    while True:
        try:enk=[cek(k,t) for k in ANA]
        except Exception as e:durum['dur'].append([t,str(e)[:200]]);break
        e0=enk[0]
        if not e0 or e0<'2020-02-01' or time.time()-basla>1400:break
        p=e0.split('-');yt=f'{p[2]}.{p[1]}.{p[0]}'
        if yt==t:break
        eski=[q for q in veri if q<e0 and '1.0.1' in veri[q]]
        # yakin gecmis zaten doluysa geriye gitme
        if len(eski)>200:break
        t=yt
    ks=ANA
    with open(o/'haftalik.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['tarih']+ks)
        for t in sorted(veri):w.writerow([t]+[veri[t].get(k,'') for k in ks])
    (o/'kalemler.json').write_text(json.dumps(kal,ensure_ascii=False,indent=1),encoding='utf-8')
    son=sorted(veri)[-1]
    durum.update(tarih=tar,satir=len(veri),ilk=sorted(veri)[0],son=son,uyusmayan=[k for k in ks if abs(float(veri[son].get(k,0) or 0)-kal[k]['son'])>2])
except Exception:durum['HATA']=traceback.format_exc()[-1500:]
(o/'durum.json').write_text(json.dumps(durum,ensure_ascii=False,indent=1),encoding='utf-8')
