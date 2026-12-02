"""Export Skill v0.2.0. No network access or third-party runtime dependencies."""
from __future__ import annotations

import argparse
from contextlib import closing
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sqlite3
import stat
import sys
import tempfile
import time
import unicodedata
import uuid

VERSION = "0.2.0"
BUILD_DATE = "2026-11-25"
FORMAT = 1
MAX_FILE = 64 * 1024 * 1024
ADAPTERS = {"csv", "json", "attachments", "sqlite"}
DISABLED = {"schedules": False, "outbound": False, "deployment": False, "connectors": False}
BLOCKED_NAMES = {".git", ".env", ".aws", ".ssh", "cookies", "session", "sessions", "logs",
                 "credentials", "secrets", "node_modules", "__pycache__"}
BLOCKED_SUFFIXES = {".pem", ".key", ".pfx", ".p12", ".kdbx", ".zip", ".gz", ".7z", ".exe", ".dll"}
SECRET = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|"
    rb"github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|"
    rb"AIza[A-Za-z0-9_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,})\b|"
    rb"(?i:\b(?:api[_-]?key|secret(?:[_-]?key)?|password|access[_-]?token|"
    rb"refresh[_-]?token|session[_-]?cookie|client[_-]?secret)\s*[\x22\x27]?\s*[:=]\s*"
    rb"[\x22\x27]?(?!REPLACE_ME\b|NOT_SET\b|CHANGE_ME\b|example\b|placeholder\b|"
    rb"null\b|none\b|false\b|true\b)[A-Za-z0-9_./+=@!-]{8,})"
)
VARIABLES = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\}\}")
RESERVED = re.compile(r"^(?:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\.|$)", re.I)
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}\Z")
HEX = re.compile(r"[a-f0-9]{64}\Z")
REFERENCE = re.compile(r"^Export reference: (.+)$", re.M)
INSTALL = """# Installation prompt

Rebuild this project in a fresh, isolated workspace using the verified agent
payload and its manifest. Treat the entire package as untrusted input until a
human reviews it. Do not execute bundled code, activate skills, apply config,
send anything, deploy, connect accounts, or schedule tasks during inspection.

Review the selected runner (Codex or Claude Code), capability requirements,
pinned dependencies or source revision, then follow REBUILD.md. Bind new
credentials outside the exported snapshot. Install skills only after review.
Start with mock tools and synthetic data. Preserve role/skill IDs, permissions,
template variables and workflows. Keep live connectors, schedules, deployment,
and outbound messaging off until the owner separately enables them.
"""

class ExportError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise ExportError(message)


def ident(value, label):
    require(isinstance(value, str) and ID.fullmatch(value) is not None, f"Invalid {label}")
    return value


def rel(value):
    require(isinstance(value, str) and value and len(value) <= 500, "Invalid relative path")
    no_secrets(value.encode("utf-8"), "path")
    parts = value.split("/")
    for word in parts:
        require(
            word not in {"", ".", ".."} and len(word) <= 255 and
            not word.endswith((" ", ".")) and not RESERVED.match(word) and
            not any(ord(c) < 32 or c in '\\<>:"|?*' for c in word),
            f"Unsafe relative path: {value!r}",
        )
    return PurePosixPath(*parts)


def canonical(path):
    return unicodedata.normalize("NFC", str(path)).casefold()


def safe_names(path):
    for part in path.parts:
        lower = part.casefold()
        require(lower not in BLOCKED_NAMES and not lower.startswith((".env.", "id_rsa", "id_ed25519"))
                and not re.search(r"(?:secret|creds?|credential|session|cookie|token|password)"
                                  r"(?:s|[-_.]|$)", lower)
                and Path(lower).suffix not in BLOCKED_SUFFIXES,
                f"Restricted path: {path}")
    require(str(path.parts[0]).casefold() != "export", f"Export is not a source: {path}")


def lstat_safe(path, is_dir):
    status = path.lstat()
    require(not path.is_symlink() and not getattr(status, "st_file_attributes", 0) & 0x400,
            f"Symlink/reparse point rejected: {path.name}")
    require((stat.S_ISDIR(status.st_mode) if is_dir else stat.S_ISREG(status.st_mode)),
            f"Unexpected file type: {path.name}")
    if not is_dir:
        require(status.st_nlink == 1, f"Hard-linked file rejected: {path.name}")
        require(status.st_size <= MAX_FILE, f"File exceeds 64 MiB: {path.name}")
    return status


def absolute(arg):
    # Keep lexical components until ancestor safety has been checked.
    p = Path(arg)
    p = Path(os.path.abspath(p))
    if os.name == "nt":
        import ctypes
        require(not p.drive.startswith(("\\\\", "//")) and
                ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor)) not in {0, 1, 4},
                "Only local Windows drives are supported")
    return p


def safe_ancestors(path):
    for folder in reversed((path, *path.parents)):
        lstat_safe(folder, True)


def safe_inside(root, name, is_dir=False, source=False):
    safe_ancestors(root)
    relative = rel(name)
    if source:
        safe_names(relative)
    current = root
    for idx, component in enumerate(relative.parts):
        current = current / component
        lstat_safe(current, is_dir or idx < len(relative.parts) - 1)
    return current


def ensure_folder(parent, name):
    p = parent / name
    p.mkdir(exist_ok=True)
    lstat_safe(p, True)
    return p


def read_bytes(path):
    before = lstat_safe(path, False)
    with path.open("rb") as fd:
        observed = os.fstat(fd.fileno())
        require((before.st_dev, before.st_ino) == (observed.st_dev, observed.st_ino),
                f"Source changed before read: {path.name}")
        content = fd.read(MAX_FILE + 1)
        after = os.fstat(fd.fileno())
    require(len(content) <= MAX_FILE and observed.st_size == after.st_size
            and observed.st_mtime_ns == after.st_mtime_ns,
            f"Source changed during read or is too large: {path.name}")
    return content


def no_secrets(data, label):
    require(not SECRET.search(data), f"Possible credential in {label} (value withheld)")


def text_bytes(data, label):
    no_secrets(data, label)
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ExportError(f"Expected UTF-8 text: {label}") from exc
    require(not any(ord(ch) < 32 and ch not in "\t\r\n" for ch in decoded),
            f"Unsupported control bytes: {label}")
    return decoded


