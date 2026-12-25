import requests,re,pathlib,json,time,io,pdfplumber
from urllib.parse import urljoin
o=pathlib.Path('findik');o.mkdir(exist_ok=True);L=[]
s=requests.Session();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
def al(n,u,**k):
    try:
        r=s.get(u,timeout=60,**k);L.append(f'{n} {r.status_code} {r.url} {r.headers.get("content-type")} {len(r.content)} {r.headers.get("last-modified")}');return r
    except Exception as e:L.append(f'{n} HATA {str(e)[:250]}')
K='https://kib.org.tr/files/downloads/'
P={'sezon':K+'sezonluk25-26.pdf','sezon2':K+'sezonluk26-27.pdf','bulten':K+'aylikbulten.pdf','ulke2526':K+'ulke25-26.pdf','ulke2627':K+'ulke26-27.pdf','ulke2425':K+'24-25-ulkeler.pdf','ulke2025':'https://kib.org.tr/files/%C3%BClke-2025.pdf','ulke2026':'https://kib.org.tr/files/%C3%BClke-2026.pdf'}
for n,u in P.items():
    r=al(n,u)
    if r is not None and r.content[:4]==b'%PDF':
        with pdfplumber.open(io.BytesIO(r.content)) as p:
            t='\n=====\n'.join((x.extract_text(layout=True) or '')+'\n--T--\n'+'\n'.join(json.dumps(y,ensure_ascii=False) for y in x.extract_tables()) for x in p.pages)
        (o/f'{n}.txt').write_text(t,encoding='utf-8')
        if len(t)<400:(o/f'{n}.pdf').write_bytes(r.content)
for i in('PCOCOUSDM','PSUGAISAUSDM','PMAIZMTUSDM'):
    r=al(i,'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+i+'&cosd=2020-01-01')
    if r is not None:(o/f'{i}.csv').write_text(r.text[:20000])
for c in('1704','1806','080222','170490'):
    for p in('202608','202609','202610','202611'):
        r=al(f'ct{c}_{p}',f'https://comtradeapi.un.org/public/v1/preview/C/M/HS?reporterCode=792&period={p}&cmdCode={c}&flowCode=X&partnerCode=0')
        if r is not None:(o/'ct.txt').open('a').write(f'{c} {p} {r.text[:900]}\n')
        time.sleep(1.5)
for n,u in {'tim':'https://tim.org.tr/tr/ihracat-rakamlari','turkseker':'https://www.turkseker.gov.tr/','ts2':'https://www.turkseker.gov.tr/seker-satis-fiyatlari','wb':'https://www.worldbank.org/en/research/commodity-markets','ihbir':'https://ihbir.org.tr/','ihb2':'https://www.iib.org.tr/tr/ihracat-istatistikler.html'}.items():
    r=al(n,u)
    if r is not None and 'html' in r.headers.get('content-type',''):
        for h,t in dict(re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',r.text,re.S)).items():
            t=re.sub(r'<[^>]+>|\s+',' ',t).strip()
            if re.search(r'\.(pdf|xlsx?)|fiyat|istatist|rakam|satis',h+t,re.I):L.append('   '+urljoin(r.url,h)+' | '+t[:90])
(o/'kesif.txt').write_text('\n'.join(L),encoding='utf-8')
