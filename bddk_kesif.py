import json,pathlib,subprocess,traceback
from playwright.sync_api import sync_playwright
pathlib.Path('bddk').mkdir(exist_ok=True)
k=[]
for u in('https://www.bddk.org.tr/BultenHaftalik','https://www.bddk.org.tr/'):
    r=subprocess.run(['curl','-sS','-L','-m','40','-A','Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36','-o','/tmp/x','-w','%{http_code} %{size_download} %{time_total} %{url_effective}',u],capture_output=True,text=True);k.append([u,r.stdout,r.stderr[-300:]])
pathlib.Path('bddk/tani.txt').write_text(json.dumps(k,ensure_ascii=False,indent=1))
try:
    o=pathlib.Path('bddk');ag=[]
    with sync_playwright() as p:
        b=p.chromium.launch();s=b.new_context(locale='tr-TR',viewport={'width':1400,'height':1600}).new_page()
        def r(q):
            if q.resource_type in('xhr','fetch','document'): ag.append([q.method,q.url,(q.post_data or '')[:800]])
        s.on('request',r)
        s.goto('https://www.bddk.org.tr/BultenHaftalik',wait_until='domcontentloaded',timeout=90000);s.wait_for_timeout(5000)
        n=0
        t=s.get_by_text('Takipteki Alacaklar')
        for i in range(t.count()):
            if t.nth(i).is_visible():
                t.nth(i).click();n+=1;s.wait_for_timeout(5000);break
        (o/'sayfa.html').write_text(s.content(),encoding='utf-8');s.screenshot(path='bddk/sayfa.png',full_page=True)
        tb=s.evaluate("[...document.querySelectorAll('table')].map(t=>[...t.rows].map(r=>[...r.cells].map(c=>c.innerText.trim())))")
        sl=s.evaluate("[...document.querySelectorAll('select')].map(s=>[s.id,s.name,s.options.length,[...s.options].slice(0,6).map(o=>[o.value,o.text.trim()])])")
        json.dump({'tik':n,'ag':ag,'select':sl,'tablo':tb},open('bddk/kesif.json','w',encoding='utf-8'),ensure_ascii=False,indent=1);b.close()

except Exception:
    pathlib.Path('bddk/hata.txt').write_text(traceback.format_exc()[-2500:])