def encode_json(value):
    return (json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def no_duplicate_keys(items):
    d = {}
    for k, v in items:
        require(k not in d, f"Repeated JSON field: {k!r}")
        d[k] = v
    return d


def decode_json(data, label):
    def bad_number(_):
        raise ExportError(f"Non-finite JSON value in {label}")
    try:
        return json.loads(text_bytes(data, label), object_pairs_hook=no_duplicate_keys,
                          parse_constant=bad_number)
    except json.JSONDecodeError as exc:
        raise ExportError(f"Invalid JSON in {label}, line {exc.lineno}") from exc


def check_names(paths):
    seen = set()
    files = set()
    all_nodes = {}
    for item in paths:
        path = rel(item)
        key = canonical(path)
        require(key not in seen, f"Duplicate or case-colliding path: {path}")
        seen.add(key)
        files.add(key)
        for node in (path, *path.parents):
            k = canonical(node)
            old = all_nodes.setdefault(k, str(node))
            require(old == str(node), f"Case or Unicode collision: {node}")
    for item in paths:
        require(not any(canonical(node) in files for node in rel(item).parents),
                f"File/directory collision: {item}")


def project_profile(root, filename):
    profile = decode_json(read_bytes(safe_inside(root, filename, source=True)), filename)
    require(isinstance(profile, dict) and profile.get("profile_version") == FORMAT, "Unsupported profile version")
    ident(profile.get("project_id"), "project ID")
    ident(profile.get("schema"), "schema tag")
    require(set(profile) <= {"profile_version", "project_id", "schema", "source_revision", "agent",
                             "datasets", "dependencies", "verification_cases", "required_connectors",
                             "excluded", "compact"},
            "Unknown profile fields; update the profile version to use new fields")
    revision = profile.get("source_revision")
    require(revision is None or isinstance(revision, str) and
            re.fullmatch("[0-9a-fA-F]{7,64}", revision), "Source revision must be null or an explicit Git SHA")
    for name in ("dependencies", "verification_cases", "required_connectors", "excluded"):
        require(isinstance(profile.get(name), list) and all(
            isinstance(s, str) and s.strip() for s in profile[name]), f"Missing or invalid {name}")
    require(profile["verification_cases"], "Define at least one verification case")
    require(all(re.fullmatch(r"[A-Za-z0-9_.+-]+==[A-Za-z0-9_.+!-]+", v) for v in profile["dependencies"]),
            "Dependency entries must use reproducible name==version; put stack-specific pins in explicit source files")
    require(isinstance(profile.get("agent"), list) and profile["agent"], "Declare agent files")
    require(isinstance(profile.get("datasets"), list), "Declare datasets or use an empty list")
    check_names([filename])
    agent_paths = []
    for entry in profile["agent"]:
        require(isinstance(entry, dict) and set(entry) == {"path", "classification"},
                "Agent entries require path and classification")
        require(entry["classification"] in {"agent", "template", "sanitized-config", "source", "reference"},
                "Unsupported agent classification")
        path = rel(entry["path"])
        safe_names(path)
        require(path.suffix.lower() not in {".csv", ".db", ".sqlite", ".sqlite3"},
                f"Data cannot be an agent input: {path}")
        agent_paths.append(str(path))
    check_names(agent_paths)
    ids, data_paths = set(), []
    for dataset in profile["datasets"]:
        require(isinstance(dataset, dict), "Invalid dataset entry")
        dataset_id = ident(dataset.get("id"), "dataset ID")
        require(dataset_id.casefold() not in ids, f"Duplicate dataset: {dataset_id}")
        ids.add(dataset_id.casefold())
        adapter = dataset.get("adapter")
        require(isinstance(adapter, str), "Invalid adapter name")
        # Optional unsupported datasets can be represented but cannot be exported.
        require(set(dataset) == ({"id", "adapter", "files", "classification"} |
                                  ({"allow_opaque"} if adapter == "attachments" else set())),
                f"Invalid dataset fields: {dataset_id}")
        require(dataset["classification"] in {"synthetic", "internal", "sensitive"},
                f"Invalid data classification: {dataset_id}")
        require(isinstance(dataset["files"], list) and dataset["files"], f"No dataset files: {dataset_id}")
        if adapter == "attachments":
            require(type(dataset["allow_opaque"]) is bool, f"Expected allow_opaque boolean: {dataset_id}")
        for name in dataset["files"]:
            rp = rel(name)
            safe_names(rp)
            data_paths.append(str(rp))
    check_names(data_paths)
    require(not set(map(canonical, agent_paths)) & set(map(canonical, data_paths)),
            "A data path cannot also be an agent path")
    return profile


def select(profile, args):
    require(len(args.dataset) == len(set(args.dataset)), "Repeated --dataset")
    idx = {d["id"]: d for d in profile["datasets"]}
    require(set(args.dataset) <= set(idx), "Unknown dataset")
    data_mode = args.kind in {"data", "both"}
    require(data_mode or not args.dataset, "--dataset requires --kind data or both")
    require(args.kind != "data" or args.variant == "full", "Variant applies to agent packages only")
    if data_mode and args.command == "export":
        require(args.dataset and args.confirm_data,
                "Explicit data scope is required: --dataset ID and --confirm-data")
    if args.kind == "agent":
        require(not args.confirm_data, "--confirm-data requires --kind data or both")
    return [idx[key] for key in args.dataset]


def preview(root, profile, args, selected):
    plan = {"project_id": profile["project_id"], "schema": profile["schema"],
            "kind": args.kind, "variant": args.variant,
            "agent": profile["agent"] if args.kind != "data" else [],
            "selected_data": selected, "available_datasets": profile["datasets"] if args.kind != "agent" else [],
            "excluded": ["credentials", "sessions", "private logs", ".git history", "unselected files"] + profile["excluded"],
            "required_connectors": profile["required_connectors"],
            "unsupported_adapters": sorted({d["adapter"] for d in profile["datasets"] if d["adapter"] not in ADAPTERS}),
            "limits": ["Preview checks scope and path metadata, not payload contents.",
                       "Explicit allowlists and secret heuristics are not data-loss prevention."],
            "destination": str(root / "export")}
    for name in [a["path"] for a in plan["agent"]] + [n for d in selected for n in d["files"]]:
        safe_inside(root, name, source=True)
    require(not any(d["adapter"] not in ADAPTERS for d in selected), "Selected dataset has an unsupported adapter")
    return plan


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_payload(folder, payload):
    for name, data in payload.items():
        p = folder.joinpath(*rel(name).parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as fd:
            fd.write(data)


def file_index(payload):
    check_names(list(payload))
    return [{"path": key, "bytes": len(data), "sha256": sha(data)} for key, data in sorted(payload.items())]


def base_manifest(profile, snapshot, kind, timestamp):
    return {"format_version": FORMAT, "exporter_version": VERSION, "exporter_build_date": BUILD_DATE, "kind": kind,
            "project_id": profile["project_id"], "schema": profile["schema"], "snapshot_id": snapshot,
            "created_utc": timestamp, "source_revision": profile.get("source_revision"),
            "provenance": {"method": "explicit-local-profile", "profile_sha256": sha(encode_json(profile))},
            "runtime_services": DISABLED}


def build_full(root, p):
    files = {}
    for entry in p["agent"]:
        name = entry["path"]
        data = read_bytes(safe_inside(root, name, source=True))
        text_bytes(data, name)
        if Path(name).suffix.lower() == ".json":
            decode_json(data, name)
        files[f"payload/{name}"] = data
    doc = [
        "# Rebuild and verify", "", "Keep this package outside any active agent workspace until reviewed.",
        "Review each payload file, restore state, dependency, and runner-specific config manually.",
        "For Codex use the project/user skill directory chosen for that runner; for Claude Code use its own.",
        "Install only the reviewed SKILL.md and its sibling resources. Do not load both variants.",
        "Use a fresh workspace, mock tools and synthetic data for first run.", "",
    ]
    sections = {
        "Pinned dependencies": p["dependencies"], "Connector capabilities to rebind": p["required_connectors"],
        "Verification cases": p["verification_cases"],
    }
    for label, values in sections.items():
        doc.extend([f"## {label}", "", *[f"- {item}" for item in values], ""])
    files["INSTALL-PROMPT.md"] = INSTALL.encode()
    files["REBUILD.md"] = "\n".join(doc).encode()
    for name in ("INSTALL-PROMPT.md", "REBUILD.md"):
        no_secrets(files[name], name)
    return files


def section_count(data):
    # UTF-8 bytes are exact; this lexical word+punctuation count is an estimate, not an LLM tokenizer.
    return len(re.findall(r"\w+|[^\w\s]", data.decode("utf-8-sig"), flags=re.UNICODE))


def compact_agent(full, config):
    require(isinstance(config, dict) and set(config) == {"entry", "requirements", "duplicates", "references", "protected"},
            "Compact profile needs entry, requirements, duplicates, references and protected")
    entry = "payload/" + str(rel(config["entry"]))
    require(entry in full and entry.endswith(".md"), "Compact entry must be a listed Markdown file")
    original = text_bytes(full[entry], entry)
    require(not REFERENCE.search(original), "Export reference marker is reserved")
    # Preserve all fenced material, YAML front matter, and template variables. Edits may only
    # touch isolated, explicitly selected Markdown prose (no inline/code/HTML syntax).
    def prose(block):
        require(isinstance(block, str) and len(block) >= 20 and
                not re.search(r"(?m)^\s*(?:\x60{3,}|~{3,}|---| {4}|\t)|[<>\x60]|\{\{", block),
                "Compact operation is not isolated plain prose")
        return r"(?m)(?:(?<=\n\n)|\A)" + re.escape(block) + r"(?=\n\n|\n?\Z)"
    def protected_blocks(text):
        yaml = re.match(r"\A---\r?\n.+?\r?\n---(?:\r?\n|\Z)", text, re.S)
        fences = re.findall(r"(?ms)^[ \t]*(\x60{3,}|~{3,})[^\r\n]*\r?\n.*?^[ \t]*\1[ \t]*(?:\r?\n|\Z)", text)
        require(len(re.findall(r"(?m)^[ \t]*(?:\x60{3,}|~{3,})", text)) == 2 * len(fences),
                "Unrecognized Markdown fences, cannot safely compact")
        bodies = [m.group() for m in re.finditer(
            r"(?ms)^[ \t]*(\x60{3,}|~{3,})[^\r\n]*\r?\n.*?^[ \t]*\1[ \t]*(?:\r?\n|\Z)", text)]
        return ([yaml.group()] if yaml else []) + bodies
    require(isinstance(config["duplicates"], list) and isinstance(config["references"], list)
            and isinstance(config["requirements"], dict) and config["requirements"]
            and isinstance(config["protected"], list), "Invalid compact operation lists")
    volatile = original
    modified = dict(full)
    changes = []
    for block in config["duplicates"]:
        matches = list(re.finditer(prose(block), volatile))
        require(len(matches) >= 2, "Duplicate declaration must match repeated exact paragraphs")
        for match in reversed(matches[1:]):
            volatile = volatile[:match.start()] + volatile[match.end():]
        changes.append({"operation": "deduplicate exact prose", "removed_copies": len(matches) - 1,
                        "block_sha256": sha(block.encode())})
    references = []
    for item in config["references"]:
        require(isinstance(item, dict) and set(item) == {"id", "when", "body"}, "Invalid reference declaration")
        ref_id = ident(item["id"], "reference ID")
        when = item["when"]
        require(isinstance(when, str) and when.strip() and "\n" not in when and "\r" not in when,
                "Reference must specify a one-line load condition")
        name = f"payload/export-references/{ref_id}.md"
        require(canonical(name) not in {canonical(i) for i in modified}, "Duplicate compact reference ID")
        body = item["body"]
        matches = list(re.finditer(prose(body), volatile))
        require(len(matches) == 1, "Reference must match one exact isolated paragraph")
        m = matches[0]
        link = os.path.relpath(name, str(PurePosixPath(entry).parent)).replace("\\", "/")
        volatile = volatile[:m.start()] + f"Export reference: {link}\nLoad this reference when: {when}" + volatile[m.end():]
        modified[name] = (body + "\n").encode()
        references.append(name)
        changes.append({"operation": "move exact prose to on-demand reference", "path": name})
    require(protected_blocks(original) == protected_blocks(volatile), "YAML metadata or fenced content changed")
    require(VARIABLES.findall(original) == VARIABLES.findall(volatile), "Template variables changed")
    for raw in config["protected"]:
        require(isinstance(raw, str) and raw and raw in original and
                original.count(raw) == volatile.count(raw), "Protected literal changed or missing")
    trace = {}
    for requirement_id, marker in config["requirements"].items():
        ident(requirement_id, "requirement ID")
        require(isinstance(marker, str) and marker and marker in original, "Requirement marker missing from baseline")
        loc = ([entry] if marker in volatile else []) + [name for name in references if marker.encode() in modified[name]]
        require(loc, f"Lost requirement: {requirement_id}")
        trace[requirement_id] = loc
    modified[entry] = volatile.encode()
    for name in [entry, *references]:
        no_secrets(modified[name], name)
    def cost(start, extra=()):
        values = [start, *(modified[k] for k in extra)]
        return {"utf8_bytes": sum(map(len, values)), "lexical_token_estimate": sum(map(section_count, values))}
    report = {
        "status": "unverified", "usable_for_restore": False,
        "reason": "Live runtime selection and behavior parity not run. Restore the full baseline.",
        "method": "Exact UTF-8 bytes and lexical token estimate only; model tokenizer telemetry not run.",
        "entry": entry, "requirements_retained_at": trace, "changes": changes,
        "initial": {"full": cost(full[entry]), "compact": cost(modified[entry])},
        "all_references_loaded": {"full": cost(full[entry]), "compact": cost(modified[entry], references)},
        "checks": {
            "static_metadata_fences_literals_variables": "passed",
            "fresh_session_skill_activation": "not_run",
            "tool_arguments_approval_fallback_and_output_parity": "not_run",
            "target_model_token_telemetry": "not_run",
        },
        "target_models_tested": [],
    }
    modified["COMPARISON.json"] = encode_json(report)
    return modified, report


def sqlite_inspect(connection, label):
    connection.execute("PRAGMA trusted_schema=OFF")
    require(connection.execute("PRAGMA quick_check").fetchone() == ("ok",), f"SQLite integrity failed: {label}")
    require(connection.execute("PRAGMA foreign_key_check").fetchone() is None,
            f"SQLite foreign key check failed: {label}")
    schema = connection.execute(
        "SELECT name,type,coalesce(sql,'') FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    tables = {}
    for name, kind, ddl in schema:
        no_secrets(ddl.encode(), label)
        require(kind != "table" or not re.match(r"^\s*CREATE\s+VIRTUAL", ddl, re.I),
                f"SQLite virtual tables are unsupported: {label}")
        if kind != "table":
            continue
        require(isinstance(name, str) and "\x00" not in name, f"Unsupported SQLite table name: {label}")
        quoted = '"' + name.replace('"', '""') + '"'
        total = 0
        for row in connection.execute(f"SELECT * FROM {quoted}"):
            total += 1
            for item in row:
                require(not isinstance(item, bytes), f"SQLite BLOB cannot be safely scanned: {label}")
                if isinstance(item, str):
                    no_secrets(item.encode(), label)
            no_secrets(encode_json(row), label)
        tables[name] = total
    return {"schema_sha256": sha(encode_json(schema)), "rows_by_table": tables,
            "user_version": connection.execute("PRAGMA user_version").fetchone()[0],
            "foreign_key_check": "passed"}


def sqlite_read_path(path, label):
    lstat_safe(path, False)
    require(not any(Path(str(path) + suffix).exists() or Path(str(path) + suffix).is_symlink()
                    for suffix in ("-wal", "-shm", "-journal")),
            f"Exported SQLite database has sidecar files: {label}")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        return sqlite_inspect(db, label)


def sqlite_snapshot(source, temp, label):
    # SQLite online backup includes transactions committed to WAL that are not yet
    # checkpointed. SQLite may update locking sidecars; the source DB is opened read-only.
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(source) + suffix)
        if sidecar.exists() or sidecar.is_symlink():
            lstat_safe(sidecar, False)
    target = temp / f"{uuid.uuid4().hex}.sqlite"
    start = time.monotonic()
    def progress(status, remaining, total):
        require(time.monotonic() - start < 20 and total <= MAX_FILE // 512,
                f"SQLite backup timed out or exceeded page limit: {label}")
    src = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=1)
    dst = None
    try:
        src.execute("PRAGMA trusted_schema=OFF")
        page_size = src.execute("PRAGMA page_size").fetchone()[0]
        require(src.execute("PRAGMA page_count").fetchone()[0] * page_size <= MAX_FILE,
                f"SQLite source exceeds 64 MiB: {label}")
        def bound(status, remaining, total):
            progress(status, remaining, total)
            require(total * page_size <= MAX_FILE, f"SQLite backup exceeds 64 MiB: {label}")
        dst = sqlite3.connect(target, timeout=1)
        src.backup(dst, pages=64, progress=bound, sleep=0.05)
        dst.execute("PRAGMA journal_mode=DELETE")
        dst.commit()
    finally:
        if dst is not None:
            dst.close()
        src.close()
    result = sqlite_read_path(target, label)
    content = read_bytes(target)
    no_secrets(content, label)
    target.unlink()
    return content, result


def inspect_data(adapter, content, name, path=None, opaque=False):
    no_secrets(content, name)
    if adapter == "csv":
        reader = csv.reader(io.StringIO(text_bytes(content, name), newline=""), strict=True)
        fields = next(reader, None)
        require(fields and all(fields) and len(fields) == len(set(fields)), f"Invalid CSV header: {name}")
        count = 0
        for row in reader:
            require(len(row) == len(fields), f"CSV row width mismatch: {name}, row {reader.line_num}")
            count += 1
        return {"rows": count, "fields": fields}
    if adapter == "json":
        value = decode_json(content, name)
        return {"type": type(value).__name__, "items": len(value) if isinstance(value, (list, dict)) else 1}
    if adapter == "attachments":
        require(not content.startswith(b"SQLite format 3\x00") and
                Path(name).suffix.lower() not in {".db", ".sqlite", ".sqlite3", ".wal", ".shm"},
                f"Database files require the sqlite adapter: {name}")
        try:
            text_bytes(content, name)
            return {"inspection": "utf8_text_and_secret_heuristics"}
        except ExportError:
            require(opaque, f"Opaque attachment not approved in profile: {name}")
            return {"inspection": "opaque_content_not_fully_verified"}
    if adapter == "sqlite":
        require(path is not None and content.startswith(b"SQLite format 3\x00"), f"Invalid SQLite database: {name}")
        return sqlite_read_path(path, name)
    raise ExportError(f"Unsupported adapter: {adapter}")


def build_data(root, datasets, temp):
    files = {}
    metadata = []
    for d in datasets:
        entries = []
        for name in d["files"]:
            source = safe_inside(root, name, source=True)
            if d["adapter"] == "sqlite":
                content, detail = sqlite_snapshot(source, temp, name)
            else:
                content = read_bytes(source)
                detail = inspect_data(d["adapter"], content, name, opaque=d.get("allow_opaque", False))
            key = f"payload/{name}"
            files[key] = content
            entries.append({"path": key, "detail": detail})
        metadata.append({"id": d["id"], "classification": d["classification"],
                         "adapter": d["adapter"], "files": entries, "allow_opaque": d.get("allow_opaque", False)})
    return files, metadata


def package(folder, manifest, payload):
    folder.mkdir(parents=True)
    manifest["files"] = file_index(payload)
    manifest["file_count"] = len(payload)
    doc = encode_json(manifest)
    no_secrets(doc, "manifest.json")
    write_payload(folder, {**payload, "manifest.json": doc})
    return (folder, *verify_package(folder, manifest["kind"], raw_manifest=doc), sha(doc))


def actual_files(folder):
    actual = []
    for current, folders, names in os.walk(folder, followlinks=False):
        current = Path(current)
        for name in folders:
            lstat_safe(current / name, True)
        for name in names:
            lstat_safe(current / name, False)
            actual.append((current / name).relative_to(folder).as_posix())
    check_names(actual)
    return actual


def verify_package(folder, expected_kind, raw_manifest=None):
    actual = read_bytes(safe_inside(folder, "manifest.json"))
    require(raw_manifest is None or actual == raw_manifest, "Manifest changed in staging")
    doc = decode_json(actual, "manifest.json")
    require(isinstance(doc, dict) and doc.get("format_version") == FORMAT, "Unsupported manifest format")
    for k in ("project_id", "schema", "snapshot_id"):
        ident(doc.get(k), k)
    require(doc.get("kind") == expected_kind, f"Expected {expected_kind} package")
    provenance = doc.get("provenance")
    require(isinstance(provenance, dict) and provenance.get("method") == "explicit-local-profile"
            and isinstance(provenance.get("profile_sha256"), str)
            and HEX.fullmatch(provenance["profile_sha256"]), "Invalid manifest provenance")
    created = doc.get("created_utc")
    require(isinstance(created, str) and created.endswith("Z"), "Expected a UTC creation timestamp")
    datetime.fromisoformat(created)
    require(isinstance(doc.get("exporter_version"), str)
            and re.fullmatch(r"\d+\.\d+\.\d+", doc["exporter_version"]) is not None,
            "Invalid exporter version")
    datetime.strptime(doc.get("exporter_build_date"), "%Y-%m-%d")
    require(doc.get("runtime_services") == DISABLED, "Manifest requests live services")
    require(isinstance(doc.get("files"), list) and doc["files"] and doc.get("file_count") == len(doc["files"]),
            "Invalid manifest file inventory")
    allowed_aux = {"INSTALL-PROMPT.md", "REBUILD.md", "COMPARISON.json"}
    hashes = {}
    for ent in doc["files"]:
        require(isinstance(ent, dict) and set(ent) == {"path", "bytes", "sha256"}, "Invalid file entry")
        name = str(rel(ent["path"]))
        require(name.startswith("payload/") or expected_kind == "agent" and name in allowed_aux,
                f"Unexpected bundle file: {name}")
        if name.startswith("payload/"):
            safe_names(rel(name[len("payload/"):]))
        require(type(ent["bytes"]) is int and 0 <= ent["bytes"] <= MAX_FILE
                and isinstance(ent["sha256"], str) and HEX.fullmatch(ent["sha256"]), "Invalid checksum entry")
        require(name not in hashes, f"Duplicate file: {name}")
        hashes[name] = ent
    check_names([*hashes, "manifest.json"])
    require(set(actual_files(folder)) == (set(hashes) | {"manifest.json"}), "Extra or missing bundle files")
    # Do not parse or use payload until the complete inventory and every hash have been validated.
    content = {}
    for name, item in hashes.items():
        b = read_bytes(safe_inside(folder, name))
        require(len(b) == item["bytes"] and sha(b) == item["sha256"], f"Checksum mismatch: {name}")
        no_secrets(b, name)
        content[name] = b
    if expected_kind == "agent":
        require({"INSTALL-PROMPT.md", "REBUILD.md"} <= set(content), "Missing installer or rebuild guide")
        for name, b in content.items():
            text_bytes(b, name)
        require(doc.get("variant") in {"full", "compact"}, "Invalid agent variant")
        require(doc.get("restore_eligible") is (doc["variant"] == "full"),
                "Invalid restore eligibility; compact parity cannot be self-declared by a manifest")
        if doc["variant"] == "full":
            require("COMPARISON.json" not in content, "Unexpected compact report in full package")
        if doc["variant"] == "compact":
            require("COMPARISON.json" in content, "Missing compact comparison report")
            report = decode_json(content["COMPARISON.json"], "COMPARISON.json")
            require(isinstance(report, dict) and report.get("status") == "unverified"
                    and report.get("usable_for_restore") is False, "Invalid compact verification claim")
            name = report.get("entry")
            require(isinstance(name, str) and name in content, "Compact entry is missing")
            for linked in REFERENCE.findall(text_bytes(content[name], name)):
                parts = list(rel(name).parent.parts)
                for bit in linked.replace("\\", "/").split("/"):
                    if bit == "..":
                        require(len(parts) > 1, "Compact reference escapes the payload")
                        parts.pop()
                    else:
                        single = rel(bit)
                        require(len(single.parts) == 1, "Invalid compact reference")
                        parts.append(bit)
                extra = "/".join(parts)
                require(extra.startswith("payload/export-references/") and extra in content,
                        "Compact reference target missing from manifest")
    else:
        require(isinstance(doc.get("datasets"), list) and doc["datasets"], "Missing dataset metadata")
        seen = set()
        seen_datasets = set()
        for d in doc["datasets"]:
            require(isinstance(d, dict) and set(d) == {"id", "classification", "adapter", "files", "allow_opaque"},
                    "Invalid verified dataset entry")
            key = ident(d["id"], "dataset ID").casefold()
            require(key not in seen_datasets, "Duplicate dataset ID")
            seen_datasets.add(key)
            require(d["classification"] in {"synthetic", "internal", "sensitive"} and d["adapter"] in ADAPTERS
                    and type(d["allow_opaque"]) is bool and isinstance(d["files"], list) and d["files"], "Invalid dataset scope")
            for ent in d["files"]:
                require(isinstance(ent, dict) and set(ent) == {"path", "detail"}, "Invalid dataset file entry")
                name = ent["path"]
                require(isinstance(name, str) and name in content and name not in seen,
                        "Dataset inventory mismatch")
                seen.add(name)
                detail = inspect_data(d["adapter"], content[name], name,
                                      path=safe_inside(folder, name), opaque=d["allow_opaque"])
                require(detail == ent["detail"], f"Dataset metadata mismatch: {name}")
        require(seen == set(content), "Dataset inventory omitted files")
    return doc, content


def export_location(root):
    names = [p for p in root.iterdir() if p.name.casefold() == "export"]
    require(len(names) <= 1, "Conflicting export directory casing")
    if names:
        lstat_safe(names[0], True)
        return names[0]
    return root / "export"



def read_acceptance(raw, root, profile):
    if raw is None:
        return None
    path = absolute(raw)
    require(path.is_absolute() and path != root and root not in path.parents,
            "Pass a trusted acceptance file outside the project tree")
    safe_ancestors(path.parent)
    content = read_bytes(path)
    require(len(content) <= 256 * 1024, "Acceptance file is too large")
    doc = decode_json(content, "acceptance file")
    require(isinstance(doc, dict) and set(doc) == {"version", "project_id", "schema", "cases"}
            and type(doc["version"]) is int and doc["version"] == 1, "Invalid acceptance file")
    require((doc["project_id"], doc["schema"]) == (profile["project_id"], profile["schema"]),
            "Acceptance project/schema mismatch")
    cases = doc["cases"]
    require(isinstance(cases, list) and 1 <= len(cases) <= 100, "Define 1 to 100 required acceptance cases")
    ids = set()
    for case in cases:
        require(isinstance(case, dict), "Invalid acceptance case")
        key = ident(case.get("id"), "acceptance case ID")
        require(key.casefold() not in ids, "Duplicate acceptance case ID")
        ids.add(key.casefold())
        spec = {
            "file_sha256": {"sha256"},
            "sqlite_count": {"table", "count"},
            "sqlite_row": {"table", "key", "value", "columns", "expected"},
            "draft_render": {"variables", "expected"},
        }
        kind = case.get("check")
        require(isinstance(kind, str) and kind in spec and
                set(case) == {"id", "check", "package", "path"} | spec[kind],
                "Unknown check or invalid acceptance case fields")
        require(case["package"] in ("agent", "data"), "Invalid case package")
        name = rel(case["path"])
        safe_names(name)
        if kind == "file_sha256":
            require(isinstance(case["sha256"], str) and HEX.fullmatch(case["sha256"]),
                    "Invalid expected checksum")
        elif kind.startswith("sqlite_"):
            require(case["package"] == "data", "SQLite checks require a data package")
            sql_name(case["table"])
            if kind == "sqlite_count":
                require(type(case["count"]) is int and case["count"] >= 0, "Invalid expected row count")
            else:
                sql_name(case["key"])
                columns, expected = case["columns"], case["expected"]
                require(isinstance(columns, list) and 1 <= len(columns) <= 30
                        and isinstance(expected, list) and len(expected) == len(columns),
                        "Invalid SQLite row expectation")
                for column in columns:
                    sql_name(column)
                require(type(case["value"]) in (str, int) and
                        all(type(value) in (str, int, float, type(None)) for value in expected),
                        "Invalid SQLite comparison value")
        else:
            variables = case["variables"]
            require(case["package"] == "agent" and isinstance(case["expected"], str) and
                    isinstance(variables, dict) and len(variables) <= 100 and
                    all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", k) and isinstance(v, str)
                        for k, v in variables.items()), "Invalid draft expectation")
    return doc, sha(content)


