"""Carousel görselleri (1080x1350) ve Reels videosu (1080x1920) üretir."""
import base64, math, os, subprocess
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FONTLAR = ["/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf", "/usr/share/fonts/dejavu/DejaVuSans{}.ttf"]
MOR, KOYU, BEYAZ, ACIK = (99, 102, 241), (15, 23, 42), (255, 255, 255), (203, 213, 225)

def font(boy, kalin=False):
    for f in FONTLAR:
        yol = f.format("-Bold" if kalin else "")
        if Path(yol).exists():
            return ImageFont.truetype(yol, boy)
    raise RuntimeError("DejaVu fontu bulunamadı (fonts-dejavu-core)")

def yaz(d, metin, f, y, renk, gen=880):
    satirlar, s = [], ""
    for k in metin.split():
        aday = (s + " " + k).strip()
        if d.textlength(aday, font=f) > gen and s:
            satirlar.append(s); s = k
        else:
            s = aday
    for satir in satirlar + [s]:
        d.text((540, y), satir, font=f, fill=renk, anchor="ma")
        y += int(f.size * 1.3)
    return y

def kart(baslik, metin, sayfa, h, zemin):
    im = Image.new("RGB", (1080, h), zemin)
    d = ImageDraw.Draw(im)
    ust = h // 2 - 280
    d.text((540, 110 if h == 1350 else 250), "BotSMS", font=font(48, True), fill=BEYAZ, anchor="ma")
    y = yaz(d, baslik, font(80, True), ust, BEYAZ)
    d.rounded_rectangle((440, y + 30, 640, y + 42), 6, fill=BEYAZ if zemin == MOR else MOR)
    yaz(d, metin, font(48), y + 100, BEYAZ if zemin == MOR else ACIK)
    alt = h - (150 if h == 1350 else 380)
    d.text((540, alt), "botsms.com.tr", font=font(44, True), fill=BEYAZ, anchor="ma")
    if sayfa:
        d.text((980, 110 if h == 1350 else 250), sayfa, font=font(36), fill=BEYAZ, anchor="ra")
    return im

def kartlar(p, h):
    liste = [(p["title"], "Kaydır ve öğren" if h == 1350 else "İzle ve öğren", MOR)]
    liste += [(a, b, KOYU) for a, b in p["slides"]]
    liste += [("Numaran sende kalsın", "Detaylar profildeki bağlantıda.", MOR)]
    return [kart(a, b, f"{i}/{len(liste)}" if h == 1350 else "", h, z) for i, (a, b, z) in enumerate(liste, 1)]

FPS, SAHNE = 24, 3.2

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

def katman(metin, f, renk, gen=880, ara=1.3):
    """Metni şeffaf bir katman olarak çizer."""
    tmp = Image.new("RGBA", (1080, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    y = 0
    satirlar, s = [], ""
    for k in metin.split():
        aday = (s + " " + k).strip()
        if d.textlength(aday, font=f) > gen and s:
            satirlar.append(s); s = k
        else:
            s = aday
    for satir in satirlar + [s]:
        d.text((540, y), satir, font=f, fill=renk, anchor="ma")
        y += int(f.size * ara)
    return tmp.crop((0, 0, 1080, y)), y

def yapistir(im, kat, y, alfa):
    if alfa <= 0:
        return
    k = kat.copy()
    if alfa < 1:
        k.putalpha(k.getchannel("A").point(lambda v: int(v * alfa)))
    im.paste(k, (0, int(y)), k)

def sahne_kareleri(baslik, metin, zemin, no, toplam, sure=SAHNE):
    """Bir sahnenin tüm karelerini üretir (PIL görüntüleri)."""
    t_kat, th = katman(baslik, font(84, True), BEYAZ)
    m_kat, mh = katman(metin, font(50), BEYAZ if zemin == MOR else ACIK)
    logo, _ = katman("BotSMS", font(52, True), BEYAZ)
    url, _ = katman("botsms.com.tr", font(46, True), BEYAZ)
    ust = 1920 // 2 - 300
    n = int(sure * FPS)
    for i in range(n):
        t = i / FPS
        im = Image.new("RGB", (1080, 1920), zemin)
        d = ImageDraw.Draw(im)
        # arka planda süzülen daireler
        acik = tuple(min(255, c + 22) for c in zemin)
        for k in range(4):
            yy = (1920 - ((t * 60 + k * 520) % 2200)) - 150
            xx = 150 + k * 260 + (40 if k % 2 else -40) * ease(t / sure)
            d.ellipse((xx - 110, yy - 110, xx + 110, yy + 110), fill=acik)
        # ilerleme çubuğu
        d.rounded_rectangle((90, 130, 990, 142), 6, fill=acik)
        dolu = 90 + 900 * ((no + min(t / sure, 1)) / toplam)
        d.rounded_rectangle((90, 130, int(dolu), 142), 6, fill=BEYAZ)
        yapistir(im, logo, 190, ease(t / 0.4))
        # başlık aşağıdan kayarak girer
        a1 = ease((t - 0.1) / 0.5)
        yapistir(im, t_kat, ust + (1 - a1) * 90, a1)
        # çizgi genişler
        w = 300 * ease((t - 0.5) / 0.5)
        d.rounded_rectangle((540 - w / 2, ust + th + 40, 540 + w / 2, ust + th + 52), 6,
                            fill=BEYAZ if zemin == MOR else MOR)
        # açıklama
        a2 = ease((t - 0.8) / 0.5)
        yapistir(im, m_kat, ust + th + 120 + (1 - a2) * 60, a2)
        # alt yazı hafif nabız atar
        yapistir(im, url, 1500 + 6 * math.sin(t * 4), ease((t - 0.3) / 0.4))
        # çıkışta kararma
        if t > sure - 0.25:
            im = Image.blend(im, Image.new("RGB", (1080, 1920), KOYU), (t - (sure - 0.25)) / 0.25 * 0.6)
        yield im

def seslendir(metin, yol):
    """Google Cloud Text-to-Speech ile Türkçe seslendirme. Başarısızsa False döner."""
    key = os.getenv("GOOGLE_TTS_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        return False
    sesler = [os.getenv("SES") or "tr-TR-Chirp3-HD-Aoede", "tr-TR-Wavenet-A"]
    for ses in sesler:
        try:
            r = requests.post("https://texttospeech.googleapis.com/v1/text:synthesize",
                              headers={"x-goog-api-key": key}, timeout=60,
                              json={"input": {"text": metin},
                                    "voice": {"languageCode": "tr-TR", "name": ses},
                                    "audioConfig": {"audioEncoding": "MP3"}})
            r.raise_for_status()
            Path(yol).write_bytes(base64.b64decode(r.json()["audioContent"]))
            return True
        except Exception as e:
            print("Google TTS hatası:", ses, type(e).__name__, str(getattr(e, "response", None) and e.response.text)[:200])
    return False

def sure_oku(yol):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(yol)]))

