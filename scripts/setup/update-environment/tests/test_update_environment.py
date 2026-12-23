"""Test CLI, selezione e validazione del modello update-environment."""
from __future__ import annotations
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "update-environment.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "params.test.json"
PARAMS_EXAMPLE = Path(__file__).resolve().parents[1] / "params.example.json"

class UpdateEnvironmentTests(unittest.TestCase):
    def run_config(self, config: dict, *arguments: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            params = Path(directory) / "params.json"; params.write_text(json.dumps(config), encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), "--platform", "linux", "--target", "desktop", "-path", str(params), *arguments], capture_output=True, text=True, check=False)
    def fixture_config(self) -> dict:
        return json.loads(FIXTURE.read_text(encoding="utf-8"))
    def run_example(self, *targets: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--platform",
                "linux",
                "--target",
                *targets,
                "-path",
                str(PARAMS_EXAMPLE),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_linux_target_selection(self, target: str, expected: list[str]) -> None:
        result = self.run_example(target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        selected = [
            line.strip()
            for line in result.stdout.splitlines()
            if line.startswith("- ")
        ]
        self.assertEqual(selected, expected)
        self.assertEqual(selected.count("- common/apt"), 1)
        self.assertIn(
            "Modalità di sola visualizzazione: nessuna installazione o modifica è stata eseguita.",
            result.stdout,
        )

    def test_accetta_configurazione_con_ordine_automatico(self):
        r=self.run_config(self.fixture_config()); self.assertEqual(r.returncode,0,r.stderr); self.assertIn("Piattaforma: linux",r.stdout); self.assertIn("Target: desktop",r.stdout); self.assertIn("- common/apt",r.stdout)
    def test_accetta_ordine_esplicito(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]=["common","android","desktop","web"]; self.assertEqual(self.run_config(c).returncode,0)
    def test_rifiuta_gruppo_non_riconosciuto(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]=["common","desktop","web","android","mobile"]; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("Gruppi non riconosciuti",r.stderr)
    def test_rifiuta_gruppo_non_elencato_nell_ordine_esplicito(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]=["common","desktop"]; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("Gruppi non inclusi",r.stderr)
    def test_rifiuta_common_non_primo(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]=["desktop","common","web","android"]; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("'common' deve essere il primo",r.stderr)
    def test_rifiuta_orders_non_lista(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]="common"; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("'targets.orders' deve essere un elenco",r.stderr)
    def test_rifiuta_ordine_con_duplicati(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["orders"]=["common","desktop","desktop","web","android"]; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("gruppi duplicati",r.stderr)
    def test_rifiuta_piattaforma_sconosciuta(self):
        c=self.fixture_config(); c["platform"]["freebsd"]=c["platform"].pop("linux"); r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("Piattaforme non riconosciute",r.stderr)
    def test_rifiuta_modulo_non_riconosciuto_in_modules_orders(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["common"]["modules"]["orders"]=["missing"]; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("Moduli non riconosciuti",r.stderr)
    def test_rifiuta_enabled_modulo_non_booleano(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["common"]["modules"]["apt"]["enabled"]="yes"; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("deve essere true oppure false",r.stderr)
    def test_seleziona_common_e_target_richiesto(self):
        c=self.fixture_config(); d=c["platform"]["linux"]["targets"]["desktop"]; d["modules"]["orders"]=["compiler"]; d["modules"]["compiler"]={"enabled":True,"version":"1"}; r=self.run_config(c); self.assertEqual(r.returncode,0,r.stderr); self.assertIn("- common/apt",r.stdout); self.assertIn("- desktop/compiler",r.stdout)
    def test_salta_target_disabilitato(self):
        r=self.run_config(self.fixture_config(),"--target","web"); self.assertEqual(r.returncode,0,r.stderr); self.assertIn("Target web disabilitato",r.stdout); self.assertNotIn("Moduli abilitati",r.stdout)
    def test_salta_target_disabilitato_e_non_seleziona_common(self):
        result = self.run_config(self.fixture_config(), "--target", "web")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Target web disabilitato", result.stdout)
        self.assertIn("nessun aggiornamento selezionato", result.stdout)
        self.assertNotIn("Moduli abilitati", result.stdout)

    def test_salta_piattaforma_disabilitata(self):
        c=self.fixture_config(); c["platform"]["linux"]["enabled"]=False; r=self.run_config(c); self.assertEqual(r.returncode,0,r.stderr); self.assertIn("Piattaforma linux disabilitata",r.stdout)
    def test_salta_modulo_disabilitato(self):
        c=self.fixture_config(); c["platform"]["linux"]["targets"]["common"]["modules"]["apt"]["enabled"]=False; r=self.run_config(c); self.assertEqual(r.returncode,0,r.stderr); self.assertNotIn("common/apt",r.stdout)
    def test_filtra_componenti_annidati_disabilitati(self):
        c=self.fixture_config(); m=c["platform"]["linux"]["targets"]["common"]["modules"]; m["orders"].append("executables"); m["executables"]={"rust":{"enabled":False,"update":{"command":"rustup self update"}},"vscode":{"enabled":True,"update":{"command":"code --version"}}}; r=self.run_config(c); self.assertEqual(r.returncode,0,r.stderr); self.assertIn("code --version",r.stdout); self.assertNotIn("rustup self update",r.stdout)
    def test_rifiuta_enabled_annidato_non_booleano(self):
        c=self.fixture_config(); m=c["platform"]["linux"]["targets"]["common"]["modules"]; m["orders"].append("executables"); m["executables"]={"rust":{"enabled":"false"}}; r=self.run_config(c); self.assertEqual(r.returncode,2); self.assertIn("deve essere true oppure false",r.stderr)
    def test_silent_non_stampa_output_ordinario(self):
        r=self.run_config(self.fixture_config(),"--silent"); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(r.stdout,""); self.assertEqual(r.stderr,"")
    def test_silent_mantiene_gli_errori(self):
        r=self.run_config(self.fixture_config(),"--target","missing","--silent"); self.assertEqual(r.returncode,2); self.assertEqual(r.stdout,""); self.assertIn("Target non riconosciuto",r.stderr)
    def test_rifiuta_target_non_riconosciuto(self):
        r=self.run_config(self.fixture_config(),"--target","missing"); self.assertEqual(r.returncode,2); self.assertIn("Target non riconosciuto",r.stderr)
    def test_rifiuta_path_senza_valore(self):
        r=subprocess.run([sys.executable,str(SCRIPT),"--platform","linux","--target","desktop","-path"],capture_output=True,text=True,check=False); self.assertEqual(r.returncode,2); self.assertIn("argument -path: expected one argument",r.stderr)
    def test_richiede_platform_e_target(self):
        r=subprocess.run([sys.executable,str(SCRIPT)],capture_output=True,text=True,check=False); self.assertEqual(r.returncode,2); self.assertIn("--platform",r.stderr); self.assertIn("--target",r.stderr)

    def test_seleziona_moduli_linux_desktop_dalla_configurazione_reale(self):
        self.assert_linux_target_selection(
            "desktop",
            [
                "- common/apt",
                "- common/executables",
                "- common/components",
                "- common/vscode",
                "- desktop/apt",
            ],
        )

    def test_seleziona_moduli_linux_web_dalla_configurazione_reale(self):
        self.assert_linux_target_selection(
            "web",
            [
                "- common/apt",
                "- common/executables",
                "- common/components",
                "- common/vscode",
                "- web/rust",
                "- web/cargo",
                "- web/python",
            ],
        )

    def test_seleziona_moduli_linux_android_dalla_configurazione_reale(self):
        self.assert_linux_target_selection(
            "android",
            [
                "- common/apt",
                "- common/executables",
                "- common/components",
                "- common/vscode",
                "- android/apt",
                "- android/rust",
                "- android/sdk",
                "- android/gradle",
            ],
        )

    def test_seleziona_piu_target_con_common_una_sola_volta(self):
        result = self.run_example("desktop", "web", "android")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        selected = [line.strip() for line in result.stdout.splitlines() if line.startswith("- ")]
        self.assertEqual(selected, [
            "- common/apt", "- common/executables", "- common/components", "- common/vscode",
            "- desktop/apt", "- web/rust", "- web/cargo", "- web/python",
            "- android/apt", "- android/rust", "- android/sdk", "- android/gradle",
        ])
        self.assertEqual(selected.count("- common/apt"), 1)
        self.assertIn("Target: desktop, web, android", result.stdout)

    def test_rifiuta_target_multipli_con_duplicati(self):
        result = self.run_example("desktop", "web", "desktop")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--target contiene target duplicati", result.stderr)

    def test_rifiuta_target_multipli_se_uno_non_riconosciuto(self):
        result = self.run_example("desktop", "missing")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Target non riconosciuti", result.stderr)

    def test_salta_target_disabilitato_e_prosegue_con_gli_altri(self):
        config = json.loads(PARAMS_EXAMPLE.read_text(encoding="utf-8"))
        config["platform"]["linux"]["targets"]["web"]["enabled"] = False
        with tempfile.TemporaryDirectory() as directory:
            params = Path(directory) / "params.json"
            params.write_text(json.dumps(config), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--platform", "linux", "--target", "web", "android", "-path", str(params)],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Target saltati: Target web disabilitato", result.stdout)
        self.assertIn("- android/sdk", result.stdout)
        self.assertNotIn("- web/rust", result.stdout)

if __name__ == "__main__": unittest.main()
