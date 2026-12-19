"""Genera los cuadernos de tarea con el error del niño (1080×1920), para los sketches.

Uso: python3 generar_cuadernos.py <ruta a PatrickHand.ttf>
Letra Patrick Hand (Google Fonts, licencia OFL: uso comercial permitido).
"""
import math, pathlib, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = pathlib.Path(__file__).resolve().parent
FUENTE = sys.argv[1]
W, H = 1080, 1920
LAPIZ, ROJO, MESA = (70, 70, 78), (214, 40, 40), (196, 150, 105)


def f(t):
    return ImageFont.truetype(FUENTE, t)


def hoja():
    p = Image.new("RGB", (900, 1250), (252, 252, 247))
    d = ImageDraw.Draw(p)
    for x in range(0, 900, 36):
        d.line((x, 0, x, 1250), fill=(198, 220, 240), width=2)
    for y in range(0, 1250, 36):
        d.line((0, y, 900, y), fill=(198, 220, 240), width=2)
    d.rectangle((0, 0, 40, 1250), fill=(52, 120, 220))
    return p, d


def mano(d, xy, texto, t=110, color=LAPIZ):
    x, y = xy
    for ch in texto:  # leve temblor de mano
        d.text((x, y + random.randint(-4, 4)), ch, font=f(t), fill=color)
        x += d.textlength(ch, font=f(t)) + 2


def circulo(d, caja, color=ROJO, w=9):
    x0, y0, x1, y1 = caja
    for k in range(2):
        d.ellipse((x0 - 6 * k, y0 + 4 * k, x1 + 6 * k, y1 - 2 * k), outline=color, width=w)


def tache(d, x, y, s=70, color=ROJO, w=12):
    d.line((x, y, x + s, y + s), fill=color, width=w)
    d.line((x + s, y, x, y + s), fill=color, width=w)


def montar(p, nombre, angulo=-4):
    fondo = Image.new("RGB", (W, H), MESA)
    dd = ImageDraw.Draw(fondo)
    for i in range(0, H, 28):  # vetas de madera
        dd.line((0, i + random.randint(-6, 6), W, i + random.randint(-6, 6)), fill=(186, 140, 96), width=3)
    sombra = Image.new("RGBA", (p.width + 60, p.height + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rectangle((30, 30, p.width + 30, p.height + 30), fill=(0, 0, 0, 90))
    sombra = sombra.filter(ImageFilter.GaussianBlur(18)).rotate(angulo, expand=True)
    hoja_r = p.convert("RGBA").rotate(angulo, expand=True, resample=Image.BICUBIC)
    x, y = (W - hoja_r.width) // 2, (H - hoja_r.height) // 2 + 120
    fondo.paste(sombra, (x - 10, y + 20), sombra)
    fondo.paste(hoja_r, (x, y), hoja_r)
    # lápiz
    lp = Image.new("RGBA", (520, 40), (0, 0, 0, 0)); dl = ImageDraw.Draw(lp)
    dl.rectangle((0, 4, 430, 36), fill=(250, 200, 40)); dl.polygon([(430, 4), (520, 20), (430, 36)], fill=(240, 210, 170))
    dl.polygon([(495, 15), (520, 20), (495, 25)], fill=(60, 60, 60)); dl.rectangle((0, 4, 40, 36), fill=(240, 130, 150))
    lp = lp.rotate(28, expand=True)
    fondo.paste(lp, (560, 1480), lp)
    fondo.save(AQUI / f"{nombre}.jpg", quality=92)


def vertical(d, arriba, abajo, signo, resp, y0=260):
    t = 150
    x_der = 700
    mano(d, (x_der - d.textlength(arriba, font=f(t)), y0), arriba, t)
    mano(d, (x_der - d.textlength(abajo, font=f(t)), y0 + 170), abajo, t)
    mano(d, (x_der - d.textlength(abajo, font=f(t)) - 110, y0 + 170), signo, t)
    d.line((230, y0 + 360, 730, y0 + 360), fill=LAPIZ, width=8)
    mano(d, (x_der - d.textlength(resp, font=f(t)), y0 + 390), resp, t)
    w = d.textlength(resp, font=f(t))
    circulo(d, (x_der - w - 40, y0 + 390, x_der + 40, y0 + 580))
    tache(d, x_der + 70, y0 + 430)


random.seed(7)
# D01 · 700 − 569 = 269
p, d = hoja(); mano(d, (90, 70), "Tarea · Restas", 90); vertical(d, "700", "569", "−", "269"); montar(p, "cuaderno_D01")
# D03 · 23 + 19 = 312
p, d = hoja(); mano(d, (90, 70), "Tarea · Sumas", 90); vertical(d, "23", "19", "+", "312"); montar(p, "cuaderno_D03", 3)
# D05 · ¿Qué es más grande? 1/8 o 1/4
p, d = hoja(); mano(d, (90, 70), "¿Cuál es más grande?", 90)
mano(d, (180, 330), "1/8", 200); mano(d, (560, 330), "1/4", 200)
circulo(d, (140, 320, 470, 560), color=LAPIZ, w=7); tache(d, 400, 600, 90)
mano(d, (120, 700), "porque 8 es más", 100); montar(p, "cuaderno_D05", -2)
# D07 · Tarea con varias cuentas mal
p, d = hoja(); mano(d, (90, 70), "Tarea de matemáticas", 90)
for i, (op, r) in enumerate([("52 − 17 =", "45"), ("7 × 8 =", "54"), ("23 × 4 =", "812")]):
    y = 260 + i * 260
    mano(d, (110, y), op, 130); mano(d, (600, y), r, 130); tache(d, 790, y + 30, 70)
mano(d, (110, 1060), "Firma del papá: ______", 70); montar(p, "cuaderno_D07", 2)
# D09 · 612 ÷ 6 = 12
p, d = hoja(); mano(d, (90, 70), "Tarea · Divisiones", 90)
mano(d, (150, 380), "612 ÷ 6 =", 170); mano(d, (300, 640), "12", 220)
circulo(d, (240, 630, 560, 900)); tache(d, 620, 700, 90); montar(p, "cuaderno_D09", -3)
# D11 · "cuatrocientos cinco" → 4005
p, d = hoja(); mano(d, (90, 70), "Dictado de números", 90)
mano(d, (90, 300), "cuatrocientos cinco:", 88); mano(d, (240, 520), "4005", 230)
circulo(d, (190, 510, 720, 800)); tache(d, 760, 580, 90); montar(p, "cuaderno_D11", 4)
# D13 · Rectángulo 3 × 5, Área = 16
p, d = hoja(); mano(d, (90, 70), "Área del rectángulo", 90)
d.rectangle((150, 300, 630, 588), outline=LAPIZ, width=8)
mano(d, (330, 600), "5 cm", 90); mano(d, (650, 390), "3 cm", 90)
mano(d, (110, 820), "Área = ", 170); x16 = 110 + d.textlength("Área = ", font=f(170)) + 14
mano(d, (x16, 820), "16", 170); circulo(d, (x16 - 35, 825, x16 + d.textlength("16", font=f(170)) + 35, 1015)); tache(d, x16 + 185, 880, 60)
montar(p, "cuaderno_D13", -4)
print("ok")
