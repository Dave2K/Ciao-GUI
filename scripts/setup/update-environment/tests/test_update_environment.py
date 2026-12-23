"""Test del caricamento e della validazione del modello update-environment."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "update-environment.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "params.test.json"


class UpdateEnvironmentConfigTests(unittest.TestCase):
    def run_config(self, config: dict) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            params = Path(directory) / "params.json"
            params.write_text(json.dumps(config), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), "-path", str(params)],
                capture_output=True, text=True, check=False,
            )

    def fixture_config(self) -> dict:
        return json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_accetta_configurazione_con_ordine_automatico(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "-path", str(FIXTURE)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Configurazione update-environment valida", result.stdout)
        self.assertIn("Ordine linux: common, desktop, web, android", result.stdout)

    def test_accetta_ordine_esplicito(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = [
            "common", "android", "desktop", "web"
        ]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("common, android, desktop, web", result.stdout)

    def test_rifiuta_gruppo_non_riconosciuto(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = [
            "common", "desktop", "web", "android", "mobile"
        ]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Gruppi non riconosciuti", result.stderr)

    def test_rifiuta_gruppo_non_elencato_nell_ordine_esplicito(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = ["common", "desktop"]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Gruppi non inclusi", result.stderr)

    def test_rifiuta_common_non_primo(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = [
            "desktop", "common", "web", "android"
        ]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("'common' deve essere il primo", result.stderr)

    def test_rifiuta_orders_non_lista(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = "common"
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("'targets.orders' deve essere un elenco", result.stderr)

    def test_rifiuta_ordine_con_duplicati(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["orders"] = [
            "common", "desktop", "desktop", "web", "android"
        ]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("gruppi duplicati", result.stderr)

    def test_rifiuta_piattaforma_sconosciuta(self) -> None:
        config = self.fixture_config()
        config["platform"]["freebsd"] = config["platform"].pop("linux")
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Piattaforme non riconosciute", result.stderr)

    def test_rifiuta_modulo_non_riconosciuto_in_modules_orders(self) -> None:
        config = self.fixture_config()
        config["platform"]["linux"]["targets"]["common"]["modules"]["orders"] = ["missing"]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Moduli non riconosciuti", result.stderr)

    def test_rifiuta_path_senza_valore(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "-path"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("argument -path: expected one argument", result.stderr)


if __name__ == "__main__":
    unittest.main()
