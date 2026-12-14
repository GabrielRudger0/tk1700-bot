"""Cartão de ranking em imagem (Pillow). Sem emoji: níveis são desenhados com cores."""
import io
import os
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont, ImageOps

POR_PAGINA = 5
LARGURA = 920
ALT_TOPO = 100
ALT_LINHA = 120
FOLGA = 8
ALT_RODAPE = 44

FUNDO = (13, 24, 41)
TOPO = (7, 14, 26)
PAINEL = (24, 72, 112)
PAINEL_ALT = (20, 62, 98)
TEXTO = (255, 255, 255)
TEXTO_SUAVE = (190, 214, 235)
BARRA_FUNDO = (10, 30, 52)
MEDALHA = {1: (255, 204, 64), 2: (205, 212, 220), 3: (205, 127, 50)}

_FONTES_NEGRITO = [
    "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
]
_FONTES_NORMAL = [
    "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf",
]


def fonte(tamanho, negrito=False):
    for caminho in (_FONTES_NEGRITO if negrito else _FONTES_NORMAL):
        if os.path.isfile(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default(tamanho)


def hex_rgb(cor):
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


def total_paginas(qtd):
    return max(1, -(-qtd // POR_PAGINA))


def _cortar(draw, texto, fnt, largura_max):
    if draw.textlength(texto, font=fnt) <= largura_max:
        return texto
    while texto and draw.textlength(texto + "…", font=fnt) > largura_max:
        texto = texto[:-1]
    return texto + "…"


def _emblema(linha, tam):
    caminho = linha.get("emblema")
    if caminho and os.path.isfile(caminho):
        try:
            img = Image.open(caminho).convert("RGBA")
            return ImageOps.fit(img, (tam, tam), Image.LANCZOS)
        except Exception:
            pass
    cor = hex_rgb(linha["cor"])
    base = tuple(int(c * 0.55) for c in cor)
    img = Image.new("RGBA", (tam, tam), base + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle((6, 6, tam - 7, tam - 7), outline=cor, width=3)
    letra = (linha["nome"].strip()[:1] or "?").upper()
    f = fonte(int(tam * 0.55), True)
    box = d.textbbox((0, 0), letra, font=f)
    d.text(((tam - (box[2] - box[0])) / 2 - box[0], (tam - (box[3] - box[1])) / 2 - box[1]),
           letra, font=f, fill=cor)
    return img


def desenhar_ranking(linhas, pagina, titulo="Ranking das Nações"):
    """linhas: lista (já ordenada) de dicts com pos, nome, nivel, cor, pontos, frac, proximo, emblema.

    Devolve (BytesIO PNG, total_de_paginas).
    """
    paginas = total_paginas(len(linhas))
    pagina = max(0, min(pagina, paginas - 1))
    fatia = linhas[pagina * POR_PAGINA:(pagina + 1) * POR_PAGINA]
    alt = ALT_TOPO + max(1, len(fatia)) * (ALT_LINHA + FOLGA) + ALT_RODAPE
    img = Image.new("RGB", (LARGURA, alt), FUNDO)
    d = ImageDraw.Draw(img)

    # topo
    d.rectangle((0, 0, LARGURA, ALT_TOPO), fill=TOPO)
    d.rectangle((0, ALT_TOPO - 4, LARGURA, ALT_TOPO), fill=(212, 175, 55))
    d.text((32, 16), "TOTALEN KRIEG 1700", font=fonte(34, True), fill=(212, 175, 55))
    d.text((32, 58), titulo, font=fonte(22), fill=TEXTO_SUAVE)

    if not fatia:
        d.text((32, ALT_TOPO + 40), "Nenhuma nação cadastrada ainda.", font=fonte(24), fill=TEXTO_SUAVE)

    f_pos, f_nome = fonte(46, True), fonte(30, True)
    f_info, f_peq = fonte(21), fonte(17)
    y = ALT_TOPO + FOLGA + 4
    for i, ln in enumerate(fatia):
        painel = PAINEL if i % 2 == 0 else PAINEL_ALT
        d.rectangle((0, y, LARGURA, y + ALT_LINHA - 1), fill=painel)
        img.paste(_emblema(ln, ALT_LINHA), (0, y))
        cor = hex_rgb(ln["cor"])
        # posição
        cor_pos = MEDALHA.get(ln["pos"], TEXTO)
        d.text((ALT_LINHA + 22, y + 24), f"#{ln['pos']}", font=f_pos, fill=cor_pos)
        x0 = ALT_LINHA + 130
        # nome
        d.text((x0, y + 10), _cortar(d, ln["nome"], f_nome, LARGURA - x0 - 28), font=f_nome, fill=TEXTO)
        # nível (bolinha colorida + texto)
        d.ellipse((x0, y + 56, x0 + 16, y + 72), fill=cor)
        d.text((x0 + 24, y + 50), f"{ln['nivel']}  ·  {ln['pontos']} pts", font=f_info, fill=TEXTO_SUAVE)
        # barra
        bx1, bx2, by = x0, LARGURA - 28, y + 86
        d.rounded_rectangle((bx1, by, bx2, by + 16), radius=8, fill=BARRA_FUNDO)
        cheio = int((bx2 - bx1) * max(0.0, min(1.0, ln["frac"])))
        if cheio >= 12:
            d.rounded_rectangle((bx1, by, bx1 + cheio, by + 16), radius=8, fill=cor)
        elif cheio > 0:
            d.rectangle((bx1, by + 2, bx1 + cheio, by + 14), fill=cor)
        rot = ln["proximo"]
        w = d.textlength(rot, font=f_peq)
        d.text((bx2 - w, y + 62), rot, font=f_peq, fill=TEXTO_SUAVE)
        y += ALT_LINHA + FOLGA

    rodape = f"Página {pagina + 1}/{paginas}   ·   atualizado em {datetime.now():%d/%m às %H:%M}"
    w = d.textlength(rodape, font=f_peq)
    d.text(((LARGURA - w) / 2, alt - ALT_RODAPE + 12), rodape, font=f_peq, fill=TEXTO_SUAVE)

    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return buf, paginas
