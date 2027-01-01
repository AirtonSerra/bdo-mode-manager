"""Idioma de exibição do Windows."""

import ctypes


def idioma_do_windows():
    # Os 10 bits baixos identificam o idioma; os demais, a região (Brasil ou Portugal).
    return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
