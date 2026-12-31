import re,io,zipfile,requests,html,openpyxl
from bddk_baglan import paket
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
def dene(ad,f):
    print('=====',ad,flush=True)
    try:f()
    except Exception as e:print('HATA',type(e).__name__,str(e)[:300])
def xl(u):
    z=zipfile.ZipFile(io.BytesIO(requests.get(u,headers=UA,timeout=90).content));return openpyxl.load_workbook(io.BytesIO(z.read(z.namelist()[0])),data_only=True)
def bddk():
    s=requests.Session();s.verify=paket();s.headers.update(UA);u='https://www.bddk.org.tr/BultenAylikBdmk/tr/Gosterim/Faktoring'
    t=s.get(u,timeout=90).text;tok=re.search(r'__RequestVerificationToken" type="hidden" value="([^"]+)',t)[1]
    r=s.post(u+'BasitRaporGetir',data={'__RequestVerificationToken':tok,'tabloNo':2,'yil':2026,'ay':9,'paraBirimi':'TL'},timeout=90).text
    for tr in re.findall(r'<tr.*?</tr>',r,re.S)[:70]:print([re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip() for x in re.findall(r'<t[dh].*?</t[dh]>',tr,re.S)])
    i=r.find('Finansman');print(re.sub(r'\s+',' ',r[max(0,i-1500):i+1500]))
    for x in re.findall(r'BasitRaporGetir\w*\([^)]*\)|\$\(.#(?:tabloNoH|yilH|ayH|paraBirimiH).\)[^;]*;',r)[:12]:print(x)
def borsa():
    w=xl('https://www.borsaistanbul.com/data/hspuyeislemaylik/2026/hspuyeislemaylik202611.zip').worksheets[0];R=list(w.iter_rows(values_only=True))
    print(list(enumerate(R[3])))
    for r in R[-22:]:print(r[:3],r[-6:])
    for r in R:
        if r[0] in('YKR','IYM'):print(r)
    w=xl('https://www.borsaistanbul.com/data/vadeli/viopaylikishac202611.zip')['VİOP TOPLAM- VIOP TOTAL']
    for r in list(w.iter_rows(values_only=True))[:16]:print(r)
def dhmi():
    b=requests.get('https://dhmi.gov.tr/Lists/Istatislikler/Attachments/445/TÜMÜ.xlsx',headers=UA,timeout=90).content
    w=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
    for s in('YOLCU','YÜK'):
        for r in w[s].iter_rows(values_only=True):
            if r[0] and 'GENEL' in str(r[0]):print(s,r)
for a,f in(('bddk',bddk),('borsa',borsa),('dhmi',dhmi)):dene(a,f)
