import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import export_skill as e


HERE = Path(__file__).resolve().parent
CLI = HERE / "export_skill.py"


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / "original"
        self.project.mkdir()
        db = e.create_fixture(self.project)
        db.close()

    def cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)], capture_output=True,
                             text=True, encoding="utf-8", timeout=25, check=False)
        self.assertEqual(run.returncode, 0 if ok else 2, run.stderr)
        return json.loads(run.stdout) if ok and run.stdout.startswith("{") else run.stderr or run.stdout

    def call(self, op, *args, ok=True):
        return self.cli(op, "--project", self.project, *args, ok=ok)

    def modify_profile(self, fn):
        p = self.project / "export.profile.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        fn(obj)
        p.write_bytes(e.encode_json(obj))

    def full(self):
        return Path(self.call("export")["packages"]["agent"]) / "full"

    def data(self):
        return Path(self.call("export", "--kind", "data", "--confirm-data",
                              "--dataset", "settings")["packages"]["data"])

    def test_version(self):
        self.assertIn("0.1.0 (build date 2026-11-24)", self.cli("--version"))

    def test_demo_wal_clean_restore_and_all_adapters(self):
        result = self.cli("demo", "--destination", self.root / "demo")
        self.assertEqual(result["fixture_workflow"]["wal_lead_id"], 2)
        self.assertTrue(result["fixture_workflow"]["required_approval"])
        self.assertFalse(result["fixture_workflow"]["sent"])
        self.assertEqual(result["restore"]["runtime_services"], e.DISABLED)
        p = Path(result["restore"]["restored_to"])
        self.assertTrue((p / "agent-review" / "payload" / "agent" / "SKILL.md.inert").is_file())
        self.assertFalse(any(x.name == "SKILL.md" for x in p.rglob("*")))
        data = Path(result["export"]["packages"]["data"])
        manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual({d["adapter"] for d in manifest["datasets"]}, e.ADAPTERS)
        self.assertEqual(manifest["datasets"][0]["files"][0]["detail"]["rows_by_table"], {"companies": 1, "leads": 2})

    def test_separate_restore_does_not_depend_on_original(self):
        a, d = self.full(), self.data()
        a_moved, d_moved = self.root / "agent-copy", self.root / "data-copy"
        a.rename(a_moved)
        d.rename(d_moved)
        self.project.rename(self.root / "unavailable-source")
        r = self.cli("restore", "--agent", a_moved, "--data", d_moved, "--destination", self.root / "recovered")
        self.assertEqual(r["state"], "quarantined_for_review")

    def test_preview_and_data_opt_in_and_no_source_payload(self):
        p = self.call("preview", "--kind", "both", "--variant", "both", "--dataset", "leads")
        self.assertNotIn("Example Workshop", json.dumps(p))
        self.assertFalse((self.project / "export").exists())
        self.assertIn("Explicit data scope", self.call("export", "--kind", "both", "--dataset", "leads", ok=False))
        self.assertIn("Explicit data scope", self.call("export", "--kind", "data", "--confirm-data", ok=False))
        self.assertFalse((self.project / "export").exists())

    def test_missing_source_fails_before_any_snapshot(self):
        (self.project / "agent" / "SKILL.md").unlink()
        self.call("export", ok=False)
        self.assertFalse((self.project / "export").exists())

    def test_unsupported_adapter_only_selected(self):
        self.modify_profile(lambda p: p["datasets"][0].update(adapter="cloud"))
        self.assertEqual(self.call("preview", "--kind", "both")["unsupported_adapters"], ["cloud"])
        self.assertIn("unsupported adapter", self.call("export", "--kind", "both", "--confirm-data",
                                                       "--dataset", "leads", ok=False))
        self.assertFalse((self.project / "export").exists())

    def test_checksum_mismatch_and_no_target(self):
        a = self.full()
        (a / "payload" / "agent" / "SKILL.md").write_text("changed", encoding="utf-8")
        dest = self.root / "not-created"
        self.assertIn("Checksum mismatch", self.cli("restore", "--agent", a, "--destination", dest, ok=False))
        self.assertFalse(dest.exists())

    def test_wrong_project_or_schema_before_target(self):
        a = self.full()
        for key, value in [("schema", "pilot.v2"), ("project_id", "wrong")]:
            self.modify_profile(lambda p: p.update({key: value}))
            d = self.data()
            dest = self.root / "not-created"
            self.assertIn("compatibility mismatch",
                          self.cli("restore", "--agent", a, "--data", d, "--destination", dest, ok=False))
            self.assertFalse(dest.exists())

    def test_path_escape_and_windows_aliases(self):
        for name in ("../outside.md", "agent/.. /outside.md", "agent/README.md:stream", "agent/NUL.md", "agent//x"):
            self.modify_profile(lambda p: p["agent"][0].update(path=name))
            self.assertIn("Unsafe relative path", self.call("preview", ok=False))
        self.modify_profile(lambda p: p["agent"][0].update(path="Agent/skill.MD"))
        self.assertIn("collision", self.call("preview", ok=False).lower())

    def test_hardlink_without_reading_outside_file(self):
        outside = self.root / "outside.md"
        outside.write_text("# File", encoding="utf-8")
        target = self.project / "agent" / "follow.md"
        try:
            os.link(outside, target)
        except OSError:
            self.skipTest("Hard links unavailable for this filesystem")
        self.modify_profile(lambda p: p["agent"][0].update(path="agent/follow.md"))
        self.assertIn("Hard-linked", self.call("preview", ok=False))

    def test_secret_value_not_emitted_and_no_completed_bundle(self):
        p = self.project / "agent" / "SKILL.md"
        marker = "a" * 32
        p.write_text(f"OPENAI_API_KEY=sk-proj-{marker}", encoding="utf-8")
        err = self.call("export", ok=False)
        self.assertIn("Possible credential in", err)
        self.assertNotIn(marker, err)
        self.assertEqual(list((self.project / "export").glob("**/manifest.json")), [])

    def test_data_only_checks_target_and_never_merges(self):
        d = self.data()
        dest = self.root / "recovered"
        scope = ["--data", d, "--destination", dest]
        self.assertIn("requires compatible", self.cli("restore", *scope, ok=False))
        self.assertIn("Wrong restore target", self.cli("restore", *scope, "--project-id", "other",
                                                     "--schema", "pilot-leads.v1", ok=False))
        self.assertEqual(self.cli("restore", *scope, "--project-id", "pilot-leads", "--schema",
                                  "pilot-leads.v1")["files_by_type"], {"data": 1})
        self.assertIn("new directory", self.cli("restore", *scope, "--project-id", "pilot-leads",
                                               "--schema", "pilot-leads.v1", ok=False))

    def test_opaque_not_approved_and_visible_limit_when_approved(self):
        (self.project / "data" / "brief.txt").write_bytes(b"\xff\x01image")
        args = ["--kind", "data", "--confirm-data", "--dataset", "attachments"]
        self.assertIn("Opaque attachment", self.call("export", *args, ok=False))
        self.modify_profile(lambda p: p["datasets"][3].update(allow_opaque=True))
        out = self.call("export", *args)
        self.assertEqual(out["opaque_files"], ["payload/data/brief.txt"])

    def test_sqlite_blob_refused(self):
        p = self.project / "data" / "leads.sqlite3"
        with sqlite3.connect(p) as db:
            db.execute("INSERT INTO leads VALUES (3,1,?)", (b"opaque",))
        db.close()
        self.assertIn("SQLite BLOB", self.call("export", "--kind", "data", "--confirm-data",
                                              "--dataset", "leads", ok=False))

    def test_compaction_guard_references_and_unchanged_data(self):
        flags = ["--kind", "both", "--confirm-data", "--dataset", "leads", "--dataset", "attachments"]
        full = self.call("export", *flags)
        both = self.call("export", *flags, "--variant", "both")
        report = both["compact_comparison"]
        self.assertLess(report["initial"]["compact"]["utf8_bytes"], report["initial"]["full"]["utf8_bytes"])
        self.assertEqual(report["status"], "unverified")
        hashes = []
        for result in (full, both):
            manifest = json.loads((Path(result["packages"]["data"]) / "manifest.json").read_text(encoding="utf-8"))
            hashes.append([(x["path"], x["sha256"]) for x in manifest["files"]])
        self.assertEqual(*hashes)
        folder = Path(both["packages"]["agent"]) / "compact"
        self.assertFalse(self.cli("verify", "--agent", folder)["agent"]["restore_eligible"])
        self.assertIn("restore the full baseline", self.cli("restore", "--agent", folder, "--destination",
                                                           self.root / "unverified-target", ok=False))
        (folder / "payload" / "export-references" / "reporting.md").unlink()
        self.assertIn("missing bundle files", self.cli("verify", "--agent", folder, ok=False))

    def test_missing_guard_and_protected_literal_fail_compaction(self):
        self.modify_profile(lambda p: p["compact"]["requirements"].update(approval="nonexistent approval"))
        self.assertIn("Requirement marker missing", self.call("export", "--variant", "both", ok=False))
        self.modify_profile(lambda p: p["compact"]["requirements"].update(approval="explicit owner approval"))
        self.modify_profile(lambda p: p["compact"]["protected"].append("explicit owner approval"))
        self.assertIn("Protected literal changed", self.call("export", "--variant", "both", ok=False))

    def test_forged_compact_cannot_promote(self):
        result = self.call("export", "--variant", "both")
        a = Path(result["packages"]["agent"]) / "compact"
        manifest = a / "manifest.json"
        obj = json.loads(manifest.read_text(encoding="utf-8"))
        obj["restore_eligible"] = True
        manifest.write_bytes(e.encode_json(obj))
        self.assertIn("parity cannot be self-declared", self.cli("verify", "--agent", a, ok=False))
        obj["variant"] = "full"
        manifest.write_bytes(e.encode_json(obj))
        self.assertIn("Unexpected compact report in full package", self.cli("verify", "--agent", a, ok=False))

    def test_compact_boundaries_and_names(self):
        config = json.loads((self.project / "export.profile.json").read_text(encoding="utf-8"))["compact"]
        skill = self.project / "agent" / "SKILL.md"
        full = {"payload/agent/SKILL.md": skill.read_bytes()}
        # Altering a duplicate inside a code fence must be detected even if explicitly requested.
        full["payload/agent/SKILL.md"] += ("\n\x60\x60\x60text\n\n" + e.DEMO_RULE + "\n\n\x60\x60\x60\n").encode()
        with self.assertRaisesRegex(e.ExportError, "fenced content changed"):
            e.compact_agent(full, config)

    def test_existing_export_dir_and_snapshot_no_overwrite(self):
        (self.project / "EXPORT").mkdir()
        a1, a2 = self.full(), self.full()
        self.assertNotEqual(a1, a2)
        self.assertEqual(a1.parents[2].name, "EXPORT")
        self.assertTrue((a1 / "manifest.json").exists() and (a2 / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
