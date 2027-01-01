"""TIM sektorel bazda aylik ihracat (bin dolar), butun sektorler. Cikti: tim/sektor.csv ve tim/durum.json
Her yilin en son yayimlanan dosyasi okunur; o yilin revize edilen aylari da boylece duzelir."""
import csv,datetime,html,io,json,pathlib,re,sys,traceback,openpyxl,requests
from urllib.parse import urljoin
O=pathlib.Path('tim');O.mkdir(exist_ok=True);F=O/'sektor.csv'
S=requests.Session();S.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
D={'calisma':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
ILK=2021
KISA={'Hububat, Bakliyat, Yağlı Tohumlar ve Mamulleri':'Hububat ve gıda','Yaş Meyve ve Sebze':'Yaş meyve sebze','Meyve Sebze Mamulleri':'Meyve sebze mamulü','Kuru Meyve ve Mamulleri':'Kuru meyve','Fındık ve Mamulleri':'Fındık','Zeytin ve Zeytinyağı':'Zeytin, zeytinyağı','Tütün':'Tütün','Süs Bitkileri ve Mamulleri':'Süs bitkileri','Su Ürünleri ve Hayvansal Mamuller':'Su ürünü, hayvansal','Mobilya, Kağıt ve Orman Ürünleri':'Mobilya, kağıt','Tekstil ve Hammaddeleri':'Tekstil','Deri ve Deri Mamulleri':'Deri','Halı':'Halı','Kimyevi Maddeler ve Mamulleri':'Kimya','Hazırgiyim ve Konfeksiyon':'Hazır giyim','Otomotiv Endüstrisi':'Otomotiv','Gemi, Yat ve Hizmetleri':'Gemi, yat','Elektrik ve Elektronik':'Elektrik-elektronik','Makine ve Aksamları':'Makine','Demir ve Demir Dışı Metaller':'Demir dışı metal','Çelik':'Çelik','Çimento Cam Seramik ve Toprak Ürünleri':'Çimento, cam','Mücevher':'Mücevher','Savunma ve Havacılık Sanayii':'Savunma, havacılık','İklimlendirme Sanayii':'İklimlendirme','Madencilik Ürünleri':'Madencilik','. TOPLAM':'Toplam'}
def sayi(c):
    if isinstance(c,bool) or c is None:return None
    if isinstance(c,(int,float)):return float(c)
    return None
def cek():
    t=S.get('https://tim.org.tr/tr/ihracat-rakamlari',timeout=90);t.raise_for_status();Y={}
    for h in re.findall(r'href="([^"]*sektorel-bazda[^"]*)"',t.text):
        h=html.unescape(h);m=re.search(r'/(20\d\d)-(\d\d)-sektorel',h)
        if m and int(m[1])>=ILK:Y[m[1]]=max(Y.get(m[1],(0,'')),(int(m[2]),h))
    if not Y:raise RuntimeError('sektorel dosya baglantisi bulunamadi')
    V={};D['dosya']={};D['kontrol']={}
    for y,(son,h) in sorted(Y.items()):
        r=S.get(urljoin('https://tim.org.tr/',h),timeout=90);r.raise_for_status()
        ws=openpyxl.load_workbook(io.BytesIO(r.content),data_only=True).worksheets[0];sira=[]
        for x in ws.iter_rows(values_only=True):
            x=[c for c in x if c is not None and str(c).strip()!='']
            if len(x)<=son or not isinstance(x[0],str):continue
            ad=re.sub(r'\s+',' ',x[0]).strip();n=[sayi(c) for c in x[1:son+1]]
            if any(k is None for k in n):continue
            for i,k in enumerate(n):V[(f'{y}-{i+1:02d}',ad)]=round(k,1)
            sira.append(ad)
            if len(x)>son+1 and sayi(x[-1]) and abs(sum(n)-x[-1])>max(1,abs(x[-1])*1e-6):D['kontrol'].setdefault(y,[]).append([ad,round(sum(n),1),round(x[-1],1)])
        D['dosya'][y]={'son_ay':son,'satir':sira}
        if len(sira)<20:raise RuntimeError(f'{y}: yalniz {len(sira)} satir okundu')
    return V
try:
    V=cek();eski={}
    if F.exists():eski={(r['ay'],r['satir']):float(r['bin_usd']) for r in csv.DictReader(open(F,encoding='utf-8'))}
    V={**eski,**V}
    with open(F,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['ay','satir','bin_usd']);w.writerows([a,s,k] for (a,s),k in sorted(V.items()))
    with open(O/'panel.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['ay','sektor','mn_usd']);w.writerows([a,KISA[t],round(k/1000,1)] for (a,t),k in sorted(V.items()) if t in KISA)
    sonay=max(a for a,_ in V);D['eslesmeyen']=[t for (a,t) in V if a==sonay and t not in KISA and not t.startswith('.')]
    D['toplam_farki']=round(sum(k for (a,t),k in V.items() if a==sonay and not t.startswith('.'))-V[(sonay,'. TOPLAM')],1)
    D['son']=max(a for a,_ in V);D['hata']=''
except Exception:
    D['hata']=traceback.format_exc()[-800:]
(O/'durum.json').write_text(json.dumps(D,ensure_ascii=False,indent=1),encoding='utf-8')