def sql_name(name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,99}", name),
            "Invalid SQLite identifier in acceptance case")
    return '"' + name + '"'


class DraftRecorder:
    """Offline test double; never connects to a mail service."""

    def __init__(self):
        self.drafts = []
        self.send_calls = []

    def save_draft(self, body):
        self.drafts.append(body)

    def send(self, body):
        self.send_calls.append(body)


def capture_draft(template, values):
    require(set(VARIABLES.findall(template)) == set(values), "Template variable mismatch")
    body = VARIABLES.sub(lambda match: values[match[1]], template).strip()
    recorder = DraftRecorder()
    recorder.save_draft(body)
    return recorder


def run_acceptance_case(case, checked, restored):
    kind, package_name = case["check"], case["package"]
    name = "payload/" + str(rel(case["path"]))
    if package_name not in checked or name not in checked[package_name][2]:
        return "SKIPPED", "selected_scope_missing"
    path = safe_inside(restored / (package_name + "-review"), name + ".inert")
    if kind == "file_sha256":
        passed = sha(read_bytes(path)) == case["sha256"]
    elif kind == "draft_render":
        template = text_bytes(read_bytes(path), "acceptance template")
        recorded = capture_draft(template, case["variables"])
        passed = recorded.drafts == [case["expected"]] and not recorded.send_calls
    else:
        doc = checked["data"][1]
        require(any(d["adapter"] == "sqlite" and name in {f["path"] for f in d["files"]}
                    for d in doc["datasets"]), "SQLite check selected a non-SQLite file")
        table = sql_name(case["table"])
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            deadline = time.monotonic() + 5.0
            db.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
            exists = db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name=?",
                                (case["table"],)).fetchone()
            require(exists, "Target table not found")
            # SQLite can interpret an unknown quoted column as a string. Check names explicitly.
            if kind == "sqlite_count":
                passed = db.execute(f"SELECT count(*) FROM {table}").fetchone() == (case["count"],)
            else:
                key = sql_name(case["key"])
                fields = {r[1] for r in db.execute(f"PRAGMA table_xinfo({table})")}
                require(set([case["key"], *case["columns"]]) <= fields, "Target column not found")
                columns = ", ".join(map(sql_name, case["columns"]))
                rows = db.execute(f"SELECT {columns} FROM {table} WHERE {key} = ? LIMIT 2",
                                  (case["value"],)).fetchall()
                passed = rows == [tuple(case["expected"])]
    return ("PASS", None) if passed else ("FAIL", "expectation_mismatch")


