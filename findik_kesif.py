import requests,re,pathlib,json,time,io,html,pdfplumber,openpyxl
from urllib.parse import urljoin
o=pathlib.Path('findik');o.mkdir(exist_ok=True);L=[]
s=requests.Session();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
def al(n,u,**k):
    try:
        r=s.get(u,timeout=90,**k);L.append(f'{n} {r.status_code} {len(r.content)} {r.url}');return r
    except Exception as e:L.append(f'{n} HATA {str(e)[:250]}')
def pdf(n,u):
    r=al(n,u)
    if r is not None and r.content[:4]==b'%PDF':
        with pdfplumber.open(io.BytesIO(r.content)) as p:t='\n=====\n'.join(x.extract_text(layout=True) or '' for x in p.pages[:40])
        t='\n'.join(re.sub(r' {3,}','   ',q) for q in t.split('\n') if q.strip())
        (o/f'{n}.txt').write_text(t,encoding='utf-8')
        if len(t)<200:(o/f'{n}.pdf').write_bytes(r.content)
pdf('ihbir','https://ihbir.org.tr/wp-content/uploads/2026-HUBUBAT-AYLIK-RAPOR-KASIM-AYI.pdf')
T='https://www.turkseker.gov.tr/data/ihaleler/Duyurular_ILAN_'
for q in('2026_12_25_15_20_45_949','2026_12_16_18_23_04_951','2026_10_09_16_10_07_769'):pdf('ts_'+q,T+q+'.pdf')
r=al('tsv','https://www.turkseker.gov.tr/PdfViewer.aspx?lang=tr');
if r is not None:(o/'tsv.html').write_bytes(r.content)
r=al('ts','https://www.turkseker.gov.tr/')
if r is not None:
    for h in sorted(set(re.findall(r'href="([^"]*(?:ILAN|Duyuru|duyuru|haber)[^"]*)"',r.text))):L.append('   ts '+h)
r=al('wb','https://www.worldbank.org/en/research/commodity-markets')
u=re.search(r'https://thedocs[^"]*CMO-Historical-Data-Monthly\.xlsx',r.text)[0];r=al('wbx',u)
w=openpyxl.load_workbook(io.BytesIO(r.content),data_only=True,read_only=True)['Monthly Prices'];R=list(w.iter_rows(values_only=True))
(o/'wb.txt').write_text('\n'.join(json.dumps([str(c) if c is not None else None for c in x],ensure_ascii=False) for x in R[3:7]+R[-3:]),encoding='utf-8')
r=al('tim','https://tim.org.tr/tr/ihracat-rakamlari')
S=[html.unescape(h) for h in re.findall(r'href="([^"]*sektorel-bazda[^"]*)"',r.text)];L.append(f'tim dosya {len(S)}');L+=['  '+x for x in S[:3]+S[-3:]]
r=al('timx',urljoin('https://tim.org.tr/',S[0]))
wb=openpyxl.load_workbook(io.BytesIO(r.content),data_only=True)
(o/'tim.txt').write_text('\n'.join(ws.title+' '+json.dumps([str(c)[:40] for c in x if c is not None],ensure_ascii=False) for ws in wb for x in ws.iter_rows(values_only=True) if any(x)),encoding='utf-8')
for y in range(2023,2027):
    for c in('1704','170490','1806'):
        p=','.join(f'{y}{m:02d}' for m in range(1,13))
        for n in range(4):
            r=al(f'ct {c} {y}',f'https://comtradeapi.un.org/public/v1/preview/C/M/HS?reporterCode=792&period={p}&cmdCode={c}&flowCode=X&partnerCode=0');time.sleep(4)
            if r is not None and r.status_code==200:
                with (o/'ct.csv').open('a') as f:
                    for d in r.json().get('data',[]):f.write(f"{c},{d['period']},{d['netWgt']},{d['primaryValue']},{d.get('customsCode')},{d.get('motCode')},{d.get('partner2Code')}\n")
                break
            time.sleep(6)
(o/'kesif.txt').write_text('\n'.join(L),encoding='utf-8')
