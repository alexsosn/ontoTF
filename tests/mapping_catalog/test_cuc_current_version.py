"""CUC 0.4.0: explicit unit types separate letters from logograms and numerals."""
import json
from pathlib import Path
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes

ROOT = Path(__file__).resolve().parents[2]
PIN = "4ae4c9312a161e938c9173c718d359d84721ca8c"
OLD, NEW = "0.2.8", "0.4.0"
OLIA = "http://purl.org/olia/olia.owl#"
TX11 = "http://www.cidoc-crm.org/extensions/crmtex/TX11_Grapheme_Occurrence"
P1 = "http://www.cidoc-crm.org/cidoc-crm/P1_is_identified_by"
LATIN = set("abdghiklmnpqrstuwyzġśšʿḏḥḫṣṭṯẓ")
UGARITIC = {chr(i) for i in range(0x10380, 0x1039E)}
LOGOGRAM = set("ABDGIKLNRUZÌÍÙḪ")
DIGITS = set("123568½")
EDITORIAL = {"-", "?", "x", "…"}
CIRCLED = "\U00010398\u20dd"
DIVIDER = "\U0001039f"


class CucCurrentVersionTests(unittest.TestCase):
    def setUp(self):
        self.c = MappingCatalog()
        self.data = json.loads(
            (ROOT / "docs/research/data/generated/scoped/cuc.json").read_text(encoding="utf-8"))

    def pairs(self, version=NEW, **selector):
        rows = self.c.map_native("cuc", corpus_version=version, **selector)
        if version == NEW:
            self.assertTrue(all(PIN in r.evidence for r in rows))
        return {(r.relation, r.target) for r in rows}

    def values(self, feature, node):
        return self.data["node_features"][feature]["scopes"][node]["values"]

    def test_census_is_the_published_release(self):
        self.assertEqual((self.data["revision"], self.data["tf_version"]), (PIN, NEW))
        self.assertEqual(self.data["node_types"], {
            "alias": 3, "boundary": 1417, "column": 534, "line": 9554,
            "sign": 177132, "tablet": 456, "word": 33012})

    def test_every_nonblank_sign_value_has_a_disposition(self):
        letter = {("exact", OLIA + "Letter"), ("close", TX11)}
        native = {("native-only", None)}
        expected = {
            "sign": {**dict.fromkeys(LATIN | {"ʾ", "Ṯ"}, letter),
                     **dict.fromkeys(LOGOGRAM | DIGITS | EDITORIAL, native),
                     ".": {("close", OLIA + "GraphicalSeparator")}},
            "usign": {**dict.fromkeys(UGARITIC, letter),
                      CIRCLED: {("close", OLIA + "Letter"), ("close", TX11)},
                      **dict.fromkeys(LOGOGRAM | DIGITS | EDITORIAL | {"."}, native),
                      DIVIDER: {("narrower", OLIA + "GraphicalSeparator")}},
        }
        for feature, dispositions in expected.items():
            self.assertEqual(set(self.values(feature, "sign")) - {" "}, set(dispositions))
            for value, want in dispositions.items():
                with self.subTest(feature=feature, value=value):
                    self.assertEqual(self.pairs(node="sign", feature=feature, value=value), want)

    def test_source_type_agrees_with_letter_mappings(self):
        types = self.values("type", "sign")
        signs = self.values("sign", "sign")
        letters = {r.value for r in self.c.find_by_target(OLIA + "Letter", corpus="cuc")
                   if r.corpus_version == NEW and r.feature == "sign"}
        self.assertEqual(sum(signs[v] for v in letters), types["cons"])
        self.assertEqual(sum(signs[v] for v in LOGOGRAM), types["logogram"])
        self.assertEqual(sum(signs[v] for v in DIGITS), types["number"])
        # A bare dot is a word divider or the internal dot of a Sumerogram.
        self.assertEqual(signs["."], types["divider"] + types["logogram_sep"])
        self.assertEqual(self.values("usign", "sign")[DIVIDER], types["divider"])

    def test_type_domains_are_complete(self):
        expected = {
            "sign": {"cons": ("exact", "Letter"), "divider": ("narrower", "GraphicalSeparator")},
            "word": {"lexical": ("narrower", "Token"), "unreadable": ("narrower", "Token"),
                     "logogram": ("narrower", "Token"), "numeric": ("close", "DigitNumeral")},
        }
        for node, positive in expected.items():
            for value in self.values("type", node):
                with self.subTest(node=node, value=value):
                    relation, name = positive.get(value, ("native-only", None))
                    self.assertEqual(self.pairs(node=node, feature="type", value=value),
                                     {(relation, name and OLIA + name)})

    def test_language_and_boundary_labels_stay_native(self):
        for node, feature in (("word", "language"), ("tablet", "tablet_language"),
                              ("boundary", "boundary_kind")):
            for value in self.values(feature, node):
                self.assertEqual(self.pairs(node=node, feature=feature, value=value),
                                 {("native-only", None)})

    def test_catalogue_numbers_are_qualified_identifiers(self):
        for feature, relation in (("tablet", "close"), ("ktu", "close"), ("rih", "related")):
            self.assertEqual(self.pairs(kind="feature", node="tablet", feature=feature),
                             {(relation, P1)})
        found = self.c.find_correspondences(
            "cuc", "assyrian-royal-inscriptions", kind="feature", node="tablet",
            feature="tablet", source_version=NEW, include_approximate=True)
        self.assertTrue(found)
        self.assertTrue(all(r.relation == "approximate-via-target" for r in found))

    def test_versions_are_not_interchangeable(self):
        self.assertEqual(self.pairs(OLD, node="sign", feature="sign", value="Ṯ"),
                         {("native-only", None)})
        for selector in (dict(node="sign", feature="type", value="cons"),
                         dict(node="sign", feature="sign", value="A")):
            with self.assertRaises(MappingError):
                self.c.map_native("cuc", corpus_version=OLD, **selector)
        with self.assertRaisesRegex(MappingError, "multiple source versions"):
            self.c.map_native("cuc", node="sign", feature="sign", value="a")
        row, = self.c.map_native("cuc", node="sign", feature="type", value="cons")
        with self.assertRaisesRegex(MappingError, "loaded corpus version"):
            resolve_nodes(object(), row, corpus_version=OLD)


if __name__ == "__main__":
    unittest.main()
