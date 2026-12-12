"""Carousel görselleri (1080x1350) ve Reels videosu (1080x1920) üretir."""
import os, subprocess, time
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

def seslendir(metin, yol):
    """Türkçe seslendirme. Servis yanıt vermezse video sadece müzikle çıkar."""
    for deneme in range(3):
        try:
            import edge_tts
            edge_tts.Communicate(metin, os.getenv("SES") or "tr-TR-EmelNeural").save_sync(str(yol))
            return True
        except Exception as e:
            print("Seslendirme hatası:", type(e).__name__, e)
            time.sleep(5)
    return False

def sure(yol):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(yol)]))

def muzik():
    """Telifsiz fon müziği: kodla üretilen basit bir arpej."""
    n = "mod(floor(t*3),8)"
    nota = f"(eq({n},1)+eq({n},7))*4+(eq({n},2)+eq({n},6))*7+eq({n},3)*12+eq({n},4)*11+eq({n},5)*9"
    f = f"220*pow(2,({nota}-5*eq(mod(floor(t*3/8),4),2)-4*eq(mod(floor(t*3/8),4),1))/12)"
    return f"aevalsrc='0.5*sin(2*PI*{f}*t)*exp(-7*mod(t,1/3))+0.15*sin(2*PI*110*t)':s=48000"

def uret(p, tur, klasor):
    klasor = Path(klasor); klasor.mkdir(parents=True, exist_ok=True)
    h = 1350 if tur == "carousel" else 1920
    yollar = []
    for i, im in enumerate(kartlar(p, h), 1):
        yol = klasor / f"{i}.jpg"; im.save(yol, quality=92); yollar.append(yol)
    if tur == "carousel":
        return [y.name for y in yollar]
    metinler = [p["title"]] + [f"{a.rstrip('.?!')}. {b}" for a, b in p["slides"]]
    metinler += ["Numaran sende kalsın. Detaylar profildeki bağlantıda."]
    parcalar = []
    for i, (gorsel, metin) in enumerate(zip(yollar, metinler), 1):
        ses, parca = klasor / f"ses{i}.mp3", klasor / f"parca{i}.mp4"
        var = seslendir(metin, ses)
        t = sure(ses) + 0.6 if var else 3.0
        girdi = ["-i", str(ses)] if var else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(gorsel),
                        *girdi, "-af", "apad", "-t", f"{t:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(parca)], check=True)
        parcalar.append(parca)
    liste = klasor / "liste.txt"
    liste.write_text("".join(f"file '{x.name}'\n" for x in parcalar))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(liste),
                    "-f", "lavfi", "-i", muzik(), "-filter_complex",
                    "[1:a]volume=0.12,aformat=channel_layouts=stereo[m];"
                    "[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(klasor / "reels.mp4")], check=True)
    return ["reels.mp4"]