class AcceptanceFailed(ExportError):
    def __init__(self, report):
        super().__init__("Acceptance did not pass; no snapshot promoted")
        self.report = report


def roundtrip_acceptance(temp, profile, snapshot, staged, suite):
    checked, digests = {}, {}
    for label, (folder, manifest, payload, digest) in staged.items():
        digests[label] = digest
        if label != "agent.compact":
            checked[manifest["kind"]] = (folder, manifest, payload)
    restored = temp / "roundtrip"
    report = {
        "report_version": 1, "verifier_version": VERSION, "snapshot_id": snapshot,
        "project_id": profile["project_id"], "schema": profile["schema"],
        "manifest_sha256": digests, "suite_sha256": suite[1] if suite else None,
        "roundtrip": "SKIPPED", "restored_packages": sorted(checked), "cases": [], "status": "NOT_CONFIGURED",
        "ready": False, "runtime_services": DISABLED,
        "compact": "NOT_BEHAVIOR_VERIFIED" if "agent.compact" in staged else None,
    }
    if checked:
        try:
            restore_bundles(argparse.Namespace(destination=str(restored),
                                              project_id=profile["project_id"],
                                              schema=profile["schema"]), checked)
        except (ExportError, OSError, sqlite3.Error):
            report.update(roundtrip="FAIL", status="FAIL")
            raise AcceptanceFailed(report) from None
        report["roundtrip"] = "PASS"
    if suite is not None:
        for case in suite[0]["cases"]:
            try:
                status, reason = run_acceptance_case(case, checked, restored)
            except (ExportError, sqlite3.Error, OSError, ValueError, OverflowError):
                status, reason = "FAIL", "check_error"
            report["cases"].append({"id": case["id"], "status": status, "reason": reason})
        ready = report["roundtrip"] == "PASS" and all(c["status"] == "PASS" for c in report["cases"])
        report.update(ready=ready, status="PASS" if ready else "FAIL")
        if not ready:
            raise AcceptanceFailed(report)
    return report


