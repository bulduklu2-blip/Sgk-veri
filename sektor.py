import re,io,zipfile,requests,html,openpyxl
from bddk_baglan import paket
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
def dene(ad,f):
    print('=====',ad,flush=True)
    try:f()
    except Exception as e:print('HATA',type(e).__name__,str(e)[:300])
def xl(b,n=14):
    w=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
    for s in w.worksheets:
        print('#',s.title,s.dimensions);R=list(s.iter_rows(values_only=True))
        for r in R[:n]+R[-6:]:print([x for x in r][:16])
def bddk():
    s=requests.Session();s.verify=paket();s.headers.update(UA);u='https://www.bddk.org.tr/BultenAylikBdmk/tr/Gosterim/Faktoring'
    t=s.get(u,timeout=90).text;tok=re.search(r'__RequestVerificationToken" type="hidden" value="([^"]+)',t)[1]
    for x in re.findall(r'<(?:li|a|option)[^>]*(?:tablo|Tablo)[^>]*>[^<]*',t)[:20]:print(x[:300])
    for no in range(1,8):
        r=s.post(u+'BasitRaporGetir',data={'__RequestVerificationToken':tok,'tabloNo':no,'yil':2026,'ay':9,'paraBirimi':'TL'},headers={'X-Requested-With':'XMLHttpRequest'},timeout=90)
        print('--',no,r.status_code,r.headers.get('content-type'),len(r.text));print(re.sub(r'\s+',' ',r.text)[:(6000 if no==2 else 500)])
def borsa():
    for u in ('https://www.borsaistanbul.com/data/vadeli/viopaylikishac202611.zip','https://www.borsaistanbul.com/data/hspuyeislemaylik/2026/hspuyeislemaylik202611.zip'):
        z=zipfile.ZipFile(io.BytesIO(requests.get(u,headers=UA,timeout=90).content))
        for n in z.namelist():xl(z.read(n))
def dhmi():
    r=requests.get('https://dhmi.gov.tr/Sayfalar/istatistikler.aspx',headers=UA,timeout=90)
    a=[html.unescape(x) for x in re.findall(r'href="([^"]*Attachments[^"]*xlsx)"',r.text)];print(len(a),a[-3:])
    for i in sorted({m for m in re.findall(r'>([^<>]*(?:202[456])[^<>]*)<',r.text)})[:40]:print(i.strip())
    b=max(a,key=lambda x:int(re.search(r'/(\d+)/',x)[1]));print(b);xl(requests.get(b,headers=UA,timeout=90).content,10)
for a,f in(('bddk',bddk),('borsa',borsa),('dhmi',dhmi)):dene(a,f)
