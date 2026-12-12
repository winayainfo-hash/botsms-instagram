"""Kullanım: python main.py uret | yayinla | rapor"""
import json, os, sys, time, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
import icerik, gorsel, instagram

DURUM = Path("data/durum.json")
PLAN = Path("public/plan.json")

def oku():
    return json.loads(DURUM.read_text("utf-8")) if DURUM.exists() else {"gonderiler": []}

def kaydet(d):
    DURUM.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")

def bugun():
    return dt.datetime.now(ZoneInfo("Europe/Istanbul")).date()

def uret():
    d, t = oku(), bugun()
    p = icerik.sec(d, str(t))
    tur = os.getenv("TUR") or ("reels" if t.weekday() in (1, 3, 5) else "carousel")
    dosyalar = gorsel.uret(p, tur, f"public/{t}")
    aciklama = f"{p['caption']}\n\nbotsms.com.tr\n\n{icerik.HASHTAGS}"
    PLAN.write_text(json.dumps({"tarih": str(t), "konu": p["id"], "baslik": p["title"], "tur": tur,
                                "dosyalar": dosyalar, "aciklama": aciklama}, ensure_ascii=False, indent=1), "utf-8")
    print(t, tur, p["title"])

def yayinla():
    d, plan = oku(), json.loads(PLAN.read_text("utf-8"))
    if any(g["tarih"] == plan["tarih"] for g in d["gonderiler"]):
        print("Bugün zaten paylaşıldı."); return
    taban = os.environ["MEDIA_BASE_URL"].rstrip("/")
    urller = [f"{taban}/{plan['tarih']}/{f}" for f in plan["dosyalar"]]
    for u in urller:
        for _ in range(20):
            if requests.head(u, timeout=30).status_code == 200:
                break
            time.sleep(15)
        else:
            raise RuntimeError("Medya adresi açılmıyor: " + u)
    mid = instagram.yayinla(plan["tur"], urller, plan["aciklama"])
    d["gonderiler"].append({**{k: plan[k] for k in ("tarih", "konu", "baslik", "tur")}, "id": mid})
    kaydet(d)
    print("Yayınlandı:", mid)

def rapor():
    d = oku()
    for g in d["gonderiler"][-30:]:
        try:
            g["metrik"] = instagram.metrikler(g["id"])
        except RuntimeError as e:
            print("Metrik alınamadı:", g["tarih"], e)
    kaydet(d)
    satir = ["# BotSMS Instagram Raporu", "", f"Güncelleme: {bugun()}", "",
             "| Tarih | Tür | Başlık | Erişim | Görüntüleme | Kaydetme | Paylaşım | Beğeni | Yorum |",
             "|---|---|---|---|---|---|---|---|---|"]
    for g in reversed(d["gonderiler"][-30:]):
        m = g.get("metrik", {})
        satir.append("| " + " | ".join(str(x) for x in [g["tarih"], g["tur"], g["baslik"]] +
                     [m.get(k, "-") for k in ("reach", "views", "saved", "shares", "likes", "comments")]) + " |")
    Path("RAPOR.md").write_text("\n".join(satir) + "\n", "utf-8")

if __name__ == "__main__":
    {"uret": uret, "yayinla": yayinla, "rapor": rapor}[sys.argv[1]]()
