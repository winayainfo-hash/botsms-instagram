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

def yapay_zeka(onceki):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    model = os.getenv("GEMINI_MODEL") or "gemini-flash-latest"
    istek = f"""Türkçe bir Instagram Reels metni yaz. Marka: BotSMS (botsms.com.tr), sanal numara ile SMS onayı.
Alan: telefon numarası gizliliği, dijital güvenlik, dolandırıcılıktan korunma, hizmetin kullanımı.
Aşağıdaki konulardan TAMAMEN FARKLI, yeni bir konu seç: {onceki}
Uydurma rakam, garanti, yasallık iddiası, sahte hesap açma veya platform kurallarını aşma önerisi YASAK.
Sadece JSON: {{"title": "en çok 45 karakter", "slides": [["en çok 30 karakter","en çok 110 karakter"], x3], "caption": "en çok 300 karakter"}}"""
    try:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": key}, timeout=60,
                          json={"contents": [{"parts": [{"text": istek}]}],
                                "generationConfig": {"responseMimeType": "application/json"}})
        r.raise_for_status()
        p = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        return p if gecerli(p) and p["title"] not in onceki else None
    except Exception as e:
        print("Yapay zeka kullanılamadı, bankaya dönülüyor:", type(e).__name__)
        return None

def sec(durum, tarih):
    """Konuyu Gemini yazar (3 deneme). Yalnızca hepsi başarısız olursa hazır bankadan seçer."""
    basliklar = [g.get("baslik") for g in durum["gonderiler"]]
    for deneme in range(3):
        yeni = yapay_zeka(basliklar)
        if yeni:
            print("Konu Gemini'den geldi.")
            return {**yeni, "id": "yz-" + tarih}
    print("UYARI: Gemini yanıt vermedi, hazır bankadan seçiliyor. GEMINI_API_KEY tanımlı mı?")
    banka = json.load(open("data/icerikler.json", encoding="utf-8"))
    idler = {g["konu"] for g in durum["gonderiler"]}
    kalan = [p for p in banka if p["id"] not in idler and p["title"] not in basliklar]
    if not kalan:
        raise RuntimeError("Gemini çalışmıyor ve banka bitti. GEMINI_API_KEY anahtarını kontrol edin.")
    return random.Random(tarih).choice(kalan)
