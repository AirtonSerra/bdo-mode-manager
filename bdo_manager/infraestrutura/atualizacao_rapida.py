"""Atualização rápida: baixa só os arquivos que mudaram e troca os do app instalado (sem UI).

A release publica, além do instalador, um manifesto JSON e um pacote com todos os arquivos
comprimidos em sequência. O app compara o manifesto com a instalação e pede ao servidor
apenas os trechos do pacote que faltam. A troca roda em um processo elevado, que baixa
de novo o manifesto oficial e só aceita arquivos que correspondam a ele.
"""

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
import winreg
import zlib

from . import permissoes, releases
from ..dominio.erros import ErroAtualizacao as UpdateError, PrecisaInstalador as NeedsInstaller


FORMAT = 1
MAX_MANIFEST = 2 * 1024 * 1024
MAX_TOTAL = 300 * 1024 * 1024
MAX_GAP = 64 * 1024
LIST_NAME = "arquivos-instalados.txt"
EXE_NAME = "BDO Mode Manager.exe"
# Mudanças nestes textos exigem novo aceite, que só o instalador apresenta.
TERMS = ("AVISO-DE-USO.txt", "LICENSE")
APPLY_OPTION = "--apply-update"
TEMP_PREFIX = "atualizacao-"
UNINSTALL_KEY = (r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
                 r"\{63B39355-DF23-493A-A42B-C757AA533DC0}_is1")
OK, FAILED, CANCELLED = 0, 1, 1223


@dataclass(frozen=True)
class Entry:
    path: str
    sha256: str
    size: int
    offset: int
    packed: int


@dataclass(frozen=True)
class Manifest:
    version: str
    package_size: int
    files: tuple


@dataclass(frozen=True)
class Staged:
    version: str
    folder: Path


def asset_url(version, name):
    return f"https://github.com/{releases.REPO}/releases/download/v{version}/{name}"


def safe_path(value):
    """Só caminhos relativos simples, que não possam sair da pasta nem tocar no desinstalador."""
    if (not isinstance(value, str) or not 0 < len(value) <= 200
            or not re.fullmatch(r"[A-Za-z0-9_+\-. /()@]+", value)):
        return False
    parts = value.split("/")
    reserved = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)
    if any(not part or part in (".", "..") or part != part.strip() or part.endswith(".")
           or reserved.fullmatch(part) for part in parts):
        return False
    first = parts[0].casefold()
    return not (first == "config.json" or first.startswith(("unins", TEMP_PREFIX)))


# ------------------------------------------------------------------ publicação

def build_package(source, version, output):
    """Gera o manifesto e o pacote a partir da pasta exata que será instalada."""
    source, output = Path(source), Path(output)
    releases.version_tuple(version)
    names = sorted(item.relative_to(source).as_posix() for item in source.rglob("*") if item.is_file())
    bad = [name for name in names if not safe_path(name)]
    if bad:
        raise ValueError(f"Nomes não aceitos na atualização rápida: {bad}")
    manifest_name, package_name = releases.hot_update_names(version)
    files, offset = [], 0
    with (output / package_name).open("wb") as package:
        for name in names:
            content = (source / name).read_bytes()
            packed = zlib.compress(content, 9)
            package.write(packed)
            files.append({"path": name, "sha256": hashlib.sha256(content).hexdigest(),
                          "size": len(content), "offset": offset, "packed": len(packed)})
            offset += len(packed)
    (output / manifest_name).write_text(json.dumps(
        {"format": FORMAT, "version": version, "package_size": offset, "files": files},
        indent=0), encoding="utf-8")
    return output / manifest_name, output / package_name


# -------------------------------------------------------------------- manifesto

