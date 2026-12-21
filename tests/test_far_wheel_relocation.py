import os
import json
import subprocess
import shutil
import tomllib
from email.parser import Parser
import sys
import tempfile
import unittest
import venv
import zipfile
from pathlib import Path

import yaml

from far_build_backend import DIST_INFO, build_wheel
from tests.test_compare_adjudication import package as evidence_package
from tests.test_far_intake_v1 import STAMP, manifest


class WheelRelocationTests(unittest.TestCase):
    def test_installed_console_script_completes_intake_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel_path = root / build_wheel(str(root))
            environment = root / "venv"
            venv.EnvBuilder(with_pip=False).create(environment)
            scripts = environment / ("Scripts" if os.name == "nt" else "bin")
            python = scripts / ("python.exe" if os.name == "nt" else "python")
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONHOME", None)
            # Bootstrap and install with only this environment's executables.
            # pip's user-agent metadata probes must not launch an unrelated host
            # Rust toolchain or lsb_release shell helpers in an offline wheel test.
            env["PATH"] = str(scripts)
            env["PIP_CONFIG_FILE"] = os.devnull
            bootstrapped = subprocess.run(
                [str(python), "-I", "-m", "ensurepip", "--default-pip"],
                cwd=root, env=env, text=True, capture_output=True, timeout=60,
            )
            self.assertEqual(bootstrapped.returncode, 0, bootstrapped.stdout + bootstrapped.stderr)
            installed = subprocess.run(
                [str(python), "-I", "-m", "pip", "install", "--no-deps", "--no-index",
                 "--disable-pip-version-check", str(wheel_path)],
                cwd=root, env=env, text=True, capture_output=True, timeout=60,
            )
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            cli = scripts / ("far-intake.exe" if os.name == "nt" else "far-intake")

            def run(*args, expected=0, entry=cli):
                result = subprocess.run(
                    # Invoke the installed entry-point file through the venv's
                    # pinned interpreter. This still exercises the generated
                    # console script while keeping exact-head tracing bound to
                    # the declared Python executable rather than a random
                    # temporary-path executable identity.
                    [str(python), str(entry), *args], cwd=root, env=env, text=True,
                    capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                self.assertEqual(result.stderr, "")
                return json.loads(result.stdout) if result.stdout else None

            draft = root / "draft.json"
            run("init", "Ω café 😀", "--write", str(draft))
            self.assertEqual(json.loads(draft.read_text())["raw_input"]["text"], "Ω café 😀")
            self.assertTrue(run("validate", str(draft))["valid"])
            self.assertFalse(run("validate", str(draft), "--ready", expected=1)["valid"])
            ready = root / "ready.json"
            ready.write_text(json.dumps(manifest()), encoding="utf-8")
            self.assertTrue(run("validate", str(ready), "--ready")["valid"])
            frozen = root / "frozen.json"
            run("freeze", str(ready), "--frozen-at", STAMP, "--write", str(frozen))
            self.assertTrue(run("validate", str(frozen))["valid"])
            self.assertEqual(run("aggregate", str(frozen), expected=1)["outcome"], "INCOMPLETE")
            record = json.loads(frozen.read_text())
            record["evaluations"] = [
                {"contract_id": row["id"], "contract_sha256": row["sha256"],
                 "freeze_sha256": record["freeze"]["freeze_sha256"], "outcome": "PROVED",
                 "evaluated_at": "2026-09-12T12:01:00Z", "evidence_refs": ["urn:example:proof"]}
                for row in record["discovery"]["contract_candidates"]
            ]
            frozen.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(run("aggregate", str(frozen))["outcome"], "INVARIANTLY_PROVED")
            record["raw_input"]["text"] = "tampered"
            frozen.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(run("aggregate", str(frozen), expected=1)["outcome"], "INVALID")
            ready.write_text('{"id": "a", "id": "b"}', encoding="utf-8")
            self.assertFalse(run("validate", str(ready), expected=1)["valid"])

            # Reuse the host's declared PyYAML dependency with the same interpreter
            # version; do not give the venv access to the checkout or other packages.
            purelib = subprocess.check_output(
                [str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
                cwd=root, env=env, text=True, timeout=10,
            ).strip()
            shutil.copytree(Path(yaml.__file__).parent, Path(purelib) / "yaml",
                            ignore=shutil.ignore_patterns("__pycache__"))
            suffix = ".exe" if os.name == "nt" else ""
            conformance = run("conformance", "--output", "json", entry=scripts / ("far" + suffix))
            self.assertTrue(conformance["success"])
            self.assertEqual(conformance["passed"], len(conformance["results"]))
            self.assertTrue(any(case["case_id"].startswith("cli-") for case in conformance["results"]))

            left, right = root / "left.json", root / "right.json"
            left.write_text(json.dumps(evidence_package("left")), encoding="utf-8")
            right.write_text(json.dumps(evidence_package("right", alternate=True)), encoding="utf-8")
            evidence = run("compare", str(left), str(right), entry=scripts / ("far-evidence" + suffix))
            self.assertTrue(evidence["subject_match"])
            classes = {finding["claim_id"]: finding["classification"] for finding in evidence["findings"]}
            self.assertEqual(classes["claim.temperature"], "contradiction")

    def test_noneditable_wheel_is_relocatable_for_far_intake(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel_dir = root / "wheel"
            target = root / "installed"
            wheel_dir.mkdir()
            target.mkdir()

            wheel_path = wheel_dir / build_wheel(str(wheel_dir))
            with zipfile.ZipFile(wheel_path) as archive:
                names = set(archive.namelist())
                metadata = Parser().parsestr(archive.read(f"{DIST_INFO}/METADATA").decode())
                archive.extractall(target)
            project = tomllib.loads(
                (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
            )["project"]
            self.assertEqual(metadata.get_all("Requires-Dist"), project["dependencies"])

            self.assertIn("mechanization/far_mechanization/intake_v1.py", names)
            self.assertIn("jsonschema/__init__.py", names)
            self.assertIn("schemas/far-intake-v1.schema.json", names)
            self.assertFalse(any(name.endswith(".pth") for name in names))

            code = "\n".join(
                [
                    "from mechanization.far_mechanization.intake_v1 import (",
                    "    SCHEMA_PATH, new_manifest, validate_manifest,",
                    ")",
                    "assert SCHEMA_PATH.is_file(), SCHEMA_PATH",
                    "manifest = new_manifest('raw', 'INTAKE-RELOCATED-001')",
                    "errors = validate_manifest(manifest)",
                    "assert errors == [], errors",
                ]
            )
            env = os.environ.copy()
            env["PYTHONPATH"] = str(target)
            result = subprocess.run(
                [sys.executable, "-S", "-c", code],
                cwd=root,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
