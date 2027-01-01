"""Formas suavizadas geradas em PPM, que o Canvas do Tk não oferece."""

import math
import tkinter as tk

from .paletas import rgb

# Traços em um quadrado de lado 1. Como texto, o Windows desenha estes símbolos serrilhados.
SIMBOLOS = {
    "certo": (((0.10, 0.54), (0.38, 0.82)), ((0.38, 0.82), (0.90, 0.20))),
    "erro": (((0.16, 0.16), (0.84, 0.84)), ((0.84, 0.16), (0.16, 0.84))),
}


def retangulo_ppm(largura, altura, raio, preenchimento, borda, fundo, espessura=1):
    """Retângulo arredondado com bordas suavizadas, que o Canvas do Tk não oferece."""
    raio = min(raio, largura // 2, altura // 2)
    fundo, borda, preenchimento = rgb(fundo), rgb(borda), rgb(preenchimento)

    def pixel(x, y):
        # x e y são distâncias até as bordas mais próximas: os quatro cantos são simétricos.
        x, y = x + 0.5, y + 0.5
        fora = (math.hypot(raio - x, raio - y) - raio if x < raio and y < raio else -min(x, y))
        externa = max(0.0, min(1.0, 0.5 - fora))
        interna = max(0.0, min(1.0, 0.5 - fora - espessura))
        return bytes(round((f * (1 - externa) + b * externa) * (1 - interna) + p * interna)
                     for f, b, p in zip(fundo, borda, preenchimento))

    canto = min(raio + espessura + 1, largura // 2)

    def linha(y):
        esquerda = [pixel(x, y) for x in range(canto)]
        return (b"".join(esquerda) + pixel(largura // 2, y) * (largura - 2 * canto)
                + b"".join(reversed(esquerda)))

    faixa = min(raio + espessura + 1, altura // 2)
    bordas = [linha(y) for y in range(faixa)]
    meio = linha(altura // 2) * (altura - 2 * faixa)
    return (b"P6 %d %d 255\n" % (largura, altura) + b"".join(bordas) + meio
            + b"".join(reversed(bordas)))


def aba_ppm(largura, altura, ativa, preenchimento, borda, linha, fundo, espessura=1):
    """Retângulo com apenas os cantos de cima arredondados; a inativa é mais baixa."""
    recuo = 0 if ativa else 5
    corpo = retangulo_ppm(largura, altura - recuo + 20, 9, preenchimento, borda, fundo, espessura)
    passo = largura * 3
    corpo = corpo[len(corpo) - passo * (altura - recuo + 20):]
    pixels = bytes(rgb(fundo)) * (largura * recuo) + corpo[:passo * (altura - recuo)]
    if not ativa:
        pixels = pixels[:-passo] + bytes(rgb(linha)) * largura
    return b"P6 %d %d 255\n" % (largura, altura) + pixels


def interruptor_ppm(ligado, trilho, fundo, largura=42, altura=24):
    cabecalho = b"P6 %d %d 255\n" % (largura, altura)
    pixels = bytearray(retangulo_ppm(largura, altura, altura // 2, trilho, trilho, fundo)[len(cabecalho):])
    centro_x = largura - altura / 2 if ligado else altura / 2
    for y in range(altura):
        for x in range(largura):
            fora = math.hypot(x + 0.5 - centro_x, y + 0.5 - altura / 2) - (altura / 2 - 4)
            cobertura = max(0.0, min(1.0, 0.5 - fora))
            if cobertura:
                i = (y * largura + x) * 3
                pixels[i:i + 3] = bytes(round(a * (1 - cobertura) + b * cobertura)
                                        for a, b in zip(pixels[i:i + 3], rgb(fundo)))
    return cabecalho + bytes(pixels)


def _distancia(x, y, traco):
    (ax, ay), (bx, by) = traco
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def com_simbolo(dados, largura, nome, tamanho, x0, y0, cor, espessura=2.0):
    """Desenha um símbolo suavizado, com pontas redondas, sobre uma imagem PPM desta largura."""
    pixels, cor = bytearray(dados), rgb(cor)
    inicio = dados.index(b" 255\n") + 5
    tracos = [[(a * tamanho, b * tamanho) for a, b in traco] for traco in SIMBOLOS[nome]]
    for y in range(tamanho):
        for x in range(tamanho):
            fora = min(_distancia(x + 0.5, y + 0.5, traco) for traco in tracos) - espessura / 2
            cobertura = max(0.0, min(1.0, 0.5 - fora))
            if cobertura:
                i = inicio + ((y0 + y) * largura + x0 + x) * 3
                pixels[i:i + 3] = bytes(round(a * (1 - cobertura) + b * cobertura)
                                        for a, b in zip(pixels[i:i + 3], cor))
    return bytes(pixels)


def imagem_simbolo(pai, nome, tamanho, cor, fundo, espaco=0):
    """Símbolo isolado; `espaco` é a folga à direita, antes do texto."""
    largura = tamanho + espaco
    liso = b"P6 %d %d 255\n" % (largura, tamanho) + bytes(rgb(fundo)) * (largura * tamanho)
    return tk.PhotoImage(master=pai, format="ppm",
                         data=com_simbolo(liso, largura, nome, tamanho, 0, 0, cor))


def imagem_arredondada(pai, *args, **kwargs):
    return tk.PhotoImage(master=pai, data=retangulo_ppm(*args, **kwargs), format="ppm")