def parse_manifest(payload, version):
    try:
        doc = json.loads(payload)
    except (ValueError, UnicodeError) as error:
        raise NeedsInstaller("Os dados da atualização rápida não são válidos.") from error
    if not isinstance(doc, dict) or doc.get("format") != FORMAT or doc.get("version") != version:
        raise NeedsInstaller("Esta versão precisa do instalador completo.")
    items, size = doc.get("files"), doc.get("package_size")
    if not isinstance(items, list) or not items or type(size) is not int or not 0 < size <= MAX_TOTAL:
        raise NeedsInstaller("Os dados da atualização rápida não são válidos.")
    files, seen, position, total = [], set(), 0, 0
    for item in items:
        if not isinstance(item, dict):
            raise NeedsInstaller("Os dados da atualização rápida não são válidos.")
        entry = Entry(*(item.get(key) for key in ("path", "sha256", "size", "offset", "packed")))
        if (not safe_path(entry.path) or entry.path.casefold() in seen
                or not isinstance(entry.sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", entry.sha256)
                or any(type(value) is not int or value < 0
                       for value in (entry.size, entry.offset, entry.packed))
                or entry.offset != position or entry.packed == 0):
            raise NeedsInstaller("Os dados da atualização rápida não são válidos.")
        seen.add(entry.path.casefold())
        position += entry.packed
        total += entry.size
        files.append(entry)
    required = {name.casefold() for name in (EXE_NAME, "VERSION", LIST_NAME, *TERMS)}
    if position != size or total > MAX_TOTAL or not required <= seen:
        raise NeedsInstaller("Os dados da atualização rápida não são válidos.")
    return Manifest(version, size, tuple(files))


def fetch_manifest(version):
    releases.version_tuple(version)
    return parse_manifest(releases.read_small(asset_url(version, releases.hot_update_names(version)[0]),
                                                MAX_MANIFEST), version)


def file_matches(path, entry):
    try:
        if path.stat().st_size != entry.size:
            return False
        hasher = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(256 * 1024), b""):
                hasher.update(chunk)
        return hasher.hexdigest() == entry.sha256
    except OSError:
        return False


def changed_files(manifest, install_dir):
    install_dir = Path(install_dir)
    changed = [entry for entry in manifest.files if not file_matches(install_dir / entry.path, entry)]
    # A tradução do aviso para um idioma novo não muda os termos já aceitos.
    if any(entry.path in TERMS or (entry.path.startswith("AVISO-DE-USO.")
                                   and (install_dir / entry.path).exists()) for entry in changed):
        raise NeedsInstaller("Os termos de uso mudaram e precisam de um novo aceite.")
    return changed


def obsolete_files(manifest, install_dir):
    """Arquivos da versão instalada que a nova não tem mais, segundo a lista da instalação."""
    try:
        names = (Path(install_dir) / LIST_NAME).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        raise NeedsInstaller("Esta instalação precisa do instalador completo.") from error
    current = {entry.path.casefold() for entry in manifest.files}
    return [name for name in names if safe_path(name) and name.casefold() not in current]


# --------------------------------------------------------------------- download

def group_ranges(entries):
    """Junta trechos próximos para fazer poucas consultas ao servidor."""
    groups = []
    for entry in sorted(entries, key=lambda item: item.offset):
        if groups and entry.offset - (groups[-1][-1].offset + groups[-1][-1].packed) <= MAX_GAP:
            groups[-1].append(entry)
        else:
            groups.append([entry])
    return groups


def read_exact(stream, size, on_read):
    parts, missing = [], size
    while missing:
        chunk = stream.read(min(missing, 256 * 1024))
        if not chunk:
            raise UpdateError("O download está incompleto. Tente novamente.")
        parts.append(chunk)
        missing -= len(chunk)
        on_read(len(chunk))
    return b"".join(parts)


def unpack(content, entry):
    decoder = zlib.decompressobj()
    try:
        data = decoder.decompress(content, entry.size + 1)
    except zlib.error as error:
        raise UpdateError("O download falhou na verificação. Tente novamente.") from error
    if (len(data) != entry.size or not decoder.eof or decoder.unused_data
            or hashlib.sha256(data).hexdigest() != entry.sha256):
        raise UpdateError("O download falhou na verificação. Tente novamente.")
    return data


