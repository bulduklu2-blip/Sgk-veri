"""Sektor takip paneli icin resmi veriler. Cikti: sektor/*.csv ve sektor/durum.json
- Borsa Istanbul: uye bazinda pay piyasasi ve VIOP islem hacmi, pazar payi (aylik zip)
- BDDK: faktoring sektoru kar zarar tablosu (yil basindan beri toplam, milyon TL)
- BDDK: bankacilik sektoru net kari (aylik)
- DHMI: Turkiye geneli yolcu ve yuk (yil basindan beri toplam ve aydan aya fark)
Bir kaynak calismazsa digerleri yine yazilir; eski satirlar silinmez."""
import csv,datetime,html,io,json,pathlib,re,time,zipfile,requests,openpyxl
from bddk_baglan import paket
O=pathlib.Path('sektor');O.mkdir(exist_ok=True)
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
bugun=datetime.date.today();durum={'calisma':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'son':{},'hata':{}}
AY=[f'{y}-{m:02d}' for y in range(2024,bugun.year+1) for m in range(1,13) if (y,m)<(bugun.year,bugun.month)]
AD='YKR Yapı Kredi Yatırım|IYM İş Yatırım|AKM Ak Yatırım|MLB Bank of America|TAC Tacirler Yatırım|FNY QNB Yatırım|ZRY Ziraat Yatırım|VKY Vakıf Yatırım|GRM Garanti Yatırım|DZY Deniz Yatırım|TBY TEB Yatırım|YAT Yatırım Finansman|TRA Tera Yatırım|ACP A1 Capital|AKB Akbank|TGB Garanti Bankası|SKY Şeker Yatırım|ATA Ata Yatırım|HLY Halk Yatırım|UNS Ünlü Menkul'
AD+='|MDS Midas'
AD={x[:3]:x[4:] for x in AD.split('|')}
def al(u):
    """Yavas siteler icin dort deneme."""
    for n in range(4):
        try:
            r=requests.get(u,headers=UA,timeout=60)
            if r.status_code<500:return r
        except (requests.ConnectionError,requests.Timeout):
            if n==3:raise
        time.sleep(20*(n+1))
    return r
def oku(ad):
    f=O/(ad+'.csv')
    return [dict(r) for r in csv.DictReader(open(f,encoding='utf-8'))] if f.exists() else []
