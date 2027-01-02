import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bdo_manager.infraestrutura import atualizacao_rapida as hot
from bdo_manager.infraestrutura import permissoes, releases

BASE = {hot.EXE_NAME: b"exe 1", "VERSION": b"1.0.0", "LICENSE": b"MIT", "AVISO-DE-USO.txt": b"aviso",
        "python312.dll": b"runtime" * 9000, "assets/a.png": b"imagem", "game_modes/Batata/dxvk.conf": b"x = 1"}


class Response(io.BytesIO):
    def __init__(self, content, status, headers):
        super().__init__(content)
        self.status, self.headers = status, headers


class HotUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.app, self.cache = self.root / "app", self.root / "cache"
        self.app.mkdir()
        # A pasta temporária nasce privada; a instalação real pode ser lida por todos os usuários.
        subprocess.run(["icacls", str(self.app), "/grant", "*S-1-5-32-545:(OI)(CI)RX"],
                       capture_output=True, check=True)
        self.write(self.app, BASE)
        new = dict(BASE, **{hot.EXE_NAME: b"exe 2", "VERSION": b"1.1.0", "novo/tema.txt": b"novo"})
        del new["assets/a.png"]
        self.requests = []
        self.publish(new)
        patcher = patch.object(releases, "open_url", self.open_url)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, folder, files):
        files = dict(files, **{hot.LIST_NAME: "\n".join([*files, hot.LIST_NAME]).encode()})
        for name, content in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(content)

    def publish(self, files):
        folder = self.root / f"fonte{len(list(self.root.iterdir()))}"
        self.write(folder, files)
        manifest, package = hot.build_package(folder, "1.1.0", self.root)
        self.manifest, self.package = manifest.read_bytes(), package.read_bytes()

    def open_url(self, url, byte_range=None):
        releases.validate_url(url)
        if byte_range is None:
            return Response(self.manifest, 200, {})
        self.requests.append(byte_range)
        start, end = byte_range
        return Response(self.package[start:end + 1], 206,
                        {"Content-Range": f"bytes {start}-{end}/{len(self.package)}"})

    def tree(self):
        return {item.relative_to(self.app).as_posix(): item.read_bytes()
                for item in self.app.rglob("*") if item.is_file()}

    def stage(self):
        return hot.download_changes("1.1.0", self.app, self.cache)

    def test_downloads_only_changes_and_replaces_them(self):
        percent = []
        staged = hot.download_changes("1.1.0", self.app, self.cache, percent.append)
        names = {item.relative_to(staged.folder).as_posix() for item in staged.folder.rglob("*") if item.is_file()}
        self.assertEqual(names, {hot.EXE_NAME, "VERSION", "novo/tema.txt", hot.LIST_NAME})
        self.assertEqual(percent[-1], 100)
        (self.app / "unins000.exe").write_bytes(b"desinstalador")
        hot.swap_files(self.app, hot.fetch_manifest("1.1.0"), staged.folder)
        files = self.tree()
        self.assertEqual(files[hot.EXE_NAME], b"exe 2")
        self.assertEqual(files["novo/tema.txt"], b"novo")
        self.assertEqual(files["unins000.exe"], b"desinstalador")
        self.assertNotIn("assets/a.png", files)
        self.assertFalse((self.app / "assets").exists())
        self.assertEqual(hot.changed_files(hot.fetch_manifest("1.1.0"), self.app), [])
        self.assertFalse(list(self.app.glob(hot.TEMP_PREFIX + "*")))

    def test_new_files_keep_install_folder_permissions(self):
        """Na 1.4.0, os arquivos trocados só podiam ser lidos por administradores."""
        staged = self.stage()
        expected = permissoes.ler(self.app / "LICENSE")
        self.assertIn(";BU)", expected)
        hot.swap_files(self.app, hot.fetch_manifest("1.1.0"), staged.folder)
        for name in (hot.EXE_NAME, "VERSION", "novo/tema.txt"):
            with self.subTest(name=name):
                self.assertEqual(permissoes.ler(self.app / name), expected)

    def test_private_files_are_rejected_before_any_change(self):
        staged, before = self.stage(), self.tree()

        def private(folder, prefix):
            return Path(tempfile.mkdtemp(prefix=prefix, dir=folder))
        with patch.object(permissoes, "criar_pasta", private), self.assertRaises(releases.UpdateError):
            hot.swap_files(self.app, hot.fetch_manifest("1.1.0"), staged.folder)
        self.assertEqual(self.tree(), before)
        self.assertFalse(list(self.app.glob(hot.TEMP_PREFIX + "*")))

    def test_old_versions_do_not_find_the_quick_update(self):
        for name in releases.hot_update_names("1.5.0"):
            self.assertNotIn("-files.", name)

    def test_any_rename_failure_restores_previous_version(self):
        staged, before = self.stage(), self.tree()
        manifest = hot.fetch_manifest("1.1.0")
        for failing in range(1, 9):
            count = 0

            def rename(source, target):
                nonlocal count
                count += 1
                if count == failing:
                    raise PermissionError("em uso")
                Path(source).replace(target)
            with self.subTest(failing=failing), self.assertRaises(releases.UpdateError):
                hot.swap_files(self.app, manifest, staged.folder, rename)
            self.assertEqual(self.tree(), before)

    def test_staged_file_changed_after_download_is_rejected(self):
        staged, before = self.stage(), self.tree()
        (staged.folder / hot.EXE_NAME).write_bytes(b"malware")
        with self.assertRaises(releases.UpdateError):
            hot.swap_files(self.app, hot.fetch_manifest("1.1.0"), staged.folder)
        self.assertEqual(self.tree(), before)

    def test_corrupt_download_leaves_nothing(self):
        self.package = bytes(len(self.package))
        with self.assertRaises(releases.UpdateError):
            self.stage()
        self.assertEqual(list((self.cache / "updates").iterdir()), [])

    def test_new_terms_or_old_installation_need_installer(self):
        (self.app / hot.LIST_NAME).unlink()
        with self.assertRaises(hot.NeedsInstaller):
            self.stage()
        self.write(self.app, BASE)
        self.publish(dict(BASE, **{"AVISO-DE-USO.txt": b"outro aviso"}))
        with self.assertRaises(hot.NeedsInstaller):
            self.stage()

    def test_notice_in_new_language_keeps_quick_update(self):
        name = "AVISO-DE-USO.xx.txt"
        self.publish(dict(BASE, **{name: b"notice"}))
        self.stage()
        self.write(self.app, {name: b"old notice"})
        with self.assertRaises(hot.NeedsInstaller):
            self.stage()

    def test_server_without_ranges_needs_installer(self):
        original = self.open_url
        with patch.object(releases, "open_url", lambda url, r=None: original(url) if r is None
                          else Response(self.package, 200, {})), self.assertRaises(hot.NeedsInstaller):
            self.stage()

    def test_unsafe_paths_are_rejected(self):
        for name in ("../a", "a/../b", "/a", "C:/a", "a\\b", "unins000.exe", "config.json", "a/", "NUL.txt",
                     "a.", "a ", "atualizacao-x/a", "", None):
            self.assertFalse(hot.safe_path(name), name)
            doc = json.loads(self.manifest)
            doc["files"][0]["path"] = name
            with self.assertRaises(hot.NeedsInstaller):
                hot.parse_manifest(json.dumps(doc), "1.1.0")

    def test_manifest_must_be_consistent(self):
        for key, value in (("format", 2), ("version", "1.2.0"), ("package_size", 5), ("files", [])):
            doc = json.loads(self.manifest)
            doc[key] = value
            with self.subTest(key=key), self.assertRaises(hot.NeedsInstaller):
                hot.parse_manifest(json.dumps(doc), "1.1.0")

    def test_elevated_process_checks_version_and_reports_result(self):
        staged = self.stage()
        arguments = ["app", hot.APPLY_OPTION, "1.1.0", str(staged.folder)]
        with patch.object(hot, "register_version") as register:
            self.assertEqual(hot.apply_from_arguments(arguments, self.app, "1.1.0"), hot.FAILED)
            self.assertEqual(hot.apply_from_arguments(arguments[:3], self.app, "1.0.0"), hot.FAILED)
            register.assert_not_called()
            self.assertEqual(hot.apply_from_arguments(arguments, self.app, "1.0.0"), hot.OK)
            register.assert_called_once_with(self.app, "1.1.0")

    def test_cancelled_authorization_is_reported(self):
        staged = hot.Staged("1.1.0", Path("C:/temp/a b"))
        hot.apply_staged(staged, "app.exe", lambda exe, parameters: self.assertEqual(
            parameters, f'--apply-update 1.1.0 "{staged.folder}"') or hot.OK)
        with self.assertRaisesRegex(releases.UpdateError, "cancelada"):
            hot.apply_staged(staged, "app.exe", lambda *args: hot.CANCELLED)
        with self.assertRaises(hot.NeedsInstaller):
            hot.apply_staged(staged, "app.exe", lambda *args: hot.FAILED)

    def test_release_reports_quick_update_only_with_both_files(self):
        base = f"https://github.com/{releases.REPO}/releases/download/v1.1.0/"
        setup = "BDO-Mode-Manager-v1.1.0-Setup.exe"
        names = [setup, setup + ".sha256", *releases.hot_update_names("1.1.0")]
        assets = [{"name": name, "browser_download_url": base + name, "size": 4} for name in names]
        doc = {"tag_name": "v1.1.0", "assets": assets}
        self.assertTrue(releases.parse_release(doc, "1.0.0").hot_update)
        doc["assets"] = assets[:3]
        self.assertFalse(releases.parse_release(doc, "1.0.0").hot_update)


if __name__ == "__main__":
    unittest.main()
