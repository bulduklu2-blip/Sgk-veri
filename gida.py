"""Findik (KIB) ve sekerleme (IHBIR, BM Comtrade/TUIK), emtia (Dunya Bankasi), Turkseker duyurulari. Cikti: gida/"""
import requests,re,pathlib,json,time,io,csv,datetime,html,pdfplumber,openpyxl,traceback
from urllib.parse import urljoin
o=pathlib.Path('gida');o.mkdir(exist_ok=True);D={'calisma':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
s=requests.Session();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
AY=['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık']
oku=lambda p:list(csv.DictReader(open(p))) if p.exists() else []
def yaz(p,R,B):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,B);w.writeheader();w.writerows(R)
def pdfm(b,n=60):
    with pdfplumber.open(io.BytesIO(b)) as p:return '\n=====\n'.join(x.extract_text(layout=True) or '' for x in p.pages[:n])
sy=lambda x:float(x.replace('.','').replace(',','.'))
def is_(ad,f):
    try:D[ad]=f()
    except Exception:D[ad]='HATA '+traceback.format_exc()[-600:]
def findik():
    V={r['donem']:r for r in oku(o/'findik_aylik.csv')};L=[]
    for u in('https://kib.org.tr/tr/ihracat-istatistikler-findik-istatistikleri-sezonlara-gore-aylik-ihracat-rakamlari.html',):
        t=s.get(u,timeout=60).text;L+=[urljoin(u,h) for h in re.findall(r'href="([^"]+sezon[^"]+\.pdf)"',t)]
    for u in dict.fromkeys(L):
        t=pdfm(s.get(u,timeout=60).content);S=[int(a) for a in re.findall(r'(20\d\d)-20\d\d Sezonu',t)][:4];g=set()
        for q in t.split('\n'):
            m=re.match(r'\s*('+'|'.join(AY)+r')\b(.*)',q)
            if not m or m[1] in g:continue
            g.add(m[1]);n=re.findall(r'(\d[\d.]*) +-?\d+ +(\d{1,3}(?:\.\d{3}){2,3})',m[2]);k=AY.index(m[1])+1
            for y,(a,b) in zip(S[-len(n):] if len(n)<len(S) else S,n):
                d=f'{y if k>=9 else y+1}-{k:02d}';V[d]={'donem':d,'ton':int(sy(a)),'usd':int(sy(b))}
    t=pdfm(s.get('https://kib.org.tr/files/downloads/aylikbulten.pdf',timeout=60).content);(o/'kib_bulten.txt').write_text('\n'.join(q for q in t.split('\n') if q.strip())[:6000],encoding='utf-8')
    B=re.findall(r'(\d\d)\s*-\s*(\d\d) ('+'|'.join(AY)+r') (20\d\d)\s+([\d.]+)\s+([\d.]+)',t)
    for a,_,m,y,x,z in B:
        if a=='01':
            d=f'{y}-{AY.index(m)+1:02d}';V[d]={'donem':d,'ton':int(sy(x)),'usd':int(sy(z))}
    K=re.findall(r'01 Eylül\s*[–-]\s*\d\d ('+'|'.join(AY)+r') (20\d\d)\s+([\d.]+)\s+([\d.]+)',t)
    yaz(o/'findik_aylik.csv',[V[k] for k in sorted(V)],['donem','ton','usd'])
    return {'son':max(V),'bulten_kumulatif':K[:3],'pdf':L}