def download_changes(version, install_dir, cache_dir, progress=lambda percent: None):
    """Deixa em uma pasta temporária apenas os arquivos novos, já verificados."""
    manifest = fetch_manifest(version)
    obsolete_files(manifest, install_dir)  # Recusa cedo instalações sem a lista de arquivos.
    groups = group_ranges(changed_files(manifest, install_dir))
    spans = [(group[0].offset, group[-1].offset + group[-1].packed) for group in groups]
    total, done, last = sum(end - start for start, end in spans), 0, -1
    url = asset_url(version, releases.hot_update_names(version)[1])
    deadline = time.monotonic() + 600

    def on_read(size):
        nonlocal done, last
        if time.monotonic() > deadline:
            raise UpdateError("O download demorou mais que o esperado. Tente novamente.")
        done += size
        percent = done * 100 // total
        if percent != last:
            progress(percent)
            last = percent

    folder = None
    try:
        cache = Path(cache_dir) / "updates"
        cache.mkdir(parents=True, exist_ok=True)
        # O prefixo release- faz clean_downloads descartar sobras na próxima abertura.
        folder = Path(tempfile.mkdtemp(prefix="release-", dir=cache))
        for group, (start, end) in zip(groups, spans):
            with releases.open_url(url, (start, end - 1)) as response:
                if (response.status != 206 or response.headers.get("Content-Range")
                        != f"bytes {start}-{end - 1}/{manifest.package_size}"):
                    raise NeedsInstaller("O servidor não ofereceu a atualização rápida.")
                position = start
                for entry in group:
                    read_exact(response, entry.offset - position, on_read)
                    data = unpack(read_exact(response, entry.packed, on_read), entry)
                    position = entry.offset + entry.packed
                    target = folder / entry.path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
        return Staged(version, folder)
    except BaseException as error:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if isinstance(error, OSError):
            raise UpdateError("Não foi possível concluir o download. Verifique a conexão e o espaço "
                              "disponível e tente novamente.") from error
        raise


# ---------------------------------------------------------------- troca (elevada)

def swap_files(install_dir, manifest, staged, rename=os.replace):
    """Troca os arquivos por renomeação, que o Windows aceita com o app em execução.

    Tudo é copiado e conferido antes, em uma pasta da própria instalação, que só um
    administrador altera. Qualquer falha devolve os arquivos anteriores.
    """
    install_dir, staged = Path(install_dir).resolve(strict=True), Path(staged)
    changed = changed_files(manifest, install_dir)
    obsolete = obsolete_files(manifest, install_dir)
    # O executável e VERSION por último: até lá o app antigo continua íntegro.
    changed.sort(key=lambda entry: (entry.path == EXE_NAME, entry.path == "VERSION"))
    work = permissoes.criar_pasta(install_dir, TEMP_PREFIX)
    moved, placed = [], []
    try:
        for entry in changed:
            fresh = work / "novo" / entry.path
            fresh.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(staged / entry.path, fresh)
            if not file_matches(fresh, entry):
                raise UpdateError("Um arquivo da atualização foi alterado após o download.")
        # Sem as permissões da pasta, o app aberto por um usuário comum não leria os arquivos novos.
        if not permissoes.iguais_as_da_pasta([work / "novo" / entry.path for entry in changed], install_dir):
            raise UpdateError("Os arquivos da atualização ficariam sem as permissões da pasta do aplicativo.")
        for name in [entry.path for entry in changed] + obsolete:
            target = install_dir / name
            if target.parent.resolve() != install_dir.joinpath(*name.split("/")[:-1]):
                raise UpdateError("A pasta do aplicativo contém um atalho não esperado.")
        for entry in changed:
            target, backup = install_dir / entry.path, work / "anterior" / entry.path
            if target.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                rename(target, backup)
                moved.append((backup, target))
            target.parent.mkdir(parents=True, exist_ok=True)
            rename(work / "novo" / entry.path, target)
            placed.append(target)
        for name in obsolete:
            target, backup = install_dir / name, work / "anterior" / name
            if target.is_file():
                backup.parent.mkdir(parents=True, exist_ok=True)
                rename(target, backup)
                moved.append((backup, target))
    except BaseException as error:
        restored = True
        for target in reversed(placed):
            try:
                rename(target, work / "novo" / target.relative_to(install_dir))
            except OSError:
                restored = False
        for backup, target in reversed(moved):
            try:
                rename(backup, target)
            except OSError:
                restored = False
        if restored:
            shutil.rmtree(work, ignore_errors=True)
        if isinstance(error, OSError):
            raise UpdateError("Não foi possível trocar os arquivos do aplicativo.") from error
        raise
    for name in obsolete:
        parent = (install_dir / name).parent
        while parent != install_dir:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    discard(work)


