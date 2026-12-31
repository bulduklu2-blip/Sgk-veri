import csv, datetime as dt, os, re, sys, traceback
from playwright.sync_api import sync_playwright
URL = "https://bildirim.epdk.gov.tr/bildirim-portal/faces/pages/tarife/petrol/yonetim/bultenSorgula.xhtml"
DOSYA = "akaryakit/pompa_gunluk.csv"
TANI = "akaryakit/tani"
BASLANGIC = dt.date(2025, 1, 1)
AZAMI_GUN = int(os.environ.get("AZAMI_GUN", "450"))
def oku():
 if not os.path.exists(DOSYA):
  return {}
 with open(DOSYA, newline="", encoding="utf-8") as f:
  return {r["tarih"]: r for r in csv.DictReader(f)}
def yaz(satirlar):
 os.makedirs("akaryakit", exist_ok=True)
 with open(DOSYA, "w", newline="", encoding="utf-8") as f:
  w = csv.DictWriter(f, fieldnames=["tarih", "benzin", "motorin"])
  w.writeheader()
  for t in sorted(satirlar):
   w.writerow(satirlar[t])
def sayi(s):
 s = s.strip().replace(" ", "")
 if "," in s and "." in s:
  s = s.replace(".", "").replace(",", ".")
 elif "," in s:
  s = s.replace(",", ".")
 return float(s)
def sorgula(page, gun):
 gg = gun.strftime("%d.%m.%Y")
 page.goto(URL, wait_until="domcontentloaded", timeout=60000)
 kutu = page.locator("input[type=text]").first
 kutu.click()
 kutu.fill(gg)
 page.keyboard.press("Escape")
 page.get_by_role("button", name="Sorgula").click()
 page.wait_for_selector("text=Fiyat Geçerlilik Tarihi", timeout=45000)
 page.wait_for_timeout(500)
 metin = page.inner_text("body")
 m = re.search(r"Fiyat Geçerlilik Tarihi:\s*(\d{2}\.\d{2}\.\d{4})", metin)
 if not m or m.group(1) != gg:
  return None, f"bulten tarihi {m.group(1) if m else '?'} != {gg}"
 fiyat = {}
 for tr in page.locator("tr").all():
  tds = tr.locator("td").all_inner_texts()
  if len(tds) >= 3 and tds[-1].strip() == "Litre":
   ad = tds[0].strip()
   if ad == "Kurşunsuz Benzin 95 Oktan":
    fiyat["benzin"] = sayi(tds[1])
   elif ad == "Motorin":
    fiyat["motorin"] = sayi(tds[1])
 if "benzin" not in fiyat or "motorin" not in fiyat:
  return None, "benzin/motorin satiri bulunamadi"
 return {"tarih": gun.isoformat(), "benzin": f"{fiyat['benzin']:.5f}", "motorin": f"{fiyat['motorin']:.5f}"}, ""
def main():
 satirlar = oku()
 bugun = (dt.datetime.utcnow() + dt.timedelta(hours=3)).date()
 eksik = []
 g = BASLANGIC
 while g <= bugun:
  if g.isoformat() not in satirlar:
   eksik.append(g)
  g += dt.timedelta(days=1)
 eksik = eksik[-AZAMI_GUN:] if len(eksik) > AZAMI_GUN else eksik
 print(f"{len(satirlar)} gun kayitli, {len(eksik)} eksik gun sorgulanacak")
 hatalar = []
 with sync_playwright() as p:
  b = p.chromium.launch()
  page = b.new_page(locale="tr-TR")
  for i, gun in enumerate(eksik):
   for deneme in range(2):
    try:
     r, neden = sorgula(page, gun)
     if r:
      satirlar[r["tarih"]] = r
     else:
      hatalar.append(f"{gun}: {neden}")
     break
    except Exception as e:
     if deneme == 1:
      hatalar.append(f"{gun}: {type(e).__name__}: {e}".splitlines()[0])
      if not os.path.exists(TANI):
       os.makedirs(TANI, exist_ok=True)
       try:
        page.screenshot(path=f"{TANI}/hata.png", full_page=True)
        open(f"{TANI}/hata.html", "w", encoding="utf-8").write(page.content())
        open(f"{TANI}/hata.txt", "w", encoding="utf-8").write(traceback.format_exc())
       except Exception:
        pass
   if (i + 1) % 50 == 0:
    yaz(satirlar)
    print(f"{i + 1}/{len(eksik)}")
  b.close()
 yaz(satirlar)
 os.makedirs("akaryakit", exist_ok=True)
 with open("akaryakit/durum.txt", "w", encoding="utf-8") as f:
  f.write(f"son_calisma={dt.datetime.utcnow().isoformat(timespec='seconds')}Z\n")
  f.write(f"kayitli_gun={len(satirlar)}\n")
  f.write(f"son_tarih={max(satirlar) if satirlar else ''}\n")
  f.write(f"hata_sayisi={len(hatalar)}\n")
  f.write("\n".join(hatalar[-30:]) + "\n")
 print(f"bitti: {len(satirlar)} gun, {len(hatalar)} hata")
 if eksik and len(hatalar) == len(eksik):
  sys.exit(1)
if __name__ == "__main__":
 main()