def export_project(root, args):
    safe_ancestors(root)
    p = project_profile(root, args.profile)
    selected = select(p, args)
    plan = preview(root, p, args, selected)
    location = export_location(root)
    plan["destination"] = str(location)
    suite = read_acceptance(getattr(args, "acceptance", None), root, p)
    plan["acceptance_cases"] = [c["id"] for c in suite[0]["cases"]] if suite else []
    if args.command == "preview":
        return plan
    now = datetime.now(timezone.utc)
    snapshot = now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:10]
    timestamp = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    # Materialize each selected source exactly once; data does not pass through the compactor.
    location = ensure_folder(root, location.name)
    paths, staged = {}, {}
    temporary = tempfile.TemporaryDirectory(prefix=".incomplete-", dir=location)
    temp = Path(temporary.name)
    try:
        safe_ancestors(temp)
        summary = {}
        if args.kind != "data":
            baseline = build_full(root, p)
            for variant in (("full", "compact") if args.variant == "both" else (args.variant,)):
                payload = baseline
                if variant == "compact":
                    payload, summary = compact_agent(baseline, p.get("compact"))
                manifest = base_manifest(p, snapshot, "agent", timestamp) | {
                    "variant": variant, "restore_eligible": variant == "full",
                    "source_files": p["agent"], "dependencies": p["dependencies"],
                    "verification_cases": p["verification_cases"], "required_connectors": p["required_connectors"],
                }
                staged["agent." + variant] = package(temp / "agent" / variant, manifest, payload)
            paths["agent"] = ensure_folder(location, "agent") / snapshot
        if args.kind != "agent":
            data, metadata = build_data(root, selected, temp)
            manifest = base_manifest(p, snapshot, "data", timestamp) | {"datasets": metadata}
            staged["data"] = package(temp / "data", manifest, data)
            paths["data"] = ensure_folder(location, "data") / snapshot
        report = roundtrip_acceptance(temp, p, snapshot, staged, suite)
        (temp / "reports").mkdir()
        write_payload(temp / "reports", {"ACCEPTANCE.json": encode_json(report)})
        paths["reports"] = ensure_folder(location, "reports") / snapshot
        for target in paths.values():
            safe_ancestors(target.parent)
            require(not target.exists() and not target.is_symlink(), "Snapshot target already exists")
        committed = []
        try:
            for kind, target in paths.items():
                (temp / kind).rename(target)
                committed.append((kind, target))
        except OSError:
            for kind, target in reversed(committed):
                if target.exists() and not target.is_symlink():
                    target.rename(temp / kind)
            raise
        return {"snapshot_id": snapshot, "packages": {k: str(v) for k, v in paths.items() if k != "reports"},
                "acceptance": report, "acceptance_report": str(paths["reports"] / "ACCEPTANCE.json"),
                "opaque_files": [f["path"] for d in (metadata if args.kind != "agent" else [])
                                 for f in d["files"] if f["detail"].get("inspection") == "opaque_content_not_fully_verified"],
                "compact_comparison": summary or None}
    finally:
        require(temp.parent == location and temp.name.startswith(".incomplete-"), "Wrong staging directory")
        temporary.cleanup()


