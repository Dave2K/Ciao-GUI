from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULE_DIR = ROOT / "scripts" / "project-config"
MODULE_PATH = MODULE_DIR / "validate-project.py"
SPEC = importlib.util.spec_from_file_location("validate_project", MODULE_PATH)
assert SPEC and SPEC.loader
validate_project = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_project)


class ProjectConfigurationValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(validate_project.SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.examples = {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in (ROOT / "schemas" / "examples").glob("*.json")
        }
        cls.project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))

    def setUp(self):
        self.document = copy.deepcopy(self.examples["cli"])

    def assert_semantic_error(self, document, fragment):
        errors = validate_project.validate_semantics(document)
        self.assertTrue(
            any(fragment in error for error in errors),
            msg=f"Errore {fragment!r} non trovato. Errori: {errors}",
        )

    def assert_schema_error(self, document):
        errors = validate_project.validate_document(document, self.schema)
        self.assertTrue(errors, msg="Il documento non valido è stato accettato.")

    def test_all_examples_pass_schema_and_semantics(self):
        self.assertEqual(
            set(self.examples),
            {"cli", "multi-product", "multi-repository", "libraries-only"},
        )
        for name, document in self.examples.items():
            with self.subTest(example=name):
                self.assertEqual(
                    validate_project.validate_document(document, self.schema),
                    [],
                )

    def test_repository_project_configuration_passes_schema_and_semantics(self):
        self.assertEqual(
            validate_project.validate_document(self.project, self.schema),
            [],
        )

    def test_ui_e2e_activity_must_be_a_non_empty_string(self):
        document = copy.deepcopy(self.project)
        document["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["ui_e2e"][
            "app_activity"
        ] = 12
        self.assert_schema_error(document)

    def test_android_device_identifiers_are_not_project_configuration(self):
        lifecycle = self.project["execution"]["tools"]["android"]["lifecycle"]
        self.assertNotIn("serial", lifecycle)
        self.assertNotIn("avd_name", lifecycle)
        self.assertNotIn("avd_selection_confirmed", lifecycle)
        for profile in self.project["execution"]["tools"]["android"]["app_test_runner"]["profiles"].values():
            self.assertNotIn("serial", profile)
            self.assertNotIn("avd_name", profile)

        for key, value in (
            ("serial", "emulator-5554"),
            ("avd_name", "Tablet_API"),
        ):
            document = copy.deepcopy(self.project)
            document["execution"]["tools"]["android"]["lifecycle"][key] = value
            self.assert_schema_error(document)

        for key, value in (
            ("serial", "emulator-5554"),
            ("avd_name", "Tablet_API"),
        ):
            document = copy.deepcopy(self.project)
            document["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["default"][
                key
            ] = value
            self.assert_schema_error(document)

        builder = self.project["execution"]["tools"]["android"]["builder"]
        self.assertNotIn("serial", builder)
        self.assertNotIn("avd_name", builder)
        for key, value in (
            ("serial", "emulator-5554"),
            ("avd_name", "Tablet_API"),
        ):
            document = copy.deepcopy(self.project)
            document["execution"]["tools"]["android"]["builder"][key] = value
            self.assert_schema_error(document)


    def test_schema_is_valid_draft_2020_12(self):
        validate_project.Draft202012Validator.check_schema(self.schema)

    def test_config_path_defaults_to_repository_project_json(self):
        args = validate_project.parse_args([])
        self.assertIsNone(args.config_path)
        self.assertEqual(
            validate_project.resolve_config_path(args.config_path),
            validate_project.DEFAULT_CONFIG_PATH,
        )

    def test_config_path_relative_to_repository_root(self):
        args = validate_project.parse_args(["-c", "schemas/examples/cli.json"])
        self.assertEqual(
            validate_project.resolve_config_path(args.config_path),
            (ROOT / "schemas" / "examples" / "cli.json").resolve(),
        )

    def test_config_path_accepts_absolute_path(self):
        absolute = ROOT / "schemas" / "examples" / "cli.json"
        args = validate_project.parse_args(["-c", str(absolute)])
        self.assertEqual(validate_project.resolve_config_path(args.config_path), absolute)

    def test_legacy_path_argument_is_rejected(self):
        with self.assertRaises(SystemExit) as caught:
            validate_project.parse_args(["-path", "project.json"])
        self.assertEqual(caught.exception.code, 2)

    def test_rejects_duplicate_ids_across_collections(self):
        self.document["components"].append(
            copy.deepcopy(self.document["components"][0])
        )
        self.assert_semantic_error(self.document, "ID duplicato")

    def test_rejects_missing_relation_endpoint(self):
        self.document["relations"].append({
            "type": "component_dependency",
            "from": "component.cli",
            "to": "component.missing",
            "dependency_kind": "build",
        })
        self.assert_semantic_error(self.document, "ID inesistente")

    def test_rejects_wrong_relation_endpoint_type(self):
        self.document["relations"].append({
            "type": "product_component",
            "from": "component.cli",
            "to": "component.cli",
        })
        self.assert_schema_error(self.document)

    def test_rejects_duplicate_relations(self):
        relation = next(
            item for item in self.document["relations"]
            if item["type"] == "repository_component"
        )
        self.document["relations"].append(copy.deepcopy(relation))
        self.assert_semantic_error(self.document, "relazione duplicata")

    def test_rejects_self_dependency(self):
        self.document["relations"].append({
            "type": "component_dependency",
            "from": "component.cli",
            "to": "component.cli",
            "dependency_kind": "build",
        })
        self.assert_semantic_error(self.document, "sé stesso")

    def test_rejects_target_without_platform(self):
        self.document["relations"] = [
            item for item in self.document["relations"]
            if item["type"] != "target_platform"
        ]
        self.assert_semantic_error(self.document, "almeno una Platform")

    def test_rejects_host_without_exactly_one_platform(self):
        self.document["relations"] = [
            item for item in self.document["relations"]
            if item["type"] != "host_platform"
        ]
        self.assert_semantic_error(self.document, "esattamente una relazione")

    def test_rejects_host_with_multiple_platforms(self):
        self.document["platforms"].append({
            "id": "platform.windows",
            "name": "Windows",
            "kind": "operating_system",
        })
        self.document["relations"].append({
            "type": "host_platform",
            "from": "host.linux-dev",
            "to": "platform.windows",
        })
        self.assert_semantic_error(self.document, "esattamente una relazione")

    def test_rejects_artifact_without_producer(self):
        self.document["relations"] = [
            item for item in self.document["relations"]
            if item["type"] != "artifact_producer"
        ]
        self.assert_semantic_error(self.document, "almeno un produttore")

    def test_rejects_verified_support_without_evidence(self):
        relation = next(
            item for item in self.document["relations"]
            if item["type"] == "component_target"
        )
        relation.pop("evidence_refs")
        self.assert_schema_error(self.document)

    def test_rejects_unknown_properties(self):
        self.document["project"]["unexpected"] = True
        self.assert_schema_error(self.document)

    def test_rejects_invalid_id_syntax(self):
        self.document["project"]["id"] = "project.invalid-"
        self.assert_schema_error(self.document)

    def test_project_execution_build_layout_and_host_target_references_are_valid(self):
        self.assertEqual(validate_project.validate_execution(self.project), [])

    def test_rejects_build_layout_without_host_target_mapping(self):
        document = copy.deepcopy(self.project)
        document["execution"]["host_targets"] = document["execution"]["host_targets"][1:]
        self.assertTrue(any(
            "associazione host-target non dichiarata" in error
            for error in validate_project.validate_execution(document)
        ))

    def test_rejects_duplicate_build_directory_across_layouts(self):
        document = copy.deepcopy(self.project)
        document["execution"]["build_layout"][1]["directories"].append(
            document["execution"]["build_layout"][0]["directories"][0]
        )
        self.assertTrue(any(
            "directory build duplicata" in error
            for error in validate_project.validate_execution(document)
        ))

    def test_rejects_build_layout_path_traversal(self):
        document = copy.deepcopy(self.project)
        document["execution"]["build_layout"][0]["directories"].append("../outside")
        self.assertTrue(any("percorso non relativo o non sicuro" in error for error in validate_project.validate_execution(document)))

    def test_rejects_windows_absolute_build_path_on_posix(self):
        document = copy.deepcopy(self.project)
        document["execution"]["build_layout"][0]["directories"].append("C:/outside")
        self.assertTrue(any("percorso non relativo o non sicuro" in error for error in validate_project.validate_execution(document)))

    def test_malformed_execution_references_return_schema_errors_without_traceback(self):
        cases = []
        malformed_build = copy.deepcopy(self.project)
        malformed_build["execution"]["build_layout"] = None
        cases.append(malformed_build)
        malformed_host = copy.deepcopy(self.project)
        malformed_host["execution"]["build_layout"][0]["host"] = []
        cases.append(malformed_host)
        malformed_target = copy.deepcopy(self.project)
        malformed_target["execution"]["host_targets"][0]["target"] = {}
        cases.append(malformed_target)
        malformed_components = copy.deepcopy(self.project)
        malformed_components["execution"]["features"][0]["components"] = None
        cases.append(malformed_components)
        for document in cases:
            with self.subTest(document=document):
                self.assertTrue(validate_project.validate_document(document, self.schema))

    def test_rejects_unknown_host_in_operation(self):
        document = copy.deepcopy(self.project)
        document["execution"]["operations"][0]["hosts"].append("host.unknown")
        self.assertTrue(any("host inesistente" in error for error in validate_project.validate_execution(document)))

    def test_rejects_duplicate_host_target_mapping(self):
        document = copy.deepcopy(self.project)
        document["execution"]["host_targets"].append(copy.deepcopy(document["execution"]["host_targets"][0]))
        self.assertTrue(any("associazione Host-Target duplicata" in error for error in validate_project.validate_execution(document)))

    def test_rejects_unknown_component_in_feature(self):
        document = copy.deepcopy(self.project)
        document["execution"]["features"][0]["components"].append("component.unknown")
        self.assertTrue(any("componente inesistente" in error for error in validate_project.validate_execution(document)))

    def test_rejects_non_boolean_nested_environment_enabled(self):
        document = copy.deepcopy(self.project)
        document["execution"]["environment"]["platform"]["linux"]["enabled"] = "yes"
        self.assertTrue(any(".enabled: deve essere booleano" in error for error in validate_project.validate_execution(document)))


if __name__ == "__main__":
    unittest.main()
