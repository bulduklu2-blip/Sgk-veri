"""En yeni SGK bulteninden Tablo 21 (hastane) ve Tablo 23 (recete) verisini CSV'ye cikarir."""
import csv, glob, re, openpyxl
AY = ["ocak","şubat","mart","nisan","mayıs","haziran","temmuz","ağustos","eylül","ekim","kasım","aralık"]
def ayno(v):
    s = str(v or "").strip().replace("İ","i").replace("I","ı").lower()
    return next((i+1 for i, a in enumerate(AY) if s.startswith(a)), None)
def yilmi(v):
    m = re.fullmatch(r"\s*(20\d\d)(\.0)?\*?\s*", str(v or "")); return int(m[1]) if m else None
son = sorted(glob.glob("veri/*.xlsx"))[-1]
w = openpyxl.load_workbook(son, data_only=True)
s21 = w[next(n for n in w.sheetnames if n.strip().startswith("21"))]
s23 = w[next(n for n in w.sheetnames if n.strip().startswith("23"))]
bas = [str(c or "") for c in next(s21.iter_rows(min_row=8, max_row=8, max_col=12, values_only=True))][2:12]
for b, k in zip(bas, ["DEVLET 2","DEVLET 3","ÖZEL","ÜNİVERSİTE","TOPLAM"]*2): assert b.startswith(k), (b, k)
H, y = {}, None
for r in s21.iter_rows(min_row=9, max_col=12, values_only=True):
    y = yilmi(r[0]) or y; m = ayno(r[1])
    if y and m and isinstance(r[6], (int, float)) and r[6]:
        v = [float(x) for x in r[2:12]]
        assert abs(sum(v[:4])-v[4]) < 1 and abs(sum(v[5:9])-v[9]) < 1, (y, m)
        H[y, m] = v
R = {}
for k in range(0, s23.max_column, 5):
    y = None
    for r in s23.iter_rows(min_col=k+1, max_col=k+5, values_only=True):
        y = yilmi(r[0]) or y; m = ayno(r[1])
        if y and m and isinstance(r[2], (int, float)) and r[2]: R[y, m] = (float(r[2]), float(r[3]))
def yy(a, b): return "" if not b else round((a/b-1)*100, 1)
with open("sgk_aylik.csv", "w", newline="", encoding="utf-8") as f:
    c = csv.writer(f)
    c.writerow("donem,devlet2_mn,devlet3_mn,ozel_mn,universite_mn,toplam_mn,devlet2_mr,devlet3_mr,ozel_mr,universite_mr,toplam_mr,ozel_basina_tl,ozel_mn_yillik_pct,ozel_mr_yillik_pct,recete_mn,recete_mr,recete_yillik_pct".split(","))
    for (y, m), v in sorted(H.items()):
        o = H.get((y-1, m)); r = R.get((y, m)); ro = R.get((y-1, m))
        c.writerow([f"{y}-{m:02d}"] + [round(x/1e3, 3) for x in v[:5]] + [round(x/1e6, 3) for x in v[5:]] + [round(v[7]/v[2])]
            + [yy(v[2], o[2]) if o else "", yy(v[7], o[7]) if o else ""]
            + ([round(r[0]/1e3, 2), round(r[1]/1e6, 2), yy(r[0], ro[0]) if ro else ""] if r else ["", "", ""]))
Y, M = max(H)
def top(y, i): return sum(H[y, m][i] for m in range(1, M+1))
with open("sgk_tur.csv", "w", newline="", encoding="utf-8") as f:
    c = csv.writer(f)
    c.writerow("tur,donem,mur_mn,mur_yillik_pct,fat_mr,fat_yillik_pct,basina_tl,ybb_mur_mn,ybb_mur_pct,ybb_fat_mr,ybb_fat_pct".split(","))
    for i, t in enumerate(["Devlet 2. basamak","Devlet 3. basamak","Özel","Üniversite","Toplam"]):
        a, b = H[Y, M], H[Y-1, M]
        c.writerow([t, f"{Y}-{M:02d}", round(a[i]/1e3, 2), yy(a[i], b[i]), round(a[i+5]/1e6, 2), yy(a[i+5], b[i+5]), round(a[i+5]/a[i]),
                    round(top(Y, i)/1e3, 1), yy(top(Y, i), top(Y-1, i)), round(top(Y, i+5)/1e6, 1), yy(top(Y, i+5), top(Y-1, i+5))])
print(son, "son donem", Y, M)