def reels_video(p, yol):
    yol = Path(yol); k = yol.parent
    sahneler = [(p["title"], "İzle ve öğren", MOR)] + [(a, b, KOYU) for a, b in p["slides"]]
    sahneler += [("Numaran sende kalsın", "Detaylar profildeki bağlantıda.", MOR)]
    metinler = [p["title"]] + [f"{a.rstrip('.?!')}. {b}" for a, b in p["slides"]]
    metinler += ["Numaran sende kalsın. Detaylar profildeki bağlantıda."]
    n = len(sahneler)
    sesler, sureler = [], []
    for i, m in enumerate(metinler):
        mp3 = k / f"ses{i}.mp3"
        if seslendir(m, mp3):
            sesler.append(mp3); sureler.append(max(SAHNE, sure_oku(mp3) + 0.9))
        else:
            sesler.append(None); sureler.append(SAHNE)
    toplam = sum(sureler)
    sessiz = k / "sessiz.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-preset", "veryfast", "-crf", "23", str(sessiz)], stdin=subprocess.PIPE)
    for no, ((a, b, z), s) in enumerate(zip(sahneler, sureler)):
        for im in sahne_kareleri(a, b, z, no, n, s):
            pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("Video üretilemedi")
    # ses: her sahne 0.35 sn gecikmeyle başlar, sahne süresine tamamlanır
    girdi, filtre, etiket = [], [], []
    for i, (ses, s) in enumerate(zip(sesler, sureler)):
        if ses:
            girdi += ["-i", str(ses)]
            filtre.append(f"[{len(etiket)}:a]adelay=350|350,apad,atrim=0:{s:.2f},aformat=sample_rates=48000:channel_layouts=stereo[v{i}]")
        else:
            girdi += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            filtre.append(f"[{len(etiket)}:a]atrim=0:{s:.2f},aformat=sample_rates=48000:channel_layouts=stereo[v{i}]")
        etiket.append(f"[v{i}]")
    var = any(sesler)
    muz = 0.12 if var else 0.45
    filtre.append("".join(etiket) + f"concat=n={n}:v=0:a=1[ses]")
    filtre.append(f"[{n + 1}:a]volume={muz},afade=t=in:d=0.5,afade=t=out:st={toplam - 1.2:.2f}:d=1.2,"
                  f"aformat=channel_layouts=stereo[mz]")
    filtre.append("[ses][mz]amix=inputs=2:duration=first:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *girdi, "-i", str(sessiz), "-f", "lavfi", "-i", muzik(),
                    "-filter_complex", ";".join(filtre).replace(f"[{n + 1}:a]", f"[{n + 1}:a]"),
                    "-map", f"{n}:v", "-map", "[a]", "-t", f"{toplam:.2f}", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-movflags", "+faststart", str(yol)], check=True)
    for f in list(k.glob("ses*.mp3")) + [sessiz]:
        f.unlink(missing_ok=True)

def muzik():
    """Telifsiz fon müziği: kodla üretilen basit bir arpej."""
    n = "mod(floor(t*3),8)"
    nota = f"(eq({n},1)+eq({n},7))*4+(eq({n},2)+eq({n},6))*7+eq({n},3)*12+eq({n},4)*11+eq({n},5)*9"
    f = f"220*pow(2,({nota}-5*eq(mod(floor(t*3/8),4),2)-4*eq(mod(floor(t*3/8),4),1))/12)"
    return f"aevalsrc='0.5*sin(2*PI*{f}*t)*exp(-7*mod(t,1/3))+0.15*sin(2*PI*110*t)':s=48000"

def uret(p, tur, klasor):
    klasor = Path(klasor); klasor.mkdir(parents=True, exist_ok=True)
    if tur == "reels":
        reels_video(p, klasor / "reels.mp4")
        return ["reels.mp4"]
    yollar = []
    for i, im in enumerate(kartlar(p, 1350), 1):
        yol = klasor / f"{i}.jpg"; im.save(yol, quality=92); yollar.append(yol)
    return [y.name for y in yollar]
