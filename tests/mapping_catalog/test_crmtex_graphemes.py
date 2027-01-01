"""CRMtex 2.0 abstract text occurrence mappings must remain qualified."""
import json
from pathlib import Path
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes

PINS = {"0.2.8": "ad69400f5446e1c8217af01659c7c10ab00c015b",
        "0.4.0": "4ae4c9312a161e938c9173c718d359d84721ca8c"}
CRM = "http://www.cidoc-crm.org/extensions/crmtex/"
OCCURRENCE = CRM + "TX11_Grapheme_Occurrence"
SEQUENCE = CRM + "TX12_Grapheme_Sequence"
LETTER = "http://purl.org/olia/olia.owl#Letter"
LATIN = set("abdghiklmnpqrstuwyzġśšʿḏḥḫṣṭṯẓ")
UGARITIC = {chr(i) for i in range(0x10380, 0x1039e)}


class CrmtexCucTests(unittest.TestCase):
    def test_scoped_letter_occurrences_and_exclusions(self):
        c = MappingCatalog()
        root = Path(__file__).resolve().parents[2]
        data = json.loads((root / "docs/research/data/generated/scoped/cuc.json").read_text())
        self.assertEqual(data["revision"], PINS["0.4.0"])
        self.assertEqual(data["node_types"]["sign"], 177132)
        from scripts.pages.scoped_progress import eligible_progress
        policy = json.loads((root / "docs/research/data/scoped-applicability.json").read_text())
        rules = policy["corpora"]["cuc"]["rules"]
        status = eligible_progress(c.load("cuc"), data, rules, "0.4.0")["CRMtex"]
        self.assertEqual(status["qualified"], 63)
        self.assertEqual(status["exact"], 0)
        old = json.loads((root / "docs/research/data/generated/r005/cuc.json").read_text())
        self.assertEqual(old["revision"], PINS["0.2.8"])
        cases = (
            ("0.2.8", LATIN, UGARITIC, 70872,
             lambda f: old["node_features"][f]["observed_frequencies"]),
            ("0.4.0", LATIN | {"ʾ", "Ṯ"}, UGARITIC | {"\U00010398\u20dd"}, 83154,
             lambda f: data["node_features"][f]["scopes"]["sign"]["values"]),
        )
        for version, latin, ugaritic, total, domain in cases:
            with self.subTest(version=version):
                self.check_letters(c, version, (("sign", latin), ("usign", ugaritic)), total, domain)
        self.assertEqual(c.find_by_target(OCCURRENCE, corpus="cuc"), ())
        self.assertFalse(any(m.target in {CRM+"TX8_Grapheme", CRM+"TX9_Glyph",
                                         CRM+"TX1_Written_Text", CRM+"TX7_Written_Text_Fragment"}
                             for m in c.load("cuc")))
        self.assertEqual(c.map_native("cuc", kind="entity", node="sign",
                                      feature="usign", value="𐎀"), ())

    def check_letters(self, c, version, views, total, domain):
        actual = {(m.feature, m.value) for m in c.find_by_target(
            OCCURRENCE, corpus="cuc", include_approximate=True)
            if m.corpus_version == version}
        self.assertEqual(actual, {(f, v) for f, letters in views for v in letters})
        for feature, letters in views:
            values = domain(feature)
            self.assertEqual(sum(values[v] for v in letters), total)
            for value in values:
                rows = c.map_native("cuc", node="sign", feature=feature,
                                    value=value, corpus_version=version)
                if value in letters:
                    row, = (m for m in rows if m.target == OCCURRENCE)
                    self.assertEqual(row.relation, "close")
                    self.assertIn(PINS[version], row.evidence)
                    # The circled rendering is only close to an encoded letter.
                    letter = "close" if "\u20dd" in value else "exact"
                    self.assertTrue(any(m.target == LETTER and m.relation == letter for m in rows))
                    with self.assertRaisesRegex(MappingError, "exact"):
                        resolve_nodes(object(), row, corpus_version=version)
                else:
                    self.assertFalse(any(m.target and m.target.startswith(CRM) for m in rows))

    def test_guarded_text_sequence_views_are_not_exact_physical_or_token_identity(self):
        c = MappingCatalog()
        for corpus, feature, version in (
                ("cuc", "g_cons", "0.2.8"),
                ("cuc", "g_cons", "0.4.0"),
                ("tlhdig-tf", "trans", "0.4.0"),
                ("assyrian-royal-inscriptions", "form", "1.0.0")):
            rows = c.map_native(corpus, kind="node", node="word", feature=feature,
                                corpus_version=version)
            mapping, = (m for m in rows if m.target == SEQUENCE)
            self.assertEqual(mapping.relation, "close")
            self.assertFalse(any(m.target == SEQUENCE for m in c.map_native(
                corpus, kind="node", node="word")))
            with self.assertRaisesRegex(MappingError, "exact"):
                resolve_nodes(object(), mapping, corpus_version=version)
        hits = c.find_correspondences("cuc", "tlhdig-tf", kind="node",
                                      node="word", feature="g_cons",
                                      source_version="0.4.0",
                                      include_approximate=True)
        self.assertTrue(any(m.target == SEQUENCE and m.scope == "category"
                            and m.relation == "approximate-via-target" for m in hits))
        self.assertFalse(any(m.target == SEQUENCE for m in c.find_correspondences(
            "cuc", "tlhdig-tf", kind="node", node="word", feature="g_cons",
            source_version="0.4.0")))


if __name__ == "__main__":
    unittest.main()
