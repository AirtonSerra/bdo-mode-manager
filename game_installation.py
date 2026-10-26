"""Apply DXVK and remove its known components from configured BDO folders."""

import json
import os
from pathlib import Path
import subprocess
import tempfile

COMPONENTS = ("dxvk.conf", "d3d11.dll", "dxgi.dll")
GAME_PROCESSES = {"blackdesert.exe", "blackdesert.bin", "blackdesert64.exe",
                  "blackdesert64.bin", "blackdesert32.exe", "blackdesert32.bin"}


class CleanupError(RuntimeError):
    pass


def atomic_write(path, data):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix=".bdmm-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def safe_bin64(path):
    path = Path(os.path.abspath(path))
    if path.name.casefold() != "bin64":
        raise CleanupError("A pasta configurada não é a bin64 do jogo.")
    return path


def apply_profile(bin64, config, dll_dir):
    """Keep existing DLLs; roll back this operation if a copy fails."""
    folder = safe_bin64(bin64)
    sources = {"dxvk.conf": Path(config)}
    for name in COMPONENTS[1:]:
        source = Path(dll_dir) / name
        if not source.is_file():
            raise CleanupError("Os componentes estão incompletos. Reinstale o gerenciador.")
        if not (folder / name).exists():
            sources[name] = source
    changes = []
    for name, source in sources.items():
        target = folder / name
        before = target.read_bytes() if target.exists() else None
        changes.append((target, before, source.read_bytes()))
    written = []
    try:
        for target, before, payload in changes:
            atomic_write(target, payload)
            written.append((target, before))
    except Exception:
        for target, before in reversed(written):
            if before is None:
                target.unlink(missing_ok=True)
            else:
                atomic_write(target, before)
        raise
    return len(changes)


def remove_dxvk(bin64):
    """Presence-based removal explicitly requested, including legacy installations."""
    folder = safe_bin64(bin64)
    removed = 0
    if not folder.exists():
        return 0
    for name in COMPONENTS:
        target = folder / name
        if os.path.lexists(target):
            if target.is_dir():
                raise CleanupError("Um dos componentes é uma pasta. A limpeza foi interrompida.")
            target.unlink()
            removed += 1
    return removed


def game_is_running():
    import csv
    tasklist = Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"
    result = subprocess.run([str(tasklist), "/FO", "CSV", "/NH"],
                            capture_output=True, text=True, errors="replace", timeout=15,
                            creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    names = {row[0].casefold() for row in csv.reader(result.stdout.splitlines()) if row}
    return bool(names & GAME_PROCESSES)


def user_data_dirs():
    """Discover settings for registered Windows profiles (all-users installation)."""
    import winreg
    paths = {Path(os.environ["LOCALAPPDATA"]) / "BDOModeManager"}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList") as profiles:
        index = 0
        while True:
            try:
                sid = winreg.EnumKey(profiles, index)
            except OSError as error:
                if error.winerror == 259:
                    break
                raise
            index += 1
            with winreg.OpenKey(profiles, sid) as profile:
                value, _ = winreg.QueryValueEx(profile, "ProfileImagePath")
            paths.add(Path(os.path.expandvars(value)) / "AppData" / "Local" / "BDOModeManager")
    return sorted(paths, key=str)


def cleanup_for_uninstall():
    """Exit codes: 0 done, 1 failure, 2 game open; app handles code 3 (app open)."""
    try:
        if game_is_running():
            return 2
        folders = set()
        for data_dir in user_data_dirs():
            config = data_dir / "config.json"
            if not config.exists():
                continue
            doc = json.loads(config.read_text(encoding="utf-8-sig"))
            game = doc.get("pasta_bdo", "")
            if not isinstance(game, str):
                raise CleanupError("A configuração do jogo é inválida.")
            if game:
                folders.add(safe_bin64(Path(game) / "bin64"))
        # Also support settings saved beside older installations of the executable.
        import sys
        app_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
        legacy_config = app_dir / "config.json"
        if legacy_config.is_file():
            game = json.loads(legacy_config.read_text(encoding="utf-8-sig")).get("pasta_bdo", "")
            if not isinstance(game, str):
                raise CleanupError("A configuração antiga do jogo é inválida.")
            if game:
                folders.add(safe_bin64(Path(game) / "bin64"))
        for folder in folders:
            if game_is_running():
                return 2
            remove_dxvk(folder)
        return 0
    except (OSError, ValueError, TypeError, AttributeError, CleanupError, subprocess.SubprocessError):
        return 1