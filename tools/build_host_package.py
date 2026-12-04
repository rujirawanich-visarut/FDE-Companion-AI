# SPDX-License-Identifier: AGPL-3.0-only
"""Build a new host workspace/package. No installs, network, overwrite or deletion."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("codex", "antigravity", "copilot")
ANTIGRAVITY_RULE_LIMIT = 24_576
ANTIGRAVITY_CORE_RULES = (
    (
        "core/fde-working-method.md",
        ".agents/rules/fde-working-method.md",
        "Apply for FDE work-practice discovery, field checks, pilot feedback, or returning real-world evidence to design.",
    ),
    (
        "core/epistemic-contract.md",
        ".agents/rules/epistemic-contract.md",
        "Apply when evidence status, source snapshots, missing data, or human decision authority materially affect a conclusion or action.",
    ),
    (
        "core/routing-and-handoffs.md",
        ".agents/rules/routing-and-handoffs.md",
        "Apply for composite multi-capability work, cross-skill disambiguation, or preparing a handoff for another recipient or fresh chat.",
    ),
)


def antigravity_rule_bytes(source_bytes: bytes, description: str) -> bytes:
    """Wrap a core contract with valid Antigravity model_decision YAML frontmatter at line 1."""
    body = source_bytes.decode("utf-8").lstrip("\ufeff")
    frontmatter = f"---\ntrigger: model_decision\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n"
    data = (frontmatter + body).encode("utf-8")
    if len(data) > ANTIGRAVITY_RULE_LIMIT:
        raise ValueError(f"Antigravity rule exceeds {ANTIGRAVITY_RULE_LIMIT}-byte limit ({len(data)} bytes)")
    return data


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def license_for(path: str) -> dict:
    if path.startswith("LICENSES/"):
        return {"treatment": "license-text", "license_text": Path(path).stem}
    if path == "skills/polymath-cartographer/NOTICE.txt":
        return {"license": "MIT", "treatment": "retained upstream notice"}
    if path == "NOTICE.txt":
        return {"license": "MIT AND CC-BY-SA-4.0", "treatment": "project notice with retained upstream text"}
    if path.endswith("/NOTICE.txt") or path == "PROJECT-NOTICE.txt":
        return {"license": "MIT AND CC-BY-SA-4.0", "treatment": "retained notice"}
    if path in {"README.md", "LICENSE.md", "CONTRIBUTING.md", "HOST.md", "license-map.json"} or path.startswith("docs/") or (path.startswith("adapters/") and path.endswith("README.md")):
        return {"license": "CC-BY-SA-4.0", "treatment": "explanatory documentation"}
    return {"license": "AGPL-3.0-only", "treatment": "runtime, operational fixture or development code"}


def checked_file(root: Path, relative: str) -> Path:
    path = root / relative
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Invalid/missing source: {relative}")
    return path


def runtime_inputs(root: Path, catalog: dict) -> dict[str, bytes]:
    approved = {item["path"] for item in json.loads(checked_file(root, "license-map.json").read_text(encoding="utf-8"))["files"]}
    paths = {"HARNESS.md", "LICENSE.md", "NOTICE.txt", "docs/BASELINE_PROVENANCE.json"}
    paths.update(p.relative_to(root).as_posix() for p in (root / "core").rglob("*") if p.is_file())
    paths.update(p.relative_to(root).as_posix() for p in (root / "LICENSES").glob("*.txt"))
    for skill in catalog["skills"]:
        entry = checked_file(root, skill["entrypoint"])
        for p in entry.parent.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts:
                paths.add(p.relative_to(root).as_posix())
    unlisted = paths - approved
    if unlisted:
        raise ValueError(f"Runtime source not in selected inventory: {sorted(unlisted)}")
    return {p: checked_file(root, p).read_bytes() for p in sorted(paths)}


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def zip_bytes(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            if name.startswith("/") or ".." in Path(name).parts:
                raise ValueError(f"Unsafe archive member: {name}")
            info = zipfile.ZipInfo(name, (2026, 12, 4, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return buffer.getvalue()


def bundled_skill(files: dict[str, bytes], common: dict[str, bytes], origins: dict[str, str]) -> bytes:
    result = dict(files)
    for name, data in common.items():
        if name == "NOTICE.txt" and name in result:
            result["PROJECT-NOTICE.txt"] = data
        else:
            result.setdefault(name, data)
    licenses = []
    for name in sorted(result):
        source = origins.get(name, name)
        licenses.append({"path": name, "source_path": source, **license_for(source)})
    licenses.append({"path": "license-map.json", **license_for("license-map.json")})
    result["license-map.json"] = json_bytes({"scope": "this skill archive", "files": licenses})
    body = result["SKILL.md"].decode("utf-8")
    if len(body) >= 20_000:
        raise ValueError("Copilot skill instructions must be below 20,000 characters")
    archive = zip_bytes(result)
    if len(archive) > 50_000_000:
        raise ValueError("Copilot skill ZIP exceeds the documented 50 MB package limit")
    return archive


def build(host: str, destination: Path, root: Path = ROOT) -> dict:
    if host not in HOSTS:
        raise ValueError(f"Unknown host: {host}")
    root = root.resolve()
    dest = destination.resolve()
    if dest == root or root.is_relative_to(dest):
        raise ValueError("Output cannot be the source repository or its ancestor")
    if dest.is_relative_to(root) and not dest.is_relative_to(root / "dist"):
        raise ValueError("Output inside source is allowed only under dist/")
    if dest.exists():
        raise FileExistsError(f"Refusing to overwrite existing destination: {dest}")
    catalog = json.loads(checked_file(root, "catalog.json").read_text(encoding="utf-8"))
    inputs = runtime_inputs(root, catalog)
    profile = json.loads(checked_file(root, f"adapters/{host}/profile.json").read_text(encoding="utf-8"))
    output: dict[str, bytes] = {}
    bindings = deepcopy(catalog)
    version = checked_file(root, "VERSION").read_text(encoding="utf-8").strip()
    common = {p: data for p, data in inputs.items() if p.startswith("LICENSES/") or p in {"LICENSE.md", "NOTICE.txt", "docs/BASELINE_PROVENANCE.json"}}
    if host in {"codex", "antigravity"}:
        for path, data in inputs.items():
            target = ".agents/" + path if path.startswith("skills/") else path
            output[target] = data
        for skill in bindings["skills"]:
            skill["entrypoint"] = ".agents/" + skill["entrypoint"]
        start = "Read HARNESS.md and apply it to this FDE Companion task. Use catalog.json to locate selected skills; begin from my case and preserve evidence, exceptions and human authority."
        if host == "codex":
            output["AGENTS.md"] = checked_file(root, "adapters/codex/AGENTS.md").read_bytes()
            host_text = f"# Codex workspace\n\nOpen this fresh workspace in codex. Use this activation prompt:\n\n> {start}\n\nSkills are under .agents/skills. Resolve actual resources/tools in the host. No global configuration was changed. Native discovery and conversational behavior have not been tested by this build. Do not use evaluation answers as input.\n"
        else:
            agents_bytes = checked_file(root, "adapters/antigravity/AGENTS.md").read_bytes()
            if len(agents_bytes) > ANTIGRAVITY_RULE_LIMIT:
                raise ValueError(f"Antigravity AGENTS.md exceeds {ANTIGRAVITY_RULE_LIMIT}-byte limit ({len(agents_bytes)} bytes)")
            output["AGENTS.md"] = agents_bytes
            for src_path, rule_target, description in ANTIGRAVITY_CORE_RULES:
                output[rule_target] = antigravity_rule_bytes(inputs[src_path], description)
            host_text = f"# Antigravity workspace\n\nOpen this fresh workspace in Antigravity (App, CLI `agy`, or IDE) and start directly with your case.\n\nAuto-load layout included:\n- `AGENTS.md`: always-on workspace stance, direct-first restraint, and single-primary-skill routing.\n- `.agents/rules/*.md`: three `trigger: model_decision` progressive rules for working method, epistemic contract, and handoffs.\n- `.agents/skills/*`: seven bounded skills with explicit negative routing boundaries.\n\nOptional manual activation prompt (if you want to force loading explicitly):\n\n> {start}\n\nResolve actual resources/tools in the host. No global configuration was changed. Native discovery and conversational behavior have not been tested by this build. Do not use evaluation answers as input.\n"
    else:
        bindings["mode"] = "native_inventory"
        if len(bindings["skills"]) + 1 > 8:
            raise ValueError("Copilot Agent Builder package needs more than eight skill slots")
        for skill in bindings["skills"]:
            skill["entrypoint"] = None
            skill["native_skill_name"] = skill["id"]
        common_catalog = json_bytes(bindings)
        for skill in catalog["skills"]:
            prefix = str(Path(skill["entrypoint"]).parent).replace("\\", "/") + "/"
            files = {p[len(prefix):]: data for p, data in inputs.items() if p.startswith(prefix)}
            origins = {p[len(prefix):]: p for p in inputs if p.startswith(prefix)}
            output[f"skill_zips/{skill['id']}.zip"] = bundled_skill(files, common, origins)
        core_files = {p: data for p, data in inputs.items() if p == "HARNESS.md" or p.startswith("core/")}
        core_files["SKILL.md"] = checked_file(root, "adapters/copilot/core-skill.md").read_bytes()
        core_files["catalog.json"] = common_catalog
        output["skill_zips/fde-companion-core.zip"] = bundled_skill(core_files, common, {})
        instructions = inputs["HARNESS.md"].decode("utf-8")
        instructions = re.sub(r"\[([^]]+)\]\((core/[^)]+)\)", r"\1 (in the fde-companion-core skill resources)", instructions)
        instructions += "\nThe core resource skill contains HARNESS.md, core references and catalog.json. Resolve other capabilities by their native skill names, not a repository filesystem path. Use the host's actual enabled tools and inventory.\n"
        instructions = re.sub(r"<!--.*?-->\s*", "", instructions, flags=re.S)
        if len(instructions) > 8_000:
            raise ValueError("Generated agent instructions exceed this adapter's conservative 8,000-character budget")
        output["agent-instructions.txt"] = instructions.encode("utf-8")
        output.update(common)
        host_text = "# Copilot Agent Builder candidate\n\nCreate a candidate agent through the actual supported interface. Use agent-instructions.txt and review/upload the eight separate skill_zips/*.zip packages, including fde-companion-core. Each skill ZIP has SKILL.md at its root. Do not upload this entire folder as one skill or add evaluation answers as knowledge. Verify tenant availability, permissions, resource access and actual tools before relying on behavior. This build performed no upload or host trial.\n"
    output["catalog.json"] = json_bytes(bindings)
    output["HOST.md"] = host_text.encode("utf-8")
    output["host-profile.json"] = json_bytes(profile)
    license_entries = []
    for p in sorted(set(output) | {"license-map.json", "PACKAGE_MANIFEST.json"}):
        treatment = {"treatment": "archive; per-member licenses in its internal license-map.json"} if p.endswith(".zip") else license_for(p[8:] if p.startswith(".agents/") else p)
        license_entries.append({"path": p, **treatment})
    output["license-map.json"] = json_bytes({"scope": "this generated package", "files": license_entries})
    manifest = {"schema_version": "1.0", "version": version, "host": host, "status": "BUILT_LOCALLY_HOST_TRIAL_NOT_RUN", "sources": profile["official_sources"], "files": [{"path": p, "bytes": len(data), "sha256": digest(data)} for p, data in sorted(output.items())]}
    output["PACKAGE_MANIFEST.json"] = json_bytes(manifest)
    # No output mutation occurs until all source/shape checks above have succeeded.
    dest.mkdir(parents=True, exist_ok=False)
    for path, data in sorted(output.items()):
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return {"host": host, "version": version, "destination": str(dest), "files": len(output), "host_trial": "NOT_RUN"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=HOSTS)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = build(args.host, args.output)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.exit(2, f"Build rejected: {error}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
