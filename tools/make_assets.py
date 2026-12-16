#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): ponte suspensa
recebendo caminhões; o GIF enche o tabuleiro, que cede com a carga."""
from PIL import Image, ImageDraw, ImageFont
import os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460


def fonte(tam, negrito=False):
    nomes = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
             else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in nomes:
        if os.path.exists(n):
            return ImageFont.truetype(n, tam)
    return ImageFont.load_default()


def y_tabuleiro(x, flecha):
    t = (x - 40) / 740
    return 300 + 4 * flecha * t * (1 - t)


def cena(quadro=11):
    # quadro 0..11: caminhões entram e a flecha cresce (67% na demo)
    img = Image.new("RGB", (W, H), (14, 34, 51))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 392, W, H], fill=(18, 58, 82))
    for x in range(0, W, 90):
        d.arc([x, 398, x + 90, 424], 180, 360, fill=(42, 157, 143), width=2)
    d.text((410, 42), "ARA 734 · Testes de Carga", font=fonte(30, True),
           fill=(234, 244, 251), anchor="mm")
    usuarios = 30 + quadro * 27  # até ~327, ponto de saturação da demo
    d.text((410, 76), f"{usuarios} usuários virtuais · satura em 327 · p95 explode, throughput achata",
           font=fonte(15), fill=(157, 185, 204), anchor="mm")
    flecha = quadro / 11 * 52
    cor = (230, 57, 70) if quadro >= 10 else (244, 162, 97) if quadro >= 7 else (42, 157, 143)
    # torres e cabo principal
    for tx in (170, 630):
        d.rectangle([tx, 110, tx + 22, 330], fill=(157, 185, 204))
    cabo = [(40 + i * 10, 150 + 4 * (40 + flecha) * ((i * 10) / 740) * (1 - (i * 10) / 740))
            for i in range(75)]
    d.line(cabo, fill=(234, 244, 251), width=3)
    # pendurais
    for x in range(70, 781, 55):
        t = (x - 40) / 740
        y_cabo = 150 + 4 * (40 + flecha) * t * (1 - t)
        d.line([x, y_cabo, x, y_tabuleiro(x, flecha)], fill=(157, 185, 204), width=1)
    # tabuleiro que cede
    tab = [(40 + i * 10, y_tabuleiro(40 + i * 10, flecha)) for i in range(75)]
    d.line(tab, fill=cor, width=10)
    # caminhões = usuários
    n = 2 + quadro
    for i in range(n):
        x = 70 + i * (660 // max(n, 1))
        y = y_tabuleiro(x + 25, flecha) - 8
        d.rounded_rectangle([x, y - 26, x + 46, y - 4], radius=4, fill=cor)
        d.rounded_rectangle([x + 46, y - 18, x + 62, y - 4], radius=3, fill=(234, 244, 251))
        for cx in (x + 13, x + 50):
            d.ellipse([cx - 7, y - 8, cx + 7, y + 6], fill=(18, 33, 46),
                       outline=(234, 244, 251), width=2)
    d.text((410, 438), "simulação local em 127.0.0.1:7340 — nenhum pacote sai da máquina",
           font=fonte(13), fill=(157, 185, 204), anchor="mm")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(7).save(os.path.join(RAIZ, "assets", "print.png"))  # ~demo: tabuleiro cedendo
    quadros = [cena(q) for q in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=220, loop=0)
    print("print.png e demo.gif gerados")


if __name__ == "__main__":
    main()
