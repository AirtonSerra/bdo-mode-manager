"""Animação da janela encolhendo até a bandeja e voltando dela.

O Windows só anima a janela em direção à barra de tarefas. Aqui, uma imagem da janela faz o
caminho até o ícone. Somente Win32: roda dentro do procedimento da janela.
"""

import ctypes
from ctypes import wintypes
import time

DURACAO = 0.2
_MENOR = 0.06  # Tamanho final da imagem, em relação à janela.
_RAIO = 8  # Cantos arredondados do Windows 11.
# Camada transparente ao mouse, sem botão na barra de tarefas, sem foco e sempre visível.
_ESTILO_EX = 0x00080000 | 0x00000020 | 0x00000080 | 0x08000000 | 0x00000008


class _Mistura(ctypes.Structure):
    _fields_ = [("operacao", ctypes.c_ubyte), ("opcoes", ctypes.c_ubyte),
                ("opacidade", ctypes.c_ubyte), ("formato", ctypes.c_ubyte)]


class _Imagem:
    """Bitmap de 32 bits com acesso direto aos pixels."""

    def __init__(self, gdi, largura, altura):
        self._gdi, self.largura, self.altura = gdi, largura, altura
        cabecalho = (wintypes.DWORD * 10)(40, largura, 2 ** 32 - altura, 1 | 32 << 16)
        pixels = ctypes.c_void_p()
        self.dc = gdi.CreateCompatibleDC(None)
        self._bitmap = gdi.CreateDIBSection(self.dc, cabecalho, 0, ctypes.byref(pixels), None, 0)
        if not self._bitmap:
            gdi.DeleteDC(self.dc)
            raise OSError("Não foi possível criar a imagem da animação")
        self._anterior = gdi.SelectObject(self.dc, self._bitmap)
        self.pixels = (ctypes.c_ubyte * (largura * altura * 4)).from_address(pixels.value)

    def tornar_opaca(self, raio):
        """O GDI não preenche a opacidade dos pixels; os cantos ficam transparentes."""
        largura, altura, pixels = self.largura, self.altura, self.pixels
        pixels[3::4] = b"\xff" * (largura * altura)
        for y in range(raio):
            for x in range(raio):
                if (raio - x - 0.5) ** 2 + (raio - y - 0.5) ** 2 > raio ** 2:
                    for coluna in (x, largura - 1 - x):
                        for linha in (y, altura - 1 - y):
                            inicio = (linha * largura + coluna) * 4
                            pixels[inicio:inicio + 4] = bytes(4)

    def liberar(self):
        self._gdi.SelectObject(self.dc, self._anterior)
        self._gdi.DeleteObject(self._bitmap)
        self._gdi.DeleteDC(self.dc)


