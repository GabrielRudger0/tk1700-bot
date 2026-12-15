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


# ---------------------------------------------------------------------------
# Tela de conquistas da nação (marcos concluídos x bloqueados)
# ---------------------------------------------------------------------------
M_MARGEM = 25
M_COLUNAS = 5
M_GAP = 10
M_LARG_Q = (LARGURA - 2 * M_MARGEM - (M_COLUNAS - 1) * M_GAP) // M_COLUNAS
M_ALT_Q = 84
M_ALT_TOPO = 150
M_ALT_SECAO = 40
M_ESPACO_SECAO = 14

OURO = (212, 175, 55)
OURO_ESCURO = (92, 70, 14)
CINZA_Q = (38, 48, 62)
CINZA_BORDA = (62, 74, 92)
CINZA_TEXTO = (128, 142, 160)

COR_CATEGORIA = {
    "Fundação": (230, 126, 34),
    "Construção": (241, 196, 15),
    "Sobrevivência e economia": (46, 204, 113),
    "Guerra e pólvora": (231, 76, 60),
    "Mar e expansão": (52, 152, 219),
    "Território": (155, 89, 182),
}
_COR_EXTRA = (149, 165, 166)


def _secoes(marcos, concluidos):
    """Agrupa os marcos por categoria na ordem do config.
    Devolve [(categoria, [(marco, concluido_em|None), ...]), ...]."""
    ordem, grupos = [], {}
    for m in marcos:
        if m["categoria"] not in grupos:
            grupos[m["categoria"]] = []
            ordem.append(m["categoria"])
        grupos[m["categoria"]].append((m, concluidos.get(m["id"])))
    return [(c, grupos[c]) for c in ordem]


def contar_quadrinhos(marcos, concluidos):
    """(dourados, cinzas) que a imagem vai mostrar."""
    ouro = sum(1 for m in marcos if concluidos.get(m["id"]) is not None)
    return ouro, len(marcos) - ouro


def _quebrar(draw, texto, fnt, largura, max_linhas=2):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = (atual + " " + palavra).strip()
        if atual and draw.textlength(teste, font=fnt) > largura:
            linhas.append(atual)
            atual = palavra
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        linhas[-1] = linhas[-1] + "…"
    return [_cortar(draw, ln, fnt, largura) for ln in linhas] or [""]


def desenhar_marcos(nome_nacao, concluidos, marcos, faixa, pontos, frac, proximo_txt):
    """PNG com todos os marcos da nação: dourado = concluído (com data), cinza = bloqueado.
    concluidos: {marco_id: timestamp}. Marcos gravados que não existem mais no config são ignorados."""
    secoes = _secoes(marcos, concluidos)
    altura = M_ALT_TOPO
    for _, itens in secoes:
        linhas = -(-len(itens) // M_COLUNAS)
        altura += M_ALT_SECAO + linhas * (M_ALT_Q + M_GAP) + M_ESPACO_SECAO
    altura += 20

    img = Image.new("RGB", (LARGURA, altura), FUNDO)
    d = ImageDraw.Draw(img)

    # cabeçalho
    d.rectangle((0, 0, LARGURA, M_ALT_TOPO - 10), fill=TOPO)
    cor_faixa = hex_rgb(faixa["cor"])
    d.text((M_MARGEM, 14), "TOTALEN KRIEG 1700", font=fonte(15, True), fill=OURO)
    d.text((M_MARGEM, 36), _cortar(d, nome_nacao, fonte(34, True), LARGURA - 2 * M_MARGEM - 240),
           font=fonte(34, True), fill=TEXTO)
    d.text((LARGURA - M_MARGEM, 22), faixa["nome"], font=fonte(26, True), fill=cor_faixa, anchor="ra")
    d.text((LARGURA - M_MARGEM, 56), f"{pontos} pts", font=fonte(22, True), fill=TEXTO, anchor="ra")
    ouro, _ = contar_quadrinhos(marcos, concluidos)
    # barra de progresso
    bx0, bx1, by = M_MARGEM, LARGURA - M_MARGEM, 100
    d.rounded_rectangle((bx0, by, bx1, by + 14), radius=7, fill=BARRA_FUNDO)
    largura_cheia = int((bx1 - bx0) * max(0.0, min(1.0, frac)))
    if largura_cheia >= 14:
        d.rounded_rectangle((bx0, by, bx0 + largura_cheia, by + 14), radius=7, fill=cor_faixa)
    d.text((bx0, by + 20), _cortar(d, proximo_txt, fonte(14), 560), font=fonte(14), fill=TEXTO_SUAVE)
    d.text((bx1, by + 20), f"{ouro} de {len(marcos)} marcos", font=fonte(14, True),
           fill=OURO, anchor="ra")

    # seções
    y = M_ALT_TOPO
    f_cat, f_nome, f_peq = fonte(17, True), fonte(15, True), fonte(13)
    f_pts = fonte(14, True)
    for categoria, itens in secoes:
        cor = COR_CATEGORIA.get(categoria, _COR_EXTRA)
        ganhos = sum(m["pontos"] for m, quando in itens if quando is not None)
        possiveis = sum(m["pontos"] for m, _ in itens)
        feitos = sum(1 for _, quando in itens if quando is not None)
        d.rounded_rectangle((M_MARGEM, y + 4, M_MARGEM + 28, y + 32), radius=6, fill=cor)
        d.text((M_MARGEM + 14, y + 18), categoria[:1].upper(), font=fonte(17, True),
               fill=(20, 20, 20), anchor="mm")
        d.text((M_MARGEM + 40, y + 18), categoria, font=f_cat, fill=TEXTO, anchor="lm")
        d.text((LARGURA - M_MARGEM, y + 18), f"{feitos}/{len(itens)} · {ganhos} de {possiveis} pts",
               font=f_peq, fill=TEXTO_SUAVE, anchor="rm")
        y += M_ALT_SECAO
        for i, (m, quando) in enumerate(itens):
            col, lin = i % M_COLUNAS, i // M_COLUNAS
            x0 = M_MARGEM + col * (M_LARG_Q + M_GAP)
            y0 = y + lin * (M_ALT_Q + M_GAP)
            feito = quando is not None
            fundo = OURO if feito else CINZA_Q
            borda = (245, 214, 110) if feito else CINZA_BORDA
            txt = OURO_ESCURO if feito else CINZA_TEXTO
            titulo = (30, 22, 4) if feito else CINZA_TEXTO
            d.rounded_rectangle((x0, y0, x0 + M_LARG_Q, y0 + M_ALT_Q), radius=10, fill=fundo,
                                outline=borda, width=2)
            d.rectangle((x0 + 10, y0 + 6, x0 + 10 + 22, y0 + 9), fill=cor if not feito else OURO_ESCURO)
            for k, ln in enumerate(_quebrar(d, m["curto"], f_nome, M_LARG_Q - 20)):
                d.text((x0 + 10, y0 + 14 + k * 19), ln, font=f_nome, fill=titulo)
            d.text((x0 + 10, y0 + M_ALT_Q - 12), f"{m['pontos']} pt" + ("" if m["pontos"] == 1 else "s"), font=f_pts, fill=txt, anchor="ls")
            rotulo = datetime.fromtimestamp(quando).strftime("%d/%m/%y") if feito else "bloqueado"
            d.text((x0 + M_LARG_Q - 10, y0 + M_ALT_Q - 12), rotulo, font=f_peq, fill=txt, anchor="rs")
        y += -(-len(itens) // M_COLUNAS) * (M_ALT_Q + M_GAP) + M_ESPACO_SECAO

    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return buf
