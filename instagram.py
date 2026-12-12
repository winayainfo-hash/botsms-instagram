"""Instagram API işlemleri."""
import os, time, requests
TOKEN = os.getenv("IG_TOKEN", "").strip()
FACEBOOK = TOKEN.startswith("EAA")  # "Unified login" anahtarı
IG_USER_ID = "17841471901576492"    # @botsmssanalnumara
HOST = "graph.facebook.com" if FACEBOOK else "graph.instagram.com"
BASE = f"https://{HOST}/" + (os.getenv("IG_API_VERSION") or "v25.0")

def api(method, yol, **params):
    r = requests.request(method, f"{BASE}/{yol}", timeout=60,
                         headers={"Authorization": "Bearer " + TOKEN},
                         **({"params": params} if method == "GET" else {"data": params}))
    if not r.ok:
        raise RuntimeError(f"Instagram {r.status_code}: {r.text[:400]}")
    return r.json()

def hazir_bekle(cid):
    for _ in range(40):
        durum = api("GET", cid, fields="status_code")["status_code"]
        if durum == "FINISHED":
            return
        if durum in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Medya işlenemedi: {durum}")
        time.sleep(15)
    raise RuntimeError("Medya işleme zaman aşımı")

def yayinla(tur, urller, aciklama):
    uid = IG_USER_ID if FACEBOOK else api("GET", "me", fields="user_id")["user_id"]
    if tur == "carousel":
        cocuklar = []
        for u in urller:
            cid = api("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"]
            hazir_bekle(cid); cocuklar.append(cid)
        ana = api("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(cocuklar), caption=aciklama)["id"]
    else:
        ana = api("POST", f"{uid}/media", media_type="REELS", video_url=urller[0], caption=aciklama)["id"]
    hazir_bekle(ana)
    return api("POST", f"{uid}/media_publish", creation_id=ana)["id"]

def metrikler(media_id):
    d = api("GET", f"{media_id}/insights", metric="reach,saved,shares,likes,comments,views")["data"]
    return {m["name"]: m["values"][0]["value"] for m in d}
