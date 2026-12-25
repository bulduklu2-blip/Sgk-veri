import json,pathlib,re,traceback,requests
from urllib.parse import urljoin
from bddk_baglan import paket
o=pathlib.Path('bddk');o.mkdir(exist_ok=True)
for f in o.iterdir():f.unlink()
try:
    s=requests.Session();s.verify=paket();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
    u='https://www.bddk.org.tr/BultenHaftalik';r=s.get(u,timeout=90);(o/'sayfa.html').write_text(r.text,encoding='utf-8')
    for i,j in enumerate(re.findall(r'<script[^>]+src="([^"]+)"',r.text)):
        if re.search(r'jquery|bootstrap|highcharts',j,re.I) and 'ulten' not in j:continue
        t=s.get(urljoin(r.url,j),timeout=60);(o/f'js{i}.txt').write_text(j+'\n'+t.text[:200000],encoding='utf-8')
    (o/'durum.txt').write_text(f'{r.status_code} {r.url} {len(r.text)}')
except Exception:(o/'hata.txt').write_text(traceback.format_exc()[-2500:])