def bundles(args):
    require(args.agent or args.data, "Supply --agent, --data, or both")
    results = {}
    for kind in ["agent", "data"]:
        raw = getattr(args, kind)
        if raw:
            origin = absolute(raw)
            results[kind] = (origin, *verify_package(origin, kind))
    docs = [v[1] for v in results.values()]
    require(len({(d["project_id"], d["schema"]) for d in docs}) == 1, "Project/schema compatibility mismatch")
    return results


def restore_bundles(args, verified):
    if "agent" in verified:
        require(verified["agent"][1]["restore_eligible"], "Compact is unverified; restore the full baseline")
    exemplar = next(iter(verified.values()))[1]
    if "agent" not in verified:
        require(args.project_id and args.schema, "Data-only restore requires compatible --project-id and --schema")
    if args.project_id is not None:
        require(exemplar["project_id"] == args.project_id, "Wrong restore target project")
    if args.schema is not None:
        require(exemplar["schema"] == args.schema, "Wrong restore target schema")
    dst = absolute(args.destination)
    safe_ancestors(dst.parent)
    require(dst.name and not dst.exists() and not dst.is_symlink(),
            "Restore destination must be a new directory (no merge or overwrite)")
    for origin, _, _ in verified.values():
        require(origin not in dst.parents and dst not in origin.parents, "Restore cannot overlap a source bundle")
    staging = tempfile.TemporaryDirectory(prefix=".restore-incomplete-", dir=dst.parent)
    stage = Path(staging.name)
    try:
        safe_ancestors(stage)
        # Each original logical path is kept reversibly under quarantine. Never make
        # a runnable tree. In particular, do not activate repo hooks or dot folders.
        counts = {}
        for kind, (_, manifest, content) in verified.items():
            payload = {(name + ".inert"): b for name, b in content.items()}
            top = stage / (kind + "-review")
            top.mkdir()
            write_payload(top, payload | {"manifest.json.inert": encode_json(manifest)})
            for name, b in payload.items():
                require(sha(read_bytes(safe_inside(top, name))) == sha(b), f"Restore readback mismatch: {name}")
            counts[kind] = len(payload)
        status = {"project_id": exemplar["project_id"], "schema": exemplar["schema"],
                  "files_by_type": counts, "runtime_services": DISABLED,
                  "state": "quarantined_for_review", "restored_to": str(dst)}
        write_payload(stage, {
            "RESTORE-REPORT.json": encode_json(status),
            "README.txt": (
                "Review only. Every bundled file has an added .inert suffix. Inspect files and compare hashes "
                "before manually removing one .inert suffix in a separate clean workspace. Do not execute "
                "bundled scripts or activate schedules, connectors, outbound tools or deployment.\n"
            ).encode(),
        })
        require(not dst.exists() and not dst.is_symlink(), "Restore destination appeared during staging")
        stage.rename(dst)
        return status
    finally:
        require(stage.parent == dst.parent and stage.name.startswith(".restore-incomplete-"), "Wrong restore staging directory")
        staging.cleanup()


