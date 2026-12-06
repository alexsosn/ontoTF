"""Explorer is a projection of the validated XML catalog, not a second registry."""
from collections import Counter
from dataclasses import asdict
import json
import hashlib
from xml.etree import ElementTree as ET
from pathlib import Path
import tempfile
import subprocess
import unittest

from ontotf.xml_mappings import MappingCatalog
from scripts.pages.explorer_data import build_catalog, encode, restore, verify_snapshot

ROOT = Path(__file__).resolve().parents[2]
REV = "a" * 40


class ExplorerDataTests(unittest.TestCase):
    def fixture(self, rows, version=' corpusVersion="1"'):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        directory = Path(tmp.name)
        (directory / "demo.xml").write_text(
            '<mappings corpus="demo" source="example/demo"' + version + '>'
            + "".join(rows) + '</mappings>', encoding="utf-8")
        return directory

    def test_lossless_real_catalog(self):
        path = ROOT / "src/ontotf/mappings"
        catalog = MappingCatalog(path)
        data = build_catalog(path, REV)
        expected = [asdict(r) for c in catalog.list_corpora() for r in catalog.load(c)]
        actual = [asdict(r) for r in restore(data)]
        key = lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False)
        self.assertEqual(Counter(map(key, expected)), Counter(map(key, actual)))
        self.assertEqual(data["manifest"]["counts"]["assertions"], len(expected))
        groups = {(r.corpus, r.corpus_version, r.selector)
                  for c in catalog.list_corpora() for r in catalog.load(c)}
        self.assertEqual(data["manifest"]["counts"]["selectors"], len(groups))
        self.assertEqual(data["manifest"]["source_commit"], REV)
        self.assertEqual(encode(data), encode(build_catalog(path, REV)))
        # Independently decode source XML, without using MappingCatalog's parser.
        selectors = {s["id"]: s for s in data["selectors"]}
        sources = {}
        for source in data["manifest"]["sources"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(source["sha256"], hashlib.sha256(raw).hexdigest())
            root = ET.fromstring(raw)
            sources[source["corpus"]] = root
            self.assertEqual(source["assertions"], len(root))
        visited = set()
        for row in data["assertions"]:
            loc = row["locator"]
            selector = selectors[row["selector_id"]]
            corpus = selector["corpus"]
            self.assertEqual(loc["path"], f"src/ontotf/mappings/{corpus}.xml")
            self.assertEqual(loc["commit"], REV)
            self.assertGreaterEqual(loc["map_index"], 1)
            key = (corpus, loc["map_index"])
            self.assertNotIn(key, visited)
            visited.add(key)
            root = sources[corpus]
            xml = root[loc["map_index"] - 1]
            self.assertEqual(xml.tag, "map")
            self.assertEqual(row["source"], root.get("source"))
            self.assertEqual(selector["corpus_version"],
                             xml.get("corpusVersion", root.get("corpusVersion")))
            for field in ("kind", "node", "feature", "value"):
                self.assertEqual(selector[field], xml.get(field))
            self.assertEqual(selector["from_node"], xml.get("from"))
            self.assertEqual(selector["to_node"], xml.get("to"))
            for field in ("relation", "target", "evidence", "note"):
                self.assertEqual(row[field], xml.get(field))
        self.assertEqual(len(visited), sum(map(len, sources.values())))
        self.assertEqual({t["iri"] for t in data["targets"]},
                         {r["target"] for r in data["assertions"] if r["target"] is not None})

    def test_multi_target_guard_direction_wildcard_and_unicode(self):
        rows = [
            '<map kind="value" node="word" feature="sp" value="š" relation="exact" target="http://purl.org/olia/olia.owl#Noun"/>',
            '<map kind="value" node="word" feature="sp" value="š" relation="narrower" target="urn:demo:other"/>',
            '<map kind="node" node="word" feature="surface" relation="exact" target="http://purl.org/olia/olia.owl#Token"/>',
            '<map kind="node" node="word" relation="exact" target="http://purl.org/olia/olia.owl#Token"/>',
            '<map kind="edge" feature="join" from="word" to="lex" value="direct" relation="native-only"/>',
            '<map kind="edge" feature="join" from="lex" to="word" value="direct" relation="native-only"/>',
            '<map kind="edge" feature="join" from="word" to="lex" value="indirect" relation="native-only"/>',
            '<map kind="value" node="word" feature="sp" value="A" relation="ambiguous" target="urn:demo:a"/>',
            '<map kind="value" node="word" feature="sp" value="A" relation="ambiguous" target="urn:demo:b"/>',
            '<map kind="entity" node="word" feature="id" value="1" corpusVersion="2" relation="exact" target="urn:demo:entity"/>',
        ]
        path = self.fixture(rows, "")
        data = build_catalog(path, REV)
        self.assertEqual(len(data["selectors"]), 8)
        self.assertEqual(len(data["assertions"]), 10)
        self.assertEqual(sum(r["target"] is None for r in data["assertions"]), 3)
        self.assertEqual(sum(s["corpus_version"] is None for s in data["selectors"]), 7)
        self.assertEqual(next(t for t in data["targets"] if t["iri"] == "urn:demo:other")["ontology"], "Other")
        self.assertIn("š", encode(data).decode())
        self.assertEqual(Counter(map(str, restore(data))), Counter(map(str, MappingCatalog(path).load("demo"))))
        # Moving XML entries changes locators, not semantic IDs.
        reordered = build_catalog(self.fixture(list(reversed(rows)), ""), "b" * 40)
        for field in ("selectors", "assertions"):
            self.assertEqual({r["id"] for r in data[field]}, {r["id"] for r in reordered[field]})
        self.assertNotEqual(data["manifest"]["catalog_digest"], reordered["manifest"]["catalog_digest"])

    def test_notes_do_not_change_ids_but_semantics_do(self):
        base = '<map kind="value" node="word" feature="sp" value="N" relation="exact" target="urn:demo:n"{} />'
        a = build_catalog(self.fixture([base.format(' note="first"')]), REV)
        b = build_catalog(self.fixture([base.format(' note="second"')]), REV)
        c = build_catalog(self.fixture([base.format("").replace('relation="exact"', 'relation="close"')]), REV)
        self.assertEqual(a["assertions"][0]["id"], b["assertions"][0]["id"])
        self.assertEqual(a["selectors"][0]["id"], c["selectors"][0]["id"])
        self.assertNotEqual(a["assertions"][0]["id"], c["assertions"][0]["id"])

    def test_invalid_source_commit_rejected(self):
        with self.assertRaises(ValueError):
            build_catalog(self.fixture([]), "main")

    def test_snapshot_rejects_ignored_xml_and_changed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / "src/ontotf/mappings"
            directory.mkdir(parents=True)
            xml = '<mappings corpus="demo" source="example/demo" corpusVersion="1"/>'
            (directory / "demo.xml").write_text(xml, encoding="utf-8")
            (root / ".gitignore").write_text("extra.xml\n", encoding="utf-8")
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root,
                                               stderr=subprocess.STDOUT).decode().strip()
            git("init")
            git("add", ".")
            git("-c", "user.name=Explorer Test", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            commit = git("rev-parse", "HEAD")
            data = build_catalog(directory, commit)
            verify_snapshot(root, data)
            (directory / "extra.xml").write_text(xml.replace('corpus="demo"', 'corpus="extra"'),
                                                 encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_snapshot(root, build_catalog(directory, commit))
            (directory / "extra.xml").unlink()
            (directory / "demo.xml").write_text(xml.replace('corpusVersion="1"', 'corpusVersion="2"'),
                                                encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_snapshot(root, build_catalog(directory, commit))
