"""Фото-визитка: қозғалмайтын фото + баяу зум + мәтін.
Қолдану: python3 make_video.py photo.jpg out.mp4 [voice.m4a]"""
import subprocess, sys
from multiprocessing import get_context
from PIL import Image, ImageDraw, ImageFont
photo, out = sys.argv[1:3]
voice = sys.argv[3] if len(sys.argv) > 3 else None
W, H, FPS, DUR = 1080, 1920, 30, 13
if voice:
    DUR = max(DUR, float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", voice])) + 1)
F = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
font = lambda w, s: ImageFont.truetype(F % w, s)
DARK, GREEN, RED = (24, 32, 44), (20, 125, 65), (190, 30, 45)
S = 2  # фотоны үлкейту: зум тегіс болуы үшін
src = Image.open(photo).convert("RGB")
k = H / src.height
src = src.resize((round(src.width*k*S), H*S), Image.LANCZOS)
X0, CX, CY = 110, 540, 950

def caption(lines):
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    y = 250
    for text, w, size, col in lines:
        f = font(w, size)
        assert d.textlength(text, font=f) < W-140, text
        d.text((W/2, y), text, font=f, fill=col, anchor="ma"); y += round(size*1.32)
    assert y < 700, y
    return im

def plate():
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 1480, 790, 1660), 28, fill=(255, 255, 255, 240))
    d.rounded_rectangle((100, 1512, 110, 1628), 5, fill=GREEN)
    d.text((140, 1506), "Бақтжан", font=font("Bold", 60), fill=DARK)
    d.text((140, 1588), "Дәрігер-стоматолог", font=font("Medium", 38), fill=(85, 95, 108))
    return im

caps = [
 (.4, .22, caption([("Сәлем!", "Bold", 120, DARK), ("Менің есімім Бақтжан", "Medium", 62, DARK)])),
 (.25, .58, caption([("«Али-Баба»", "ExtraBold", 116, RED), ("стоматологиясының", "SemiBold", 66, DARK), ("негізін қалаушымын", "SemiBold", 66, DARK)])),
 (.61, 1.1, caption([("15 жылдық", "ExtraBold", 130, GREEN), ("стажы бар", "SemiBold", 66, DARK), ("дәрігер-стоматологпын", "SemiBold", 66, DARK)])),
]
caps[0] = (.03, .22, caps[0][2])
card = plate()
ease = lambda x: 1-(1-min(max(x, 0), 1))**3

def put(base, layer, a, dy):
    if a > 0:
        m = layer.getchannel("A").point(lambda v: int(v*a))
        base.paste(layer.convert("RGB"), (0, round(dy)), m)

cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
cmd += ["-i", voice, "-af", "apad"] if voice else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-t", str(DUR), "-movflags", "+faststart", out]
n = round(DUR*FPS)

def frame(i):
    t = i/FPS; z = 1+.08*i/n
    fr = src.transform((W, H), Image.AFFINE, (S/z, 0, S*(X0+CX-CX/z), 0, S/z, S*(CY-CY/z)), Image.BICUBIC)
    for a, b, layer in caps:
        e = ease((t-a*DUR)/.6)
        put(fr, layer, e*min(max((b*DUR-t)/.3, 0), 1), 40*(1-e))
    e = ease((t-1.2)/.7); put(fr, card, e, 50*(1-e))
    return fr.tobytes()

p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
with get_context("fork").Pool() as pool:  # кадрлар қатар есептеледі
    for data in pool.imap(frame, range(n), chunksize=4):
        p.stdin.write(data)
p.stdin.close(); sys.exit(p.wait())
