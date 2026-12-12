"""Günün içeriğini seçer/üretir. GEMINI_API_KEY varsa yeni metin yazdırır, yoksa hazır bankayı kullanır."""
import json, os, random, re, requests
BANNED = ["fake", "sahte", "sınırsız hesap", "ban", "tinder", "%99", "%100", "yasal", "bahis", "takipçi", "banka onay"]
HASHTAGS = "#sanalnumara #smsonay #gizlilik #dijitalgüvenlik #botsms"

def gecerli(p):
    try:
        metin = " ".join([p["title"], p["caption"]] + [a + " " + b for a, b in p["slides"]]).lower()
        kelimeler = set(re.findall(r"\w+", metin))
        yasak = any((w in kelimeler) if w.isalpha() else (w in metin) for w in BANNED)
        return (not yasak and len(p["slides"]) == 3 and len(p["title"]) <= 45 and len(p["caption"]) <= 400
                and all(len(a) <= 30 and len(b) <= 110 for a, b in p["slides"]))
    except (KeyError, TypeError, ValueError):
        return False

def yapay_zeka(konu, onceki):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    model = os.getenv("GEMINI_MODEL") or "gemini-flash-latest"
    istek = f"""Türkçe bir Instagram gönderisi yaz. Marka: BotSMS (botsms.com.tr), sanal numara ile SMS onayı.
Tema: {konu}. Odak: kişisel numara gizliliği ve güvenli kullanım. Uydurma rakam, garanti, yasallık iddiası,
sahte hesap açma veya platform kurallarını aşma önerisi YASAK. Bu başlıkları tekrarlama: {onceki}
Sadece JSON: {{"title": "en çok 45 karakter", "slides": [["en çok 30 karakter","en çok 110 karakter"], x3], "caption": "en çok 300 karakter"}}"""
    try:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": key}, timeout=60,
                          json={"contents": [{"parts": [{"text": istek}]}],
                                "generationConfig": {"responseMimeType": "application/json"}})
        r.raise_for_status()
        p = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        return p if gecerli(p) else None
    except Exception as e:
        print("Yapay zeka kullanılamadı, bankaya dönülüyor:", type(e).__name__)
        return None

def sec(durum, tarih):
    banka = json.load(open("data/icerikler.json", encoding="utf-8"))
    son = [g["konu"] for g in durum["gonderiler"][-5:]]
    adaylar = [p for p in banka if p["id"] not in son] or banka
    skor = {}
    for g in durum["gonderiler"]:
        m = g.get("metrik")
        if m:
            skor.setdefault(g["konu"], []).append(m.get("saved", 0) * 3 + m.get("shares", 0) * 3 + m.get("reach", 0) / 100)
    agirlik = [1 + min(sum(skor[p["id"]]) / len(skor[p["id"]]), 10) if p["id"] in skor else 3 for p in adaylar]
    taban = random.Random(tarih).choices(adaylar, weights=agirlik)[0]
    yeni = yapay_zeka(taban["title"], [g.get("baslik") for g in durum["gonderiler"][-20:]])
    return {**taban, **(yeni or {})}
