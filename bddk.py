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
    kal={};veri={};tar=None;ornek=None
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
    for k in kal:
        j=s.post(B+'/BultenHaftalik/tr/Home/KiyaslamaJsonGetir',data=dict(dil='tr',tarih=tar,id=k,parabirimi='TRY',sutun=3,tarafKodu='10001',gun=4000),headers={'X-Requested-With':'XMLHttpRequest'},timeout=120)
        j.raise_for_status();g=j.json()
        if ornek is None:ornek={a:(b if isinstance(b,str) else [b[:2],b[-2:],len(b)]) for a,b in g.items()}
        for x,y in zip(g['XEkseni'],g['YEkseni']):
            m=re.search(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})',str(x))
            t=f'{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}' if m else str(x)
            veri.setdefault(t,{})[k]=y
        time.sleep(1)
    durum['ornek']=ornek
    ks=list(kal)
    with open(o/'haftalik.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['tarih']+ks)
        for t in sorted(veri):w.writerow([t]+[veri[t].get(k,'') for k in ks])
    (o/'kalemler.json').write_text(json.dumps(kal,ensure_ascii=False,indent=1),encoding='utf-8')
    son=sorted(veri)[-1]
    durum.update(tarih=tar,satir=len(veri),ilk=sorted(veri)[0],son=son,uyusmayan=[k for k in ks if abs(float(veri[son].get(k,0) or 0)-kal[k]['son'])>2])
except Exception:durum['HATA']=traceback.format_exc()[-1500:]
(o/'durum.json').write_text(json.dumps(durum,ensure_ascii=False,indent=1),encoding='utf-8')
