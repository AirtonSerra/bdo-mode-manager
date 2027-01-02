"""Public GitHub release checks and verified installer downloads (no UI)."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from ..dominio.erros import ErroAtualizacao as UpdateError


REPO = "AirtonSerra/bdo-mode-manager"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
MAX_INSTALLER = 300 * 1024 * 1024
TRUSTED_HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
                 "objects.githubusercontent.com", "github-releases.githubusercontent.com"}


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", value):
        raise UpdateError("A versão informada não é válida.")
    return tuple(int(part) for part in value.removeprefix("v").split("."))


def validate_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in TRUSTED_HOSTS
            or parsed.username or parsed.password or parsed.port not in (None, 443)):
        raise UpdateError("O endereço da atualização não é um endereço oficial permitido.")


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_url(url, byte_range=None):
    validate_url(url)
    request = Request(url, headers={"User-Agent": "BDO-Mode-Manager-Updater",
                                   "Accept": "application/vnd.github+json" if url == LATEST_URL
                                   else "application/octet-stream"})
    if byte_range is not None:
        request.add_header("Range", "bytes=%d-%d" % byte_range)
    try:
        return build_opener(SecureRedirect()).open(request, timeout=15)
    except HTTPError as error:
        if error.code in (403, 429):
            raise UpdateError("O GitHub limitou as consultas. Tente novamente mais tarde.") from error
        raise UpdateError("Não foi possível acessar a atualização. Tente novamente mais tarde.") from error
    except (URLError, TimeoutError, OSError) as error:
        raise UpdateError("Não foi possível conectar ao GitHub. Verifique sua conexão e tente novamente.") from error


def read_small(url, limit):
    with open_url(url) as response:
        payload = response.read(limit + 1)
    if len(payload) > limit:
        raise UpdateError("A resposta da atualização é maior que o esperado.")
    return payload


@dataclass(frozen=True)
class Release:
    version: str
    filename: str
    url: str
    checksum_url: str
    size: int
    hot_update: bool = False


@dataclass(frozen=True)
class Download:
    path: Path
    sha256: str
    size: int


def hot_update_names(version):
    """Manifesto e pacote da atualização rápida.

    A 1.4.0 e a 1.4.1 procuram `-files.json` e `-files.bin` e deixam o app sem permissão de leitura
    ao trocar os arquivos. Não publique esses nomes de novo: sem eles, elas usam o instalador.
    """
    return tuple(f"BDO-Mode-Manager-v{version}-quick.{kind}" for kind in ("json", "bin"))


def parse_release(doc, current):
    if not isinstance(doc, dict):
        raise UpdateError("A resposta do GitHub não é válida.")
    if doc.get("draft") or doc.get("prerelease"):
        return None
    tag = doc.get("tag_name", "")
    remote = version_tuple(tag)
    if remote <= version_tuple(current):
        return None
    if not tag.startswith("v"):
        raise UpdateError("A versão publicada não segue o formato esperado.")
    filename = f"BDO-Mode-Manager-{tag}-Setup.exe"
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    assets = doc.get("assets")
    if not isinstance(assets, list):
        raise UpdateError("A atualização ainda não está disponível para download.")
    matches = {}
    for name in (filename, filename + ".sha256"):
        selected = [item for item in assets if isinstance(item, dict) and item.get("name") == name]
        if len(selected) != 1 or selected[0].get("browser_download_url") != base + name:
            raise UpdateError("O instalador oficial ou a verificação de integridade não está disponível.")
        matches[name] = selected[0]
    size = matches[filename].get("size")
    if type(size) is not int or not 0 < size <= MAX_INSTALLER:
        raise UpdateError("O tamanho do instalador não é válido.")
    # Assets opcionais: sem eles, a atualização usa o instalador.
    published = [item.get("browser_download_url") for item in assets if isinstance(item, dict)]
    hot_update = all(published.count(base + name) == 1 for name in hot_update_names(tag[1:]))
    return Release(tag[1:], filename, base + filename, base + filename + ".sha256", size, hot_update)


def check_update(current):
    try:
        doc = json.loads(read_small(LATEST_URL, 2 * 1024 * 1024))
        return parse_release(doc, current)
    except (ValueError, TypeError, UnicodeError) as error:
        raise UpdateError("Não foi possível interpretar os dados da atualização.") from error


def download_update(release, cache_dir, progress=lambda percent: None):
    """Leave only a completely verified installer available for execution."""
    try:
        checksum_text = read_small(release.checksum_url, 4096).decode("utf-8-sig").strip()
        match = re.fullmatch(r"([a-fA-F0-9]{64})[ \t]+\*?" + re.escape(release.filename), checksum_text)
        if not match:
            raise UpdateError("A verificação de integridade publicada não é válida.")
        expected = match.group(1).lower()
        cache = Path(cache_dir) / "updates"
        cache.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="release-", dir=cache))
        part = folder / (release.filename + ".part")
        final = folder / release.filename
        total, previous_percent = 0, -1
        deadline = time.monotonic() + 600
        hasher = hashlib.sha256()
        try:
            with open_url(release.url) as response, part.open("xb") as output:
                while True:
                    if time.monotonic() > deadline:
                        raise UpdateError("O download demorou mais que o esperado. Tente novamente.")
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > release.size or total > MAX_INSTALLER:
                        raise UpdateError("O download não corresponde ao instalador publicado.")
                    output.write(chunk)
                    hasher.update(chunk)
                    percent = total * 100 // release.size
                    if percent != previous_percent:
                        progress(percent)
                        previous_percent = percent
                output.flush()
                os.fsync(output.fileno())
            if total != release.size or hasher.hexdigest() != expected:
                raise UpdateError("O download está incompleto ou falhou na verificação. Tente baixar novamente.")
            part.rename(final)
            return Download(final, expected, total)
        except Exception:
            # Only the unique temporary directory created by this call is removed.
            if folder.resolve().parent == cache.resolve() and not folder.is_symlink():
                shutil.rmtree(folder, ignore_errors=True)
            raise
    except UpdateError:
        raise
    except (OSError, UnicodeError, URLError) as error:
        raise UpdateError("Não foi possível concluir o download. Verifique a conexão e o espaço disponível e tente novamente.") from error


def clean_downloads(cache_dir):
    """Discard installers left by earlier updates; files still in use stay for the next start."""
    cache = Path(cache_dir) / "updates"
    try:
        # A link or junction resolves elsewhere and is never followed.
        root = Path(cache_dir).resolve() / "updates"
        if cache.resolve() != root:
            return
        folders = [item for item in cache.iterdir() if item.name.startswith("release-")
                   and item.is_dir() and item.resolve() == root / item.name]
    except OSError:
        return
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)


def verify_download(download):
    hasher = hashlib.sha256()
    size = 0
    try:
        with download.path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(256 * 1024), b""):
                size += len(chunk)
                hasher.update(chunk)
    except OSError as error:
        raise UpdateError("O instalador baixado não está mais disponível. Baixe novamente.") from error
    if size != download.size or hasher.hexdigest() != download.sha256:
        raise UpdateError("O instalador foi alterado após o download. Baixe novamente.")


def launch_installer(download, install_dir=None):
    import ctypes
    from ctypes import wintypes
    verify_download(download)
    parameters = "/NORESTART"
    if install_dir is not None:
        if '"' in str(install_dir):
            raise UpdateError("A pasta de instalação não é válida.")
        parameters += f' /DIR="{Path(install_dir).resolve()}"'
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                    wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int]
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    result = shell32.ShellExecuteW(None, "open", str(download.path), parameters,
                                  str(download.path.parent), 1)
    if not result or result <= 32:
        raise UpdateError("A instalação não foi iniciada. Autorize a solicitação do Windows para continuar ou tente novamente.")