class AnimacaoBandeja:
    def __init__(self):
        self._user32, self._gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        self._dwm = ctypes.WinDLL("dwmapi")
        self._original = self._retangulo = self._camada = None
        ponteiro, inteiro, logico = ctypes.c_void_p, ctypes.c_int, wintypes.BOOL
        for funcao, argumentos, retorno in (
                (self._user32.GetWindowRect, [ponteiro, ponteiro], logico),
                (self._user32.PrintWindow, [ponteiro, ponteiro, wintypes.UINT], logico),
                (self._user32.SystemParametersInfoW,
                 [wintypes.UINT, wintypes.UINT, ponteiro, wintypes.UINT], logico),
                (self._user32.CreateWindowExW,
                 [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                  *[inteiro] * 4, *[ponteiro] * 4], ponteiro),
                (self._user32.DestroyWindow, [ponteiro], logico),
                (self._user32.ShowWindow, [ponteiro, inteiro], logico),
                (self._user32.UpdateLayeredWindow,
                 [ponteiro, ponteiro, ponteiro, ponteiro, ponteiro, ponteiro,
                  wintypes.DWORD, ponteiro, wintypes.DWORD], logico),
                (self._gdi.CreateCompatibleDC, [ponteiro], ponteiro),
                (self._gdi.CreateDIBSection, [ponteiro, ponteiro, wintypes.UINT, ponteiro,
                                              ponteiro, wintypes.DWORD], ponteiro),
                (self._gdi.SelectObject, [ponteiro, ponteiro], ponteiro),
                (self._gdi.DeleteObject, [ponteiro], logico),
                (self._gdi.DeleteDC, [ponteiro], logico),
                (self._gdi.SetStretchBltMode, [ponteiro, inteiro], inteiro),
                (self._gdi.StretchBlt, [ponteiro, *[inteiro] * 4, ponteiro, *[inteiro] * 4,
                                        wintypes.DWORD], logico)):
            funcao.argtypes, funcao.restype = argumentos, retorno

    def _permitida(self):
        """Respeita a opção de efeitos de animação do Windows."""
        ligada = wintypes.BOOL()
        self._user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(ligada), 0)
        return bool(ligada.value)

    def recolher(self, hwnd, destino, esconder):
        """Chama `esconder` com a imagem já no lugar da janela e a leva até `destino` (x, y)."""
        self.encerrar()
        if destino and self._permitida() and self._fotografar(hwnd):
            self._quadro(1, destino)
            esconder()
            self._percorrer(destino, lambda tempo: 1 - tempo ** 2)
            self.encerrar()
        else:
            esconder()

    def expandir(self, origem):
        """A imagem fica no lugar da janela até `encerrar`, para cobrir a primeira pintura."""
        self.encerrar()
        if origem and self._original and self._permitida():
            self._percorrer(origem, lambda tempo: 1 - (1 - tempo) ** 2)

    def encerrar(self):
        if self._camada:
            self._user32.DestroyWindow(self._camada)
            self._camada = None

    def _fotografar(self, hwnd):
        if self._original:
            self._original.liberar()
            self._original = None
        area = wintypes.RECT()
        self._user32.GetWindowRect(hwnd, ctypes.byref(area))
        largura, altura = area.right - area.left, area.bottom - area.top
        if largura <= 0 or altura <= 0:
            return False
        try:
            imagem = _Imagem(self._gdi, largura, altura)
        except OSError:
            return False
        if not self._user32.PrintWindow(hwnd, imagem.dc, 2):  # PW_RENDERFULLCONTENT
            imagem.liberar()
            return False
        self._original, self._retangulo = imagem, area
        return True

    def _percorrer(self, ponto, curva):
        inicio = time.perf_counter()
        while (tempo := (time.perf_counter() - inicio) / DURACAO) < 1:
            self._quadro(curva(tempo), ponto)
            self._dwm.DwmFlush()  # Um quadro por atualização da tela.
        self._quadro(curva(1), ponto)

    def _quadro(self, progresso, ponto):
        """1 é a janela no lugar dela; 0 é a imagem pequena e transparente sobre o ícone."""
        original, area = self._original, self._retangulo
        escala = _MENOR + (1 - _MENOR) * progresso
        largura = max(1, round(original.largura * escala))
        altura = max(1, round(original.altura * escala))
        centro_x = ponto[0] + ((area.left + area.right) / 2 - ponto[0]) * progresso
        centro_y = ponto[1] + ((area.top + area.bottom) / 2 - ponto[1]) * progresso
        try:
            imagem = _Imagem(self._gdi, largura, altura)
        except OSError:
            return
        self._gdi.SetStretchBltMode(imagem.dc, 4)  # HALFTONE: reduz sem serrilhar.
        self._gdi.StretchBlt(imagem.dc, 0, 0, largura, altura, original.dc, 0, 0,
                             original.largura, original.altura, 0x00CC0020)  # SRCCOPY
        self._gdi.GdiFlush()
        imagem.tornar_opaca(min(round(_RAIO * escala), largura // 2, altura // 2))
        nova = not self._camada
        if nova:
            self._camada = self._user32.CreateWindowExW(
                _ESTILO_EX, "Static", None, 0x80000000, 0, 0, 1, 1, None, None, None, None)
        # Some só no fim do caminho, para dar tempo de ver o destino.
        mistura = _Mistura(0, 0, round(255 * min(1, progresso * 2.5)), 1)
        posicao = wintypes.POINT(round(centro_x - largura / 2), round(centro_y - altura / 2))
        self._user32.UpdateLayeredWindow(
            self._camada, None, ctypes.byref(posicao), ctypes.byref(wintypes.SIZE(largura, altura)),
            imagem.dc, ctypes.byref(wintypes.POINT()), 0, ctypes.byref(mistura), 2)
        if nova:
            self._user32.ShowWindow(self._camada, 4)  # SW_SHOWNOACTIVATE
            self._dwm.DwmFlush()
        imagem.liberar()
