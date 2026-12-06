"""Explorer is a projection of the validated XML catalog, not a second registry."""
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest

from ontotf.xml_mappings import MappingCatalog
from scripts.pages.explorer_data import build_catalog, encode, restore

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
        for row in data["assertions"]:
            loc = row["locator"]
            corpus = next(s["corpus"] for s in data["selectors"] if s["id"] == row["selector_id"])
            self.assertEqual(loc["path"], f"src/ontotf/mappings/{corpus}.xml")
            self.assertEqual(loc["commit"], REV)
            self.assertGreaterEqual(loc["map_index"], 1)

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
