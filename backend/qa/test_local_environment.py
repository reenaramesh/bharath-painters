"""Settings loader regression tests using only temporary synthetic .env files."""
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class LocalEnvironmentTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.settings_file = self.root / "backend" / "config" / "settings.py"
        self.settings_file.parent.mkdir(parents=True)
        source = Path(__file__).resolve().parents[1] / "config" / "settings.py"
        self.settings_file.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        self.env_file = self.settings_file.parent.parent / ".env"
        self.env_file.write_text(
            "EMAIL_PROVIDER=BREVO\nBREVO_CONTROLLED_TEST_ENABLED=true\nBREVO_API_KEY=synthetic-file-key\n",
            encoding="utf-8-sig",
        )

    def resolve(self, **overrides):
        environment = {"DJANGO_SECRET_KEY": "synthetic-settings-test-key-not-production", **overrides}
        with patch.dict(os.environ, environment, clear=True):
            return runpy.run_path(str(self.settings_file))

    def test_local_startup_reads_exact_backend_file_even_from_another_directory(self):
        before = Path.cwd()
        try:
            os.chdir(self.root)
            resolved = self.resolve()
        finally:
            os.chdir(before)
        self.assertEqual(resolved["EMAIL_PROVIDER"], "BREVO")
        self.assertTrue(resolved["BREVO_CONTROLLED_TEST_ENABLED"])
        self.assertEqual(resolved["BREVO_API_KEY"], "synthetic-file-key")

    def test_operating_system_values_win_including_false_and_empty_values(self):
        resolved = self.resolve(EMAIL_PROVIDER="DJANGO", BREVO_CONTROLLED_TEST_ENABLED="false", BREVO_API_KEY="")
        self.assertEqual(resolved["EMAIL_PROVIDER"], "DJANGO")
        self.assertFalse(resolved["BREVO_CONTROLLED_TEST_ENABLED"])
        self.assertEqual(resolved["BREVO_API_KEY"], "")

    def test_render_skips_local_file_entirely(self):
        resolved = self.resolve(RENDER="true", DJANGO_DEBUG="false")
        self.assertEqual(resolved["EMAIL_PROVIDER"], "AUTO")
        self.assertFalse(resolved["BREVO_CONTROLLED_TEST_ENABLED"])
        self.assertEqual(resolved["BREVO_API_KEY"], "")

    def test_explicit_production_mode_skips_local_file(self):
        resolved = self.resolve(DJANGO_DEBUG="false")
        self.assertEqual(resolved["EMAIL_PROVIDER"], "AUTO")
        self.assertEqual(resolved["BREVO_API_KEY"], "")

    def test_missing_local_file_preserves_development_defaults(self):
        self.env_file.rename(self.env_file.with_suffix(".fixture-disabled"))
        resolved = self.resolve()
        self.assertEqual(resolved["EMAIL_PROVIDER"], "DJANGO")
        self.assertEqual(resolved["BREVO_API_KEY"], "")

    def test_test_runner_can_explicitly_disable_dotenv_loading(self):
        resolved = self.resolve(PYTHON_DOTENV_DISABLED="1")
        self.assertEqual(resolved["EMAIL_PROVIDER"], "DJANGO")
        self.assertEqual(resolved["BREVO_API_KEY"], "")


if __name__ == "__main__":
    unittest.main()