def discard(work):
    """Apaga os arquivos antigos; os ainda em uso saem na próxima inicialização do Windows."""
    shutil.rmtree(work, ignore_errors=True)
    if not work.exists():
        return
    move = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
    move.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    move.restype = wintypes.BOOL
    for item in sorted(work.rglob("*"), key=lambda path: len(path.parts), reverse=True):
        move(str(item), None, 4)  # MOVEFILE_DELAY_UNTIL_REBOOT
    move(str(work), None, 4)


def register_version(install_dir, version):
    """Mantém a versão exibida em Aplicativos do Windows, só para esta instalação."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, 0,
                            winreg.KEY_READ | winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as key:
            location = winreg.QueryValueEx(key, "InstallLocation")[0]
            if Path(location).resolve() == Path(install_dir).resolve():
                winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
    except OSError:
        pass  # O número no painel do Windows não impede o uso do app.


def apply_from_arguments(arguments, install_dir, current):
    """Processo elevado. Não confia em quem o chamou: o manifesto vem da release oficial."""
    try:
        position = arguments.index(APPLY_OPTION)
        version, staged = arguments[position + 1], arguments[position + 2]
        if releases.version_tuple(version) <= releases.version_tuple(current):
            return FAILED
        swap_files(install_dir, fetch_manifest(version), staged)
        register_version(install_dir, version)
        return OK
    except Exception:
        return FAILED


def apply_from_installed_app(arguments):
    """Só o executável instalado troca arquivos, e sempre na própria pasta."""
    if not getattr(sys, "frozen", False):
        return FAILED
    install_dir = Path(sys.executable).resolve().parent
    try:
        current = (install_dir / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return FAILED
    return apply_from_arguments(arguments, install_dir, current)


# ------------------------------------------------------------ lado do app comum

class ShellExecuteInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
                ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
                ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]


def run_elevated(executable, parameters):
    """Abre o pedido de autorização do Windows e devolve o código de saída do processo."""
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
    shell32.ShellExecuteExW.restype = wintypes.BOOL
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    info = ShellExecuteInfo(fMask=0x40 | 0x100, lpVerb="runas", lpFile=str(executable),
                            lpParameters=parameters, lpDirectory=str(Path(executable).parent), nShow=0)
    info.cbSize = ctypes.sizeof(info)
    if not shell32.ShellExecuteExW(ctypes.byref(info)) or not info.hProcess:
        return CANCELLED if ctypes.get_last_error() == CANCELLED else FAILED
    try:
        kernel32.WaitForSingleObject(info.hProcess, 0xFFFFFFFF)
        code = wintypes.DWORD(FAILED)
        kernel32.GetExitCodeProcess(info.hProcess, ctypes.byref(code))
        return code.value
    finally:
        kernel32.CloseHandle(info.hProcess)


def apply_staged(staged, executable=None, run=run_elevated):
    if '"' in str(staged.folder):
        raise UpdateError("A pasta temporária da atualização não é válida.")
    code = run(executable or sys.executable,
               f'{APPLY_OPTION} {staged.version} "{staged.folder}"')
    if code == CANCELLED:
        raise UpdateError("A atualização foi cancelada na autorização do Windows. Nada foi alterado.")
    if code != OK:
        raise NeedsInstaller("Não foi possível trocar os arquivos do aplicativo.")
