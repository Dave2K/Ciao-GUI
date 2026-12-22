"""Test iniziali del caricamento e della validazione di update-environment."""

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

    def test_accetta_configurazione_valida(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "-path", str(FIXTURE)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Configurazione update-environment valida", result.stdout)
        self.assertIn(f"File JSON: {FIXTURE}", result.stdout)

    def test_rifiuta_path_senza_valore(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "-path"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("argument -path: expected one argument", result.stderr)

    def test_rifiuta_piattaforma_non_ancora_supportata(self) -> None:
        config = self.fixture_config()
        config["platform"] = "windows"
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("soltanto linux", result.stderr)

    def test_rifiuta_target_mancante(self) -> None:
        config = self.fixture_config()
        del config["targets"]["web"]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("target mancanti", result.stderr)

    def test_rifiuta_modulo_senza_enabled_booleano(self) -> None:
        config = self.fixture_config()
        del config["targets"]["desktop"]["modules"]["rust"]["enabled"]
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("enabled", result.stderr)

    def test_rifiuta_politica_versione_sconosciuta(self) -> None:
        config = self.fixture_config()
        config["targets"]["desktop"]["modules"]["rust"]["version_policy"] = "minimum"
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("exact, latest, range", result.stderr)

    def test_exact_richiede_required_version(self) -> None:
        config = self.fixture_config()
        config["targets"]["desktop"]["modules"]["rust"]["version_policy"] = "exact"
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("required_version", result.stderr)

    def test_range_richiede_entrambi_gli_estremi(self) -> None:
        config = self.fixture_config()
        module = config["targets"]["android"]["modules"]["gradle"]
        module.pop("max_version")
        result = self.run_config(config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("entrambi min_version e max_version", result.stderr)


if __name__ == "__main__":
    unittest.main()
