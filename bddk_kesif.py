import json,pathlib,re,traceback,requests,html
from bddk_baglan import paket
o=pathlib.Path('bddk');o.mkdir(exist_ok=True)
for f in o.iterdir():f.unlink()
B='https://www.bddk.org.tr'
try:
    s=requests.Session();s.verify=paket();s.headers['User-Agent']='Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'
    r=s.get(B+'/BultenHaftalik',timeout=90)
    fm=[f for f in re.findall(r'<form action="/BultenHaftalik/" method="post">.*?</form>',r.text,re.S) if 'tabloId' in f][0]
    d={}
    for i in re.findall(r'<input[^>]+>',fm):
        n=re.search(r'name="([^"]*)"',i);v=re.search(r'value="([^"]*)"',i)
        if n:d[n[1]]=html.unescape(v[1]) if v else ''
    d['tabloId']='290'
    r2=s.post(B+'/BultenHaftalik/',data=d,timeout=90);(o/'t290.html').write_text(r2.text,encoding='utf-8')
    out=[{k:v for k,v in d.items() if 'Token' not in k}]
    tr=re.search(r'"tarih": \'([\d.]+)\'',r2.text)[1]
    c=re.findall(r"ShowModalGraph\(([^)]*)\)",r2.text);seen=[]
    for a in c:
        a=[x.strip().strip("'\"") for x in a.split(',')]
        if len(a)==3 and a[0] not in [x[0] for x in seen] and a[0].isdigit():seen.append(a)
    for a in seen[:2]:
        j=s.post(B+'/BultenHaftalik/tr/Home/KiyaslamaJsonGetir',data=dict(dil='tr',tarih=tr,id=a[0],parabirimi=a[1],sutun=a[2],tarafKodu='10001',gun=900),headers={'X-Requested-With':'XMLHttpRequest'},timeout=90)
        out.append([a,j.status_code,j.text[:6000]])
    out.append(c[:80]);(o/'dene.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
except Exception:(o/'hata.txt').write_text(traceback.format_exc()[-2500:])