def yaz(ad,bas,sat):
    eski=len(oku(ad))
    if len(sat)<eski:raise RuntimeError(f'{ad}: satir azaldi {eski}->{len(sat)}, yazilmadi')
    with open(O/(ad+'.csv'),'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,bas);w.writeheader();w.writerows(sat)
    durum['son'][ad]=sat[-1][bas[0]] if sat else None
def kisa(kod,ad):
    if kod in AD:return AD[kod]
    return re.sub(r'\s+',' ',re.sub(r'\b(YATIRIM )?(MENKUL|KIYMETLER|DE[GĞ]ERLER|A\.?[SŞ]\.?)(?=\s|$)','',ad)).strip().title()
def borsa(ad,adres,tur):
    sat=oku(ad);var={r['ay'] for r in sat};yeni=[]
    for a in AY:
        if a<'2025-01' or a in var:continue
        r=al(adres(a))
        if r.status_code==404:continue
        r.raise_for_status();z=zipfile.ZipFile(io.BytesIO(r.content))
        w=openpyxl.load_workbook(io.BytesIO(z.read([n for n in z.namelist() if n.lower().endswith('.xlsx')][0])),data_only=True)
        if tur=='viop':
            s=[x for x in w.worksheets if 'TOPLAM' in x.title][0];R=list(s.iter_rows(values_only=True))
            u=[(x[0],x[1],float(x[2])) for x in R if x[0] and re.fullmatch(r'[A-Z0-9]{3}',str(x[0])) and isinstance(x[2],(int,float))]
            top=[float(x[2]) for x in R if x[1] and 'GENEL TOPLAM' in str(x[1])][0]
        else:
            s=w.worksheets[0];R=list(s.iter_rows(values_only=True))
            u=[(x[0],x[1],float(x[-1])) for x in R if x[0] and x[1] and re.fullmatch(r'[A-Z0-9]{3}',str(x[0])) and isinstance(x[-1],(int,float))]
            top=[float(x[-1]) for x in R if x[0]=='Total'][0]
        # uye toplami dosyanin kendi toplamini tutmali; donem dosyada yazan ayla ayni olmali
        if abs(sum(x[2] for x in u)/top-1)>0.001:raise RuntimeError(f'{ad} {a}: uye toplami tutmuyor')
        if f'01.{a[5:]}.{a[:4]}' not in ' '.join(str(c) for q in R[:12] for c in q if c):raise RuntimeError(f'{ad} {a}: donem uyusmuyor')
        yeni.append({'ay':a,'kod':'TOPLAM','kurum':'Toplam','hacim_mr':round(top/1e9,1),'pay':100})
        for k,n,h in sorted(u,key=lambda x:-x[2]):
            if h>0:yeni.append({'ay':a,'kod':k,'kurum':kisa(k,n),'hacim_mr':round(h/1e9,2),'pay':round(h/top*100,2)})
        time.sleep(.5)
    yaz(ad,['ay','kod','kurum','hacim_mr','pay'],[{**r,'kurum':AD.get(r['kod'],r['kurum'])} for r in sorted(sat+yeni,key=lambda r:r['ay'])])
def faktoring():
    s=requests.Session();s.verify=paket();s.headers.update(UA);u='https://www.bddk.org.tr/BultenAylikBdmk/tr/Gosterim/Faktoring'
    r=s.get(u,timeout=90);r.raise_for_status();tok=re.search(r'__RequestVerificationToken" type="hidden" value="([^"]+)',r.text)[1]
    V={x['ay']:x for x in oku('faktoring_kz')};son=sorted(V)[-3:]
    for a in AY:
        if a in V and a not in son:continue
        y,m=int(a[:4]),int(a[5:]);t=s.post(u+'BasitRaporGetir',data={'__RequestVerificationToken':tok,'tabloNo':2,'yil':y,'ay':m,'paraBirimi':'TL'},timeout=90).text
        if f'Dönem: {y}/{m},' not in html.unescape(t):continue
        d={}
        for tr in re.findall(r'<tr.*?</tr>',t,re.S):
            h=[re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip() for x in re.findall(r'<td.*?</td>',tr,re.S)]
            if len(h)==5:d[h[1]]=float(h[4].replace('.','').replace(',','.'))
        g=d.get('FAKTORİNG GELİRLERİ');f=[v for k,v in d.items() if k.startswith('II. FİNANSMAN GİDERLERİ')]
        if g and f:V[a]={'ay':a,'gelir_mn':int(g),'gider_mn':int(abs(f[0]))}
        time.sleep(.5)
    yaz('faktoring_kz',['ay','gelir_mn','gider_mn'],[V[k] for k in sorted(V)])
def banka_kar():
    # BDDK aylik bulten, Kar Zarar tablosu, sektor: yil basindan beri toplam ve aydan aya fark (milyon TL)
    s=requests.Session();s.verify=paket();s.headers.update({**UA,'X-Requested-With':'XMLHttpRequest'});u='https://www.bddk.org.tr/BultenAylik'
    r=s.get(u,timeout=90);r.raise_for_status();tok=re.search(r'__RequestVerificationToken" type="hidden" value="([^"]+)',r.text)
    V={x['ay']:x for x in oku('banka_kar')};son=sorted(V)[-3:]
    for a in AY:
        if a in V and a not in son:continue
        y,m=int(a[:4]),int(a[5:]);p={'tabloNo':2,'yil':y,'ay':m,'paraBirimi':'TL','taraf[0]':10001}
        if tok:p['__RequestVerificationToken']=tok[1]
        t=s.post(u+'/tr/Home/BasitRaporGetir',data=p,timeout=90)
        try:j=t.json()
        except ValueError:raise RuntimeError(f'{a}: {t.status_code} {re.sub("<[^>]+>"," ",t.text)[:150]}')
        v=j.get('Json') or {}
        if f'{y}/{m}' not in str(v.get('caption')):
            if a<AY[-1]:raise RuntimeError(f'{a}: donem uyusmuyor {str(j)[:150]}')
            continue
        k=[q['cell'] for q in v['data']['rows'] if any('DÖNEM NET KARI' in str(c) for c in q['cell'])]
        if len(k)!=1:raise RuntimeError(f'{a}: net kar satiri {len(k)} tane')
        V[a]={'ay':a,'kumulatif_mn':int(float(str(k[0][-1]).replace(',','.')))};time.sleep(.7)
    L=[V[k] for k in sorted(V)]
    for x in L:
        o=f"{x['ay'][:5]}{int(x['ay'][5:])-1:02d}";b=0 if x['ay'][5:]=='01' else V.get(o,{}).get('kumulatif_mn')
        x['aylik_mr']='' if b is None else round((int(x['kumulatif_mn'])-int(b))/1000,1)
    yaz('banka_kar',['ay','kumulatif_mn','aylik_mr'],L)
def dhmi():
    K={x['ay']:{k:(float(v) if k=='yuk_ton' else int(v)) if k!='ay' else v for k,v in x.items()} for x in oku('dhmi_kumulatif')}
    r=al('https://dhmi.gov.tr/Sayfalar/istatistikler.aspx');r.raise_for_status()
    A=sorted({html.unescape(x) for x in re.findall(r'href="([^"]*/Istatislikler/Attachments/\d+/[^"]*\.xlsx)"',r.text)},key=lambda x:int(re.search(r'/(\d+)/',x)[1]))
    AYL='OCAK ŞUBAT MART NİSAN MAYIS HAZİRAN TEMMUZ AĞUSTOS EYLÜL EKİM KASIM ARALIK'.split()
    if len(K)>12:A=A[-3:]  # gecmis dolu: yalniz son uc dosya
    for u in A:
        b=al(requests.compat.urljoin('https://dhmi.gov.tr/',u))
        if b.status_code!=200:continue
        w=openpyxl.load_workbook(io.BytesIO(b.content),data_only=True);S={}
        for ad,s in(('yolcu','YOLCU'),('yuk','YÜK')):
            R=list(w[s].iter_rows(values_only=True));S[ad]=[x for x in R if str(x[0]).strip()=='TÜRKİYE GENELİ'][0]
            S[ad+'b']=' '.join(str(c) for q in R[:3] for c in q if c).upper()
        m=[re.findall(r'(20\d\d)(?:\s+YILI)?\s+('+'|'.join(AYL)+')',S[x+'b']) for x in('yolcu','yuk')]
        if m[0]!=m[1] or len(m[0])<2:durum['hata'].setdefault('dhmi_baslik',[]).append([u,S['yolcub'][:160],S['yukb'][:160]]);continue
        for i,(y,ay) in enumerate(m[0][:2]):
            a=f'{y}-{AYL.index(ay)+1:02d}';j=1+3*i
            K[a]={'ay':a,'ic_hat':int(S['yolcu'][j]),'dis_hat':int(S['yolcu'][j+1]),'yuk_ton':round(float(S['yuk'][j+2]),1)}
        time.sleep(.5)
    k=[K[x] for x in sorted(K)];yaz('dhmi_kumulatif',['ay','ic_hat','dis_hat','yuk_ton'],k)
    F=[]
    for x in k:
        y,m=int(x['ay'][:4]),int(x['ay'][5:]);o=K.get(f'{y}-{m-1:02d}') if m>1 else dict(ic_hat=0,dis_hat=0,yuk_ton=0)
        if o:F.append({'ay':x['ay'],'ic_hat':x['ic_hat']-o['ic_hat'],'dis_hat':x['dis_hat']-o['dis_hat'],'yuk_ton':round(x['yuk_ton']-o['yuk_ton'])})
    yaz('dhmi_aylik',['ay','ic_hat','dis_hat','yuk_ton'],F)
def eurocontrol():
    # Gunluk ucus: Turkiye (States.xlsx) + THY ve Pegasus haftalik ortalamasi (Stakeholder_Traffic.xlsx)
    def ac(u):
        r=al(f'https://www.eurocontrol.int/Economics/Download/{u}.xlsx');r.raise_for_status()
        return openpyxl.load_workbook(io.BytesIO(r.content),data_only=True,read_only=True)
    def satir(w,s):
        x=w[s];x.reset_dimensions();R=[q for q in x.iter_rows(values_only=True)];b=[str(c).strip() for c in R[0]]
        return [dict(zip(b,q)) for q in R[1:]]
    G={x['gun']:x for x in oku('ucus_gunluk')}
    for q in satir(ac('States'),'Data'):
        if q.get('Entity')!='Türkiye' or not q.get('Flights'):continue
        g=q['Day'].strftime('%Y-%m-%d');y=q['% vs Previous Year (7-day Moving Average)']
        G[g]={'gun':g,'ucus':int(q['Flights']),'gecen_yil':int(q['Flights Previous Year']),'ort7':round(float(q['Flights (7-day moving average)']),1),'yillik7':round(100*float(y),2)}
    if not G:raise ValueError('Turkiye satiri yok')
    L=[G[k] for k in sorted(G)];yaz('ucus_gunluk',['gun','ucus','gecen_yil','ort7','yillik7'],L)
    # panel icin: her pazar gunu + son gun
    yaz('ucus_hafta',['gun','ort7','yillik7'],[{k:x[k] for k in('gun','ort7','yillik7')} for i,x in enumerate(L) if i==len(L)-1 or datetime.date.fromisoformat(x['gun']).weekday()==6])
    S={x['gun']:x for x in oku('ucus_sirket')};N={}
    for q in satir(ac('Stakeholder_Traffic'),'AIRCRAFT_OPERATORS'):
        for ad,k in(('Turkish Airlines Group','thy'),('Pegasus','pgs')):
            for t in('WK','Y2D'):
                if q.get(t+'_AO_GRP_NAME')==ad:
                    N['gun']=q['WK_TO_DATE'].strftime('%Y-%m-%d')
                    N[f'{k}_{"hafta" if t=="WK" else "yil"}']=round(q[t+'_DAILY_FLIGHT'],1);N[f'{k}_{"hafta" if t=="WK" else "yil"}_yillik']=round(100*q[t+'_DIF_PREV_YEAR_PERC'],2)
    if 'thy_hafta' not in N or 'pgs_hafta' not in N:raise ValueError('THY/Pegasus satiri yok')
    S[N['gun']]=N;yaz('ucus_sirket',['gun']+[f'{k}_{t}{y}' for k in('thy','pgs') for t in('hafta','yil') for y in('','_yillik')],[S[k] for k in sorted(S)])
B='https://www.borsaistanbul.com/data/'
for ad,f in (('borsa_hisse',lambda:borsa('borsa_hisse',lambda a:f"{B}hspuyeislemaylik/{a[:4]}/hspuyeislemaylik{a.replace('-','')}.zip",'hisse')),
             ('borsa_viop',lambda:borsa('borsa_viop',lambda a:f"{B}vadeli/viopaylikishac{a.replace('-','')}.zip",'viop')),
             ('faktoring_kz',faktoring),('banka_kar',banka_kar),('dhmi',dhmi),('eurocontrol',eurocontrol)):
    try:f()
    except Exception as e:durum['hata'][ad]=f'{type(e).__name__}: {str(e)[:300]}'
(O/'durum.json').write_text(json.dumps(durum,ensure_ascii=False,indent=1),encoding='utf-8')
print(json.dumps(durum,ensure_ascii=False,indent=1))
