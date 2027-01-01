import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bdo_manager.infraestrutura import componentes_jogo as managed


class GameInstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bin64 = self.root / "jogo" / "bin64"
        self.bin64.mkdir(parents=True)
        self.dlls = self.root / "dlls"
        self.dlls.mkdir()
        for name in managed.COMPONENTS[1:]:
            (self.dlls / name).write_bytes(name.encode())
        self.config = self.root / "perfil.conf"
        self.config.write_bytes(b"perfil aplicado")
        self.data = self.root / "dados"
        self.data.mkdir()
        (self.data / "config.json").write_text(json.dumps({"pasta_bdo": str(self.bin64.parent)}))
        # A limpeza também lê o config.json ao lado do app, que no checkout aponta para o jogo real.
        self.app = self.root / "app"
        self.app.mkdir()
        isolado = patch.object(managed, "PASTA_APP", str(self.app))
        isolado.start()
        self.addCleanup(isolado.stop)

    def apply(self):
        return managed.apply_profile(self.bin64, self.config, self.dlls)

    def uninstall(self):
        with patch.object(managed, "game_is_running", return_value=False), \
                patch.object(managed, "user_data_dirs", return_value=[self.data]):
            return managed.cleanup_for_uninstall()

    def test_remove_by_presence_even_without_tracking(self):
        for name in managed.COMPONENTS:
            (self.bin64 / name).write_bytes(b"instalacao antiga")
        self.assertEqual(self.uninstall(), 0)
        for name in managed.COMPONENTS:
            self.assertFalse((self.bin64 / name).exists())

    def test_keep_other_game_files(self):
        self.apply()
        (self.bin64 / "outro.dll").write_bytes(b"terceiro")
        (self.bin64 / "BlackDesert64.exe").write_bytes(b"jogo")
        self.assertEqual(self.uninstall(), 0)
        self.assertEqual((self.bin64 / "outro.dll").read_bytes(), b"terceiro")
        self.assertEqual((self.bin64 / "BlackDesert64.exe").read_bytes(), b"jogo")

    def test_missing_components_and_repeat_cleanup(self):
        (self.bin64 / "dxgi.dll").write_bytes(b"dll")
        self.assertEqual(managed.remove_dxvk(self.bin64), 1)
        self.assertEqual(managed.remove_dxvk(self.bin64), 0)

    def test_missing_game_is_not_recreated(self):
        self.bin64.rmdir()
        self.assertEqual(self.uninstall(), 0)
        self.assertFalse(self.bin64.exists())

    def test_game_running_blocks_cleanup(self):
        self.apply()
        with patch.object(managed, "game_is_running", return_value=True):
            self.assertEqual(managed.cleanup_for_uninstall(), 2)
        self.assertTrue((self.bin64 / "dxvk.conf").exists())

    def test_permission_failure_is_not_success(self):
        self.apply()
        with patch.object(managed, "remove_dxvk", side_effect=PermissionError("negado")):
            self.assertEqual(self.uninstall(), 1)
        self.assertTrue((self.bin64 / "dxvk.conf").exists())

    def test_invalid_settings_are_not_silently_ignored(self):
        (self.data / "config.json").write_text("invalido")
        self.assertEqual(self.uninstall(), 1)

    def test_component_directory_is_not_recursively_removed(self):
        (self.bin64 / "dxvk.conf").mkdir()
        with self.assertRaises(managed.CleanupError):
            managed.remove_dxvk(self.bin64)
        self.assertTrue((self.bin64 / "dxvk.conf").is_dir())

    def test_apply_preserves_existing_dll(self):
        (self.bin64 / "d3d11.dll").write_bytes(b"preexistente")
        self.apply()
        self.assertEqual((self.bin64 / "d3d11.dll").read_bytes(), b"preexistente")

    def test_failed_application_restores_config_and_new_dlls(self):
        (self.bin64 / "dxvk.conf").write_bytes(b"anterior")
        original_write = managed.atomic_write

        def fail(path, data):
            if Path(path).name == "dxgi.dll":
                raise PermissionError("bloqueado")
            return original_write(path, data)

        with patch.object(managed, "atomic_write", side_effect=fail):
            with self.assertRaises(PermissionError):
                self.apply()
        self.assertEqual((self.bin64 / "dxvk.conf").read_bytes(), b"anterior")
        self.assertFalse((self.bin64 / "d3d11.dll").exists())


if __name__ == "__main__":
    unittest.main()
