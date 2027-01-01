import hashlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from bdo_manager.infraestrutura import releases as updater


class UpdateTests(unittest.TestCase):
    def document(self, tag="v1.3.0", size=4):
        filename = f"BDO-Mode-Manager-{tag}-Setup.exe"
        base = f"https://github.com/{updater.REPO}/releases/download/{tag}/"
        return {"tag_name": tag, "draft": False, "prerelease": False,
                "assets": [{"name": name, "browser_download_url": base + name, "size": size}
                           for name in (filename, filename + ".sha256")]}

    def test_versions_are_compared_numerically(self):
        self.assertIsNotNone(updater.parse_release(self.document("v1.10.0"), "1.9.0"))
        self.assertIsNone(updater.parse_release(self.document("v1.9.0"), "1.10.0"))
        self.assertIsNone(updater.parse_release(self.document("v1.3.0"), "1.3.0"))

    def test_only_stable_published_release(self):
        for key in ("draft", "prerelease"):
            doc = self.document()
            doc[key] = True
            self.assertIsNone(updater.parse_release(doc, "1.0.0"))

    def test_missing_checksum_asset_is_rejected(self):
        doc = self.document()
        doc["assets"].pop()
        with self.assertRaises(updater.UpdateError):
            updater.parse_release(doc, "1.2.0")

    def test_unofficial_asset_is_rejected(self):
        doc = self.document()
        doc["assets"][0]["browser_download_url"] = "https://example.com/setup.exe"
        with self.assertRaises(updater.UpdateError):
            updater.parse_release(doc, "1.2.0")

    def test_bad_tag_and_size_are_rejected(self):
        for tag in ("v1.3.0/../bad", "latest", "v1.3.0-rc1"):
            with self.subTest(tag=tag), self.assertRaises(updater.UpdateError):
                updater.parse_release(self.document(tag), "1.2.0")
        for size in (0, -1, True, updater.MAX_INSTALLER + 1):
            with self.subTest(size=size), self.assertRaises(updater.UpdateError):
                updater.parse_release(self.document(size=size), "1.2.0")

    def test_redirect_to_http_or_unknown_host_is_rejected(self):
        handler = updater.SecureRedirect()
        for url in ("http://github.com/file", "https://example.com/file", "https://github.com@evil.example/file"):
            with self.subTest(url=url), self.assertRaises(updater.UpdateError):
                handler.redirect_request(None, None, 302, "", {}, url)

    def download(self, data=b"test", checksum=None, declared_size=4):
        release = updater.parse_release(self.document(size=declared_size), "1.2.0")
        digest = checksum or hashlib.sha256(data).hexdigest()
        checksum_file = f"{digest}  {release.filename}\n".encode()
        with patch.object(updater, "read_small", return_value=checksum_file), \
                patch.object(updater, "open_url", return_value=io.BytesIO(data)):
            return updater.download_update(release, self.cache)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name)

    def test_verified_download_is_saved(self):
        result = self.download()
        self.assertEqual(result.path.read_bytes(), b"test")
        updater.verify_download(result)
        self.assertFalse(list(self.cache.rglob("*.part")))

    def test_old_installers_are_removed_before_checking(self):
        result = self.download()
        other = self.cache / "updates" / "outra-pasta"
        other.mkdir()
        (self.cache / "config.json").write_text("{}")
        updater.clean_downloads(self.cache)
        self.assertFalse(result.path.parent.exists())
        self.assertTrue(other.is_dir())
        self.assertTrue((self.cache / "config.json").is_file())

    def test_installer_in_use_does_not_fail_cleanup(self):
        result = self.download()
        with result.path.open("rb"):
            updater.clean_downloads(self.cache)
            self.assertTrue(result.path.is_file())
        updater.clean_downloads(self.cache / "inexistente")

    def test_cleanup_does_not_follow_links(self):
        target = self.cache / "release-alvo"
        target.mkdir()
        (target / "arquivo.txt").write_text("preservar")
        data = self.cache / "dados"
        (data / "updates").mkdir(parents=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(data / "updates" / "release-link"), str(target)],
                       check=True, capture_output=True)
        updater.clean_downloads(data)
        self.assertTrue((target / "arquivo.txt").is_file())

    def test_bad_hash_does_not_leave_executable_or_part(self):
        with self.assertRaises(updater.UpdateError):
            self.download(checksum="0" * 64)
        self.assertFalse(list(self.cache.rglob("*.exe")))
        self.assertFalse(list(self.cache.rglob("*.part")))

    def test_incomplete_or_oversize_download_is_rejected(self):
        for data in (b"a", b"abcde"):
            with self.subTest(data=data), self.assertRaises(updater.UpdateError):
                self.download(data=data)

    def test_checksum_must_name_exact_installer(self):
        release = updater.parse_release(self.document(), "1.2.0")
        with patch.object(updater, "read_small", return_value=("0" * 64 + "  other.exe").encode()), \
                self.assertRaises(updater.UpdateError):
            updater.download_update(release, self.cache)

    def test_changed_download_cannot_be_launched(self):
        result = self.download()
        result.path.write_bytes(b"tampered")
        with patch("ctypes.WinDLL") as library, self.assertRaises(updater.UpdateError):
            updater.launch_installer(result)
        library.assert_not_called()

    def test_cancelled_windows_prompt_returns_error(self):
        result = self.download()
        shell = Mock()
        shell.ShellExecuteW.return_value = 5
        with patch("ctypes.WinDLL", return_value=shell), self.assertRaises(updater.UpdateError):
            updater.launch_installer(result)

    def test_installer_keeps_interactive_mode_and_install_directory(self):
        result = self.download()
        shell = Mock()
        shell.ShellExecuteW.return_value = 33
        with patch("ctypes.WinDLL", return_value=shell):
            updater.launch_installer(result, self.cache / "Installed App")
        args = shell.ShellExecuteW.call_args.args
        self.assertIn('/DIR="', args[3])
        self.assertNotIn("SILENT", args[3])
        self.assertIn("/NORESTART", args[3])


if __name__ == "__main__":
    unittest.main()