def ulke():
    u='https://kib.org.tr/tr/ihracat-istatistikler-findik-istatistikleri-ulkelere-gore-ihracat-istatistikleri-1.html'
    for h,t in re.findall(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>',s.get(u,timeout=60).text,re.S):
        t=re.sub(r'<[^>]+>|\s+',' ',t);m=re.search(r'(20\d\d-\d\d)',t)
        if not m:continue
        R=[]
        for q in pdfm(s.get(urljoin(u,h),timeout=60).content).split('\n'):
            n=re.match(r'\s*(.+?)\s{2,}(\d[\d.]*)\s+(\d[\d.]*)\s*$',q)
            if n:R.append({'sezon':m[1],'ulke':n[1].strip(),'ton':round(sy(n[2])/1000,1),'usd':int(sy(n[3]))})
        top=[r for r in R if r['ulke']=='TOPLAM'];yaz(o/'findik_ulke.csv',R,['sezon','ulke','ton','usd'])
        return {'sezon':m[1],'ulke':len(R),'fark':round(sum(r['usd'] for r in R if r['ulke']!='TOPLAM')-top[0]['usd']) if top else None}
def emtia():
    t=s.get('https://www.worldbank.org/en/research/commodity-markets',timeout=60).text
    w=openpyxl.load_workbook(io.BytesIO(s.get(re.search(r'https://thedocs[^"]*CMO-Historical-Data-Monthly\.xlsx',t)[0],timeout=120).content),data_only=True,read_only=True)['Monthly Prices']
    R=list(w.iter_rows(values_only=True));hi=[i for i,x in enumerate(R[:12]) if 'Cocoa' in [str(c).strip() for c in x]][0];H=[str(c).strip() for c in R[hi]]
    K={'kakao_kg':'Cocoa','seker_dunya_kg':'Sugar, world','seker_ab_kg':'Sugar, EU','misir_ton':'Maize'};O=[]
    for x in R[hi+2:]:
        m=re.match(r'(\d{4})M(\d\d)',str(x[0]))
        if m and m[1]>='2019':O.append({'donem':f'{m[1]}-{m[2]}',**{k:(x[H.index(v)] if isinstance(x[H.index(v)],(int,float)) else '') for k,v in K.items()}})
    yaz(o/'emtia.csv',O,['donem']+list(K));return O[-1]
def ihbir():
    V={r['donem']:r for r in oku(o/'ihbir.csv') if 'jelibon_bin' in r};y=datetime.date.today().year
    A=['OCAK','SUBAT','MART','NISAN','MAYIS','HAZIRAN','TEMMUZ','AGUSTOS','EYLUL','EKIM','KASIM','ARALIK'];L={}
    for h in re.findall(r'href="([^"]+HUBUBAT-AYLIK-RAPOR-[^"]+\.pdf)"',s.get('https://ihbir.org.tr/',timeout=60).text):
        m=re.search(r'(20\d\d)-HUBUBAT-AYLIK-RAPOR-([A-Z]+)',h)
        if m and m[2] in A:L[f'{m[1]}-{A.index(m[2])+1:02d}']=h
    for q in(y-1,y):
        for i,a in enumerate(A):L.setdefault(f'{q}-{i+1:02d}',f'https://ihbir.org.tr/wp-content/uploads/{q}-HUBUBAT-AYLIK-RAPOR-{a}-AYI.pdf')
    dur={}
    for d,u in sorted(L.items()):
        if d in V and V[d].get('kaynak')=='rapor':continue
        r=s.get(u,timeout=60)
        if r.content[:4]!=b'%PDF':dur[d]=r.status_code;continue
        T=[re.sub(r'\s+',' ',q).strip() for q in pdfm(r.content).split('\n')];g={}
        for q in T:
            for k,p in{'jelibon':r'170490650000 .*?(\d[\d.]*) (\d[\d.]*) -?[\d,]+ ?%','seker':r'(?:.* )?ŞEKER VE ŞEKER MAMÜLLERİ (\d[\d.]*) (\d[\d.]*) -?[\d,]+%','kakao':r'(?:.* )?KAKAOLU MAMULLER (\d[\d.]*) (\d[\d.]*) -?[\d,]+%'}.items():
                m=re.match(p,q)
                if m:g.setdefault(k,[]).append((sy(m[1]),sy(m[2])))
        dur[d]={k:v[:4] for k,v in g.items()}
        e=f'{int(d[:4])-1}{d[4:]}'
        for dd,j,ky in((e,0,'gecen_yil_sutunu'),(d,1,'rapor')):
            if dd in V and V[dd].get('kaynak')=='rapor':continue
            V[dd]={'donem':dd,'jelibon_bin':max(q[j] for q in g['jelibon']) if g.get('jelibon') else '','seker_mamul_bin':g['seker'][0][j] if g.get('seker') else '','kakaolu_bin':g['kakao'][0][j] if g.get('kakao') else '','kaynak':ky}
    yaz(o/'ihbir.csv',[V[k] for k in sorted(V)],['donem','jelibon_bin','seker_mamul_bin','kakaolu_bin','kaynak']);return dur
def comtrade():
    B=['donem','kod','kg','usd'];V={(r['donem'],r['kod']):r for r in oku(o/'comtrade.csv')};bugun=datetime.date.today();n=0;t0=time.time();hata=[]
    KOD=['170490','180690','080221','080222','200819']
    A=[(y,m) for y in range(2023,bugun.year+1) for m in range(1,13) if f'{y}-{m:02d}'<bugun.strftime('%Y-%m')][::-1]
    for y,m in A:
        d=f'{y}-{m:02d}'
        if all((d,c) in V for c in KOD):continue
        if time.time()-t0>900:break
        for _ in range(4):
            try:r=s.get(f'https://comtradeapi.un.org/public/v1/preview/C/M/HS?reporterCode=792&period={y}{m:02d}&cmdCode={",".join(KOD)}&flowCode=X&partnerCode=0',timeout=40)
            except Exception as e:hata.append(str(e)[:60]);continue
            time.sleep(2);n+=1
            if r.status_code==200:break
            hata.append([d,r.status_code,r.text[:80]]);time.sleep(4)
        else:continue
        for x in r.json().get('data',[]):
            if x.get('partner2Code')==0 and x.get('motCode')==0 and x.get('customsCode')=='C00':V[(d,x['cmdCode'])]={'donem':d,'kod':x['cmdCode'],'kg':int(x['netWgt'] or 0),'usd':int(x['primaryValue'])}
        yaz(o/'comtrade.csv',[V[k] for k in sorted(V)],B)
    return {'istek':n,'son':max(V)[0] if V else None,'hata':hata[:6]}
def turkseker():
    f=o/'turkseker_duyuru.json';V=json.loads(f.read_text()) if f.exists() else {}
    t=s.get('https://www.turkseker.gov.tr/',timeout=60).text
    for h in set(re.findall(r'href="([^"]*Duyurular_ILAN[^"]*\.pdf)"',t)):
        u=urljoin('https://www.turkseker.gov.tr/',h)
        if u in V:continue
        try:V[u]=re.sub(r'\s+',' ',pdfm(s.get(u,timeout=60).content,3))[:1500]
        except Exception as e:V[u]='OKUNAMADI '+str(e)[:80]
    f.write_text(json.dumps(V,ensure_ascii=False,indent=1));return len(V)
def tim():
    t=s.get('https://tim.org.tr/tr/ihracat-rakamlari',timeout=90).text;V={}
    H=[html.unescape(h) for h in re.findall(r'href="([^"]*sektorel-bazda[^"]*)"',t)];S={}
    for h in H:
        m=re.search(r'/(20\d\d)-(\d\d)-sektorel',h)
        if m and m[1]>='2022':S[m[1]]=max(S.get(m[1],(0,'')),(int(m[2]),h))
    for y,(son,h) in S.items():
        for x in openpyxl.load_workbook(io.BytesIO(s.get(urljoin('https://tim.org.tr/',h),timeout=60).content),data_only=True).worksheets[0].iter_rows(values_only=True):
            x=[c for c in x if c is not None];a=str(x[0]).strip() if x else ''
            for k,p in(('findik','Fındık'),('hububat','Hububat')):
                if a.startswith(p) and len(x)>son:
                    for i in range(son):V.setdefault(f'{y}-{i+1:02d}',{'donem':f'{y}-{i+1:02d}'})[k+'_bin']=round(float(x[i+1]),1)
    yaz(o/'tim.csv',[V[k] for k in sorted(V)],['donem','findik_bin','hububat_bin']);return max(V)
import sys
f0=o/'durum.json';eski=json.loads(f0.read_text(encoding='utf-8')) if f0.exists() else {}
D={**eski,**D};FN=dict(findik=findik,ulke=ulke,emtia=emtia,turkseker=turkseker,tim=tim,ihbir=ihbir,comtrade=comtrade)
for a in(sys.argv[1:] or FN):
    t0=time.time();is_(a,FN[a]);D.setdefault('sure',{})[a]=round(time.time()-t0);f0.write_text(json.dumps(D,ensure_ascii=False,indent=1),encoding='utf-8')
