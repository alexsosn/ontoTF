"""Generate a read-only, lossless Pages projection of the XML mapping catalog.

No ontology claims, observed frequencies, or labels are inferred here.
The source commit is supplied by the caller; use a clean checkout in CI.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

from ontotf.xml_mappings import Mapping, MappingCatalog
from scripts.pages.scoped_progress import ontology

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = 1
SELECTOR_FIELDS = ("corpus", "corpus_version", "kind", "node", "feature",
                   "value", "from_node", "to_node")


def encode(value):
    """Stable UTF-8 bytes; no normalization of native codes or IRIs."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def stable_id(prefix, key):
    return prefix + "-" + digest(key)


def put_unique(index, key, value):
    if key in index and index[key] != value:
        raise ValueError(f"Conflicting explorer identity: {key}")
    index[key] = value


def build_catalog(directory, source_commit):
    """Project every validated mapping, including negative dispositions.

    Map indices refer to one-based map element order, not source line numbers.
    A null corpus version is the loader's wildcard; it is not a new version.
    A null target is never included in the target registry.
    """
    if not isinstance(source_commit, str) or not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise ValueError("A full lowercase source commit SHA is required")
    directory = Path(directory)
    catalog = MappingCatalog(directory)
    selectors, assertions, targets, versions = {}, {}, {}, {}
    sources = []
    for corpus in catalog.list_corpora():
        filename = corpus + ".xml"
        path = "src/ontotf/mappings/" + filename
        raw = (directory / filename).read_bytes()
        rows = catalog.load(corpus)
        # Catch file mutation during projection rather than publishing mixed evidence.
        if (directory / filename).read_bytes() != raw:
            raise ValueError(f"Source changed while reading {filename}")
        sources.append({"corpus": corpus, "path": path,
                        "sha256": hashlib.sha256(raw).hexdigest(),
                        "assertions": len(rows)})
        for index, row in enumerate(rows, start=1):
            identity = {field: getattr(row, field) for field in SELECTOR_FIELDS}
            selector_id = stable_id("s", [identity[f] for f in SELECTOR_FIELDS])
            put_unique(selectors, selector_id, {"id": selector_id, **identity})
            version_id = stable_id("v", [row.corpus, row.corpus_version])
            put_unique(versions, version_id, {"id": version_id, "corpus": row.corpus,
                                              "corpus_version": row.corpus_version,
                                              "source": row.source})
            assertion_id = stable_id("a", [selector_id, row.relation, row.target])
            if assertion_id in assertions:
                raise ValueError(f"Duplicate explorer assertion: {assertion_id}")
            assertions[assertion_id] = {
                "id": assertion_id, "selector_id": selector_id,
                "source": row.source, "relation": row.relation, "target": row.target,
                "evidence": row.evidence, "note": row.note,
                "locator": {"path": path, "commit": source_commit, "map_index": index},
            }
            if row.target is not None:
                put_unique(targets, row.target,
                           {"iri": row.target, "ontology": ontology(row.target),
                            "metadata_status": "not_collected"})
    counts = {"corpora": len(sources), "versions": len(versions),
              "selectors": len(selectors), "assertions": len(assertions),
              "targets": len(targets)}
    return {
        "manifest": {"schema_version": SCHEMA_VERSION, "source_commit": source_commit,
                     "catalog_digest": digest(sources), "counts": counts, "sources": sources},
        "corpus_versions": [versions[k] for k in sorted(versions)],
        "selectors": [selectors[k] for k in sorted(selectors)],
        "assertions": [assertions[k] for k in sorted(assertions)],
        "targets": [targets[k] for k in sorted(targets)],
    }


def restore(data):
    """Reconstruct Mapping rows for round-trip tests (not an alternate loader)."""
    if data["manifest"]["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported explorer schema")
    selectors = {s["id"]: s for s in data["selectors"]}
    for assertion in data["assertions"]:
        selector = selectors[assertion["selector_id"]]
        yield Mapping(**{f: selector[f] for f in SELECTOR_FIELDS},
                      **{f: assertion[f] for f in
                         ("source", "relation", "target", "evidence", "note")})


def verify_snapshot(root, data):
    """Check the projected file set and bytes against the recorded Git tree.

    git status alone misses ignored XML and files marked assume-unchanged.
    Use the immutable commit rather than trusting worktree cleanliness.
    """
    commit = data["manifest"]["source_commit"]
    prefix = "src/ontotf/mappings/"
    output = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "-z", commit, "--", prefix],
        cwd=root,
    ).decode("utf-8")
    expected = {p for p in output.split("\0") if p.startswith(prefix)
                and "/" not in p[len(prefix):] and p.endswith(".xml")}
    sources = data["manifest"]["sources"]
    if {s["path"] for s in sources} != expected:
        raise ValueError("Explorer source files differ from recorded Git tree")
    for source in sources:
        raw = subprocess.check_output(["git", "show", commit + ":" + source["path"]],
                                      cwd=root)
        if hashlib.sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError("Explorer source bytes differ from Git: " + source["path"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output JSON file")
    args = parser.parse_args()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain", "--", "src/ontotf/mappings"],
                               cwd=ROOT, text=True):
        parser.error("Mapping directory must be clean to record a source commit")
    data = build_catalog(ROOT / "src/ontotf/mappings", commit)
    verify_snapshot(ROOT, data)
    payload = encode(data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(payload)
    print(json.dumps({**data["manifest"]["counts"], "json_bytes": len(payload),
                      "gzip_bytes": len(gzip.compress(payload, mtime=0))}, sort_keys=True))


if __name__ == "__main__":
    main()
