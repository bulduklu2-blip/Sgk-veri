import requests,re,pathlib,traceback
from urllib.parse import urljoin
o=pathlib.Path('findik');o.mkdir(exist_ok=True);L=[]
s=requests.Session();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
B='https://kib.org.tr/tr/ihracat-istatistikler-findik-istatistikleri'
for n,u in {'ana':B+'.html','sezon':B+'-sezonlara-gore-aylik-ihracat-rakamlari.html','bulten':B+'-aylik-bulten.html','ulke':B+'-ulkelere-gore-ihracat-istatistikleri-1.html','fatsa':'https://www.fatsatb.org.tr/docs/0_36507400_1780639979.pdf'}.items():
    try:
        r=s.get(u,timeout=60);L.append(f'{n} {r.status_code} {r.url} {r.headers.get("content-type")} {len(r.content)}')
        if 'html' in r.headers.get('content-type',''):
            (o/f'{n}.html').write_text(r.text,encoding='utf-8')
            for h,t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',r.text,re.S):
                if re.search(r'\.(pdf|xlsx?|docx?)|findik',h,re.I):L.append('   '+urljoin(r.url,h)+' | '+re.sub(r'<[^>]+>|\s+',' ',t).strip()[:90])
        else:(o/(n+'.pdf')).write_bytes(r.content)
    except Exception as e:L.append(f'{n} HATA {str(e)[:300]}')
(o/'kesif.txt').write_text('\n'.join(L),encoding='utf-8')