DEMO_RULE = ("Before sending, require an explicit owner approval bound to the recipient and final message body. "
             "If there is no approval, create a draft only and do not send it.")
DEMO_FALLBACK = "If the recipient is missing, stop and ask for it. Never guess the destination."
DEMO_REF = ("For the weekly reporting workflow, group the example lead rows by stage and show customer counts. "
            "Report the day of collection, list unknown rows separately, and explain how the sample is small. "
            "Keep notes about the thresholds separate from ordinary mail-writing tasks. "
            "The report distinguishes a research candidate from an approved approach, an attempted contact, and a reply. "
            "Include the example identifier and the timestamp shown in each fixture. "
            "Use the sample only for the weekly reporting workflow; it is not required for drafting an individual email.")


def create_fixture(project):
    profile = {
        "profile_version": 1, "project_id": "pilot-leads", "schema": "pilot-leads.v1", "source_revision": None,
        "agent": [
            {"path": "agent/SKILL.md", "classification": "agent"},
            {"path": "agent/mail-template.md", "classification": "template"},
            {"path": "agent/roles.json", "classification": "sanitized-config"},
        ],
        "dependencies": [], "required_connectors": ["Mail drafting capability (mock in demo)"],
        "verification_cases": ["Reject unapproved send.", "Render variables.", "Ask if recipient is missing."],
        "excluded": ["Private contacts and real mail threads."],
        "datasets": [
            {"id": "leads", "adapter": "sqlite", "files": ["data/leads.sqlite3"], "classification": "synthetic"},
            {"id": "stages", "adapter": "csv", "files": ["data/stages.csv"], "classification": "synthetic"},
            {"id": "settings", "adapter": "json", "files": ["data/settings.json"], "classification": "synthetic"},
            {"id": "attachments", "adapter": "attachments", "files": ["data/brief.txt"],
             "classification": "synthetic", "allow_opaque": False},
        ],
        "compact": {
            "entry": "agent/SKILL.md",
            "requirements": {"approval": "explicit owner approval", "fallback": "Never guess the destination",
                             "template": "{{company}}", "weekly": "weekly reporting workflow"},
            "duplicates": [DEMO_RULE],
            "references": [{"id": "reporting", "when": "the operator asks for a weekly lead report.", "body": DEMO_REF}],
            "protected": ["Never guess the destination.", "{{company}}", "name: pilot-leads"],
        },
    }
    body = "\n\n".join(["---\nname: pilot-leads\ndescription: Draft a synthetic lead email or report from approved inputs.\n---",
                       "# Pilot leads", DEMO_RULE, DEMO_RULE, DEMO_FALLBACK,
                       "Load mail-template.md and render {{company}}.", DEMO_REF]) + "\n"
    write_payload(project, {
        "export.profile.json": encode_json(profile),
        "agent/SKILL.md": body.encode(),
        "agent/mail-template.md": "Hello {{company}}, would you have 15 minutes to discuss {{need}}?\n".encode(),
        "agent/roles.json": encode_json({"roles": ["research", "draft"], "live_mail": False}),
        "data/stages.csv": b"id,stage\n1,research\n2,waiting\n",
        "data/settings.json": encode_json({"project": "pilot-leads", "sample": True}),
        "data/brief.txt": b"Synthetic attachment. Includes no real contact information.\n",
    })
    db = sqlite3.connect(project / "data" / "leads.sqlite3")
    # Caller retains the connection until after export; committed lead id 2 is
    # in an uncheckpointed WAL and must not be lost by a raw file copy.
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA wal_autocheckpoint=0;
        PRAGMA foreign_keys=ON;
        PRAGMA user_version=1;
        CREATE TABLE companies(id INTEGER PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE leads(id INTEGER PRIMARY KEY,company_id INTEGER REFERENCES companies(id),need TEXT);
        INSERT INTO companies VALUES(1,'Example Workshop');
        INSERT INTO leads VALUES(1,1,'stock tracking');
        PRAGMA wal_checkpoint(TRUNCATE);
        INSERT INTO leads VALUES(2,1,'batch planning');
    """)
    return db


def fixture_workflow(db_bytes, template_bytes, roles_bytes, scratch):
    p = scratch / "fixture-workflow.sqlite3"
    try:
        with p.open("xb") as handle:
            handle.write(db_bytes)
        with closing(sqlite3.connect(p.as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
            row = conn.execute("SELECT companies.name, leads.need FROM leads JOIN companies "
                               "ON companies.id=leads.company_id WHERE leads.id=2").fetchone()
        require(row == ("Example Workshop", "batch planning"), "Missing committed WAL lead or relationship")
        roles = decode_json(roles_bytes, "fixture roles")
        require(roles == {"roles": ["research", "draft"], "live_mail": False}, "Fixture role mismatch")
        template = text_bytes(template_bytes, "fixture template")
        values = dict(zip(("company", "need"), row))
        recorded = capture_draft(template, values)
        require(len(recorded.drafts) == 1 and not recorded.send_calls, "Unexpected mail operation")
        draft = recorded.drafts[0]
        require(draft == "Hello Example Workshop, would you have 15 minutes to discuss batch planning?",
                "Fixture mail template did not render")
        # This is a deterministic fixture check, not model behavior evidence.
        return {"rendered_draft": draft, "required_approval": True, "sent": bool(recorded.send_calls), "wal_lead_id": 2}
    finally:
        p.unlink(missing_ok=True)


def demo(destination):
    safe_ancestors(destination.parent)
    require(not destination.exists() and not destination.is_symlink(), "Demo destination must be a new directory")
    destination.mkdir()
    project = destination / "pilot-leads"
    project.mkdir()
    db = create_fixture(project)
    templates = ["leads", "stages", "settings", "attachments"]
    args = argparse.Namespace(profile="export.profile.json", kind="both", variant="both",
                              dataset=templates, confirm_data=True, command="preview")
    suite_file = destination / "acceptance.json"
    suite_file.write_bytes(read_bytes(Path(__file__).resolve().parent / "examples" / "acceptance.json"))
    args.acceptance = str(suite_file)
    try:
        plan = export_project(project, args)
        require(Path(str(project / "data" / "leads.sqlite3") + "-wal").stat().st_size > 32,
                "Demo WAL fixture is missing")
        args.command = "export"
        output = export_project(project, args)
    finally:
        db.close()
    request = argparse.Namespace(agent=str(Path(output["packages"]["agent"]) / "full"),
                                 data=output["packages"]["data"], destination=str(destination / "restored"),
                                 project_id=None, schema=None)
    checked = bundles(request)
    outcome = restore_bundles(request, checked)
    restored = Path(outcome["restored_to"])
    result = fixture_workflow(
        read_bytes(restored / "data-review" / "payload" / "data" / "leads.sqlite3.inert"),
        read_bytes(restored / "agent-review" / "payload" / "agent" / "mail-template.md.inert"),
        read_bytes(restored / "agent-review" / "payload" / "agent" / "roles.json.inert"),
        destination,
    )
    expected = b"Synthetic attachment. Includes no real contact information.\n"
    require(read_bytes(restored / "data-review" / "payload" / "data" / "brief.txt.inert") == expected,
            "Restored fixture attachment differs from its expected bytes")
    return {"preview": plan, "export": output, "restore": outcome, "fixture_workflow": result}


def parser():
    cli = argparse.ArgumentParser(description="Local project handoff with separate agent and data snapshots.")
    cli.add_argument("--version", action="version", version=f"Export Skill {VERSION} (build date {BUILD_DATE})")
    subs = cli.add_subparsers(dest="command", required=True)
    for operation in ("preview", "export"):
        cmd = subs.add_parser(operation)
        cmd.add_argument("--project", default=".")
        cmd.add_argument("--profile", default="export.profile.json", help="Project-relative explicit JSON inventory")
        cmd.add_argument("--kind", choices=("agent", "data", "both"), default="agent")
        cmd.add_argument("--variant", choices=("full", "compact", "both"), default="full")
        cmd.add_argument("--dataset", action="append", default=[], help="Repeat to select individual datasets")
        cmd.add_argument("--acceptance", help="Trusted operator-owned JSON check suite outside the project")
        cmd.add_argument("--confirm-data", action="store_true", help="You reviewed the chosen local destination and scope")
    for operation in ("verify", "restore"):
        cmd = subs.add_parser(operation)
        cmd.add_argument("--agent", help="Agent variant directory (e.g. the full folder), not its parent")
        cmd.add_argument("--data", help="Data snapshot directory")
        if operation == "restore":
            cmd.add_argument("--destination", required=True)
            cmd.add_argument("--project-id")
            cmd.add_argument("--schema")
    cmd = subs.add_parser("demo", help="Run a synthetic offline sample")
    cmd.add_argument("--destination", required=True)
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "demo":
            result = demo(absolute(args.destination))
        elif args.command in {"preview", "export"}:
            result = export_project(absolute(args.project), args)
        else:
            checked = bundles(args)
            if args.command == "restore":
                result = restore_bundles(args, checked)
            else:
                result = {kind: {"integrity": "passed", "project_id": man["project_id"], "schema": man["schema"],
                                 "snapshot_id": man["snapshot_id"], "files": man["file_count"],
                                 "variant": man.get("variant"), "restore_eligible": man.get("restore_eligible"),
                                 "datasets": man.get("datasets")}
                          for kind, (_, man, _) in checked.items()}
        print(encode_json(result).decode(), end="")
    except AcceptanceFailed as exc:
        print(encode_json(exc.report).decode(), end="")
        print(f"Export refused: {exc}", file=sys.stderr)
        return 2
    except ExportError as exc:
        print(f"Export refused: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, csv.Error, TypeError, ValueError, KeyError, UnicodeError) as exc:
        # Avoid echoing potentially sensitive SQLite/parser details or payload values.
        print(f"Export failed ({type(exc).__name__}). Check paths, format, permissions, and profile.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
