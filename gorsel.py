"""Carousel görselleri (1080x1350) ve Reels videosu (1080x1920) üretir."""
import subprocess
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

def uret(p, tur, klasor):
    klasor = Path(klasor); klasor.mkdir(parents=True, exist_ok=True)
    h = 1350 if tur == "carousel" else 1920
    yollar = []
    for i, im in enumerate(kartlar(p, h), 1):
        yol = klasor / f"{i}.jpg"; im.save(yol, quality=92); yollar.append(yol)
    if tur == "carousel":
        return [y.name for y in yollar]
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for y in yollar:
        cmd += ["-loop", "1", "-framerate", "30", "-t", "3", "-i", str(y)]
    n = len(yollar)
    cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
            "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[v]",
            "-map", "[v]", "-map", f"{n}:a", "-t", str(3 * n), "-c:v", "libx264", "-c:a", "aac",
            "-movflags", "+faststart", str(klasor / "reels.mp4")]
    subprocess.run(cmd, check=True)
    return ["reels.mp4"]
