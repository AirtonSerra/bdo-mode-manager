"""Tema de aplicativos escolhido no Windows."""

import winreg


def windows_usa_tema_escuro():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as chave:
            return winreg.QueryValueEx(chave, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False
