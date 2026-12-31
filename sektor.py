import re,io,zipfile,requests,html
from bddk_baglan import paket
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
def dene(ad,f):
    print('=====',ad,flush=True)
    try:f()
    except Exception as e:print('HATA',type(e).__name__,str(e)[:300])
def bddk():
    s=requests.Session();s.verify=paket();s.headers.update(UA);u='https://www.bddk.org.tr/BultenAylikBdmk/tr/Gosterim/Faktoring'
    t=s.get(u,timeout=90).text
    for f in re.findall(r'<form.*?</form>',t,re.S)[:12]:print(re.sub(r'\s+',' ',f)[:900]);print('--')
    for x in re.findall(r'(?:url|action|src)\s*[:=]\s*["\'][^"\']+["\']',t):print(x)
    i=t.find('Kâr Zarar');print(re.sub(r'\s+',' ',t[max(0,i-1500):i+500]))
def borsa():
    for u in ('https://www.borsaistanbul.com/data/vadeli/viopaylikishac202611.zip','https://www.borsaistanbul.com/data/hspuyeislemaylik/2026/hspuyeislemaylik202611.zip'):
        r=requests.get(u,headers=UA,timeout=90);print(u,r.status_code,len(r.content))
        z=zipfile.ZipFile(io.BytesIO(r.content))
        for n in z.namelist():
            b=z.read(n);print(n,len(b));print(b[:1500].decode('cp1254','replace') if not n.lower().endswith(('xls','xlsx')) else 'excel')
def eia():
    r=requests.get('https://www.eia.gov/dnav/pet/hist_xls/EER_EPJK_PF4_RGC_DPGm.xls',headers=UA,timeout=90);print(r.status_code,len(r.content))
    import xlrd;b=xlrd.open_workbook(file_contents=r.content);w=b.sheet_by_index(1)
    for i in list(range(4))+list(range(w.nrows-4,w.nrows)):print(w.row_values(i))
def dhmi():
    r=requests.get('https://dhmi.gov.tr/Sayfalar/istatistikler.aspx',headers=UA,timeout=90);print(r.status_code,len(r.text))
    for x in re.findall(r'href="([^"]*Attachments[^"]*)"',r.text)[:40]:print(html.unescape(x))
for a,f in(('bddk',bddk),('borsa',borsa),('eia',eia),('dhmi',dhmi)):dene(a,f)
