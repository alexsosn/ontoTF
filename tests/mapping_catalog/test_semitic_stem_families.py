"""Comparative stem family pilot: qualified discovery, never exact execution."""
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes


NS = "https://raw.githubusercontent.com/alexsosn/ontoTF/main/docs/research/semitic-stem-patterns.ttl#"
CASES = {
    "G": {("bhsa", "2021", "qal"), ("bhsa", "2021", "peal"),
          ("extrabiblical", "0.2", "qal"), ("syrnt", "0.1", "peal"),
          ("syriac", "0.9", "pe"), ("syriac", "0.92", "pe")},
    "D": {("bhsa", "2021", "piel"), ("bhsa", "2021", "pael"),
          ("extrabiblical", "0.2", "piel"), ("syrnt", "0.1", "pael"),
          ("syriac", "0.9", "pa"), ("syriac", "0.92", "pa")},
    "C": {("bhsa", "2021", "hif"), ("bhsa", "2021", "haf"),
          ("bhsa", "2021", "afel"), ("extrabiblical", "0.2", "hif"),
          ("syrnt", "0.1", "aphel"), ("syriac", "0.9", "af"),
          ("syriac", "0.92", "af")},
    "N": {("bhsa", "2021", "nif"), ("extrabiblical", "0.2", "nif")},
    "tG": {("bhsa", "2021", "htpe"), ("bhsa", "2021", "etpe"),
           ("syrnt", "0.1", "ethpeal")},
    "tD": {("bhsa", "2021", "hit"), ("bhsa", "2021", "htpa"),
           ("extrabiblical", "0.2", "hit"), ("syrnt", "0.1", "ethpael")},
    "tC": {("syrnt", "0.1", "ettaphal")},
}


class SemiticStemFamiliesTests(unittest.TestCase):
    def test_reverse_lookup_preserves_native_and_versioned_categories(self):
        catalog = MappingCatalog()
        for family, expected in CASES.items():
            with self.subTest(family=family):
                self.assertEqual(catalog.find_by_target(NS + family), ())
                rows = catalog.find_by_target(NS + family, include_approximate=True)
                self.assertEqual({(r.corpus, r.corpus_version, r.value) for r in rows},
                                 expected)
                self.assertEqual(len(rows), len(expected))
                for r in rows:
                    self.assertEqual((r.kind, r.node, r.feature, r.relation),
                                     ("value", "word", "vs", "narrower"))
                    self.assertTrue(r.evidence)
                    self.assertIn(r, catalog.map_native(
                        r.corpus, node="word", feature="vs", value=r.value,
                        corpus_version=r.corpus_version))
                    with self.assertRaisesRegex(MappingError, "requires an exact"):
                        resolve_nodes(None, r, corpus_version=r.corpus_version)

    def test_correspondence_is_opt_in_and_does_not_cross_families(self):
        catalog = MappingCatalog()
        selector = dict(node="word", feature="vs", value="qal",
                        source_version="2021", target_version="0.1")
        self.assertEqual(catalog.find_correspondences("bhsa", "syrnt", **selector), ())
        match, = catalog.find_correspondences(
            "bhsa", "syrnt", include_approximate=True, **selector)
        self.assertEqual((match.destination.value, match.target, match.scope,
                          match.relation),
                         ("peal", NS + "G", "category", "approximate-via-target"))

    def test_t_derivative_does_not_join_unqualified_family_or_other_t_stem(self):
        catalog = MappingCatalog()
        for code, destination, family in (
            ("htpe", "ethpeal", "tG"),
            ("hit", "ethpael", "tD"),
            ("hif", "aphel", "C"),
        ):
            with self.subTest(code=code):
                match, = catalog.find_correspondences(
                    "bhsa", "syrnt", node="word", feature="vs", value=code,
                    source_version="2021", target_version="0.1",
                    include_approximate=True)
                self.assertEqual((match.destination.value, match.target,
                                  match.relation),
                                 (destination, NS + family, "approximate-via-target"))
        self.assertEqual(catalog.find_correspondences(
            "bhsa", "syrnt", node="word", feature="vs", value="nif",
            source_version="2021", target_version="0.1", include_approximate=True), ())

    def test_na_and_unreviewed_derivatives_remain_nonpositive(self):
        catalog = MappingCatalog()
        for corpus, version, values in (
            ("bhsa", "2021", ("NA", "etpa", "hof", "hsht", "nit", "pual")),
            ("extrabiblical", "0.2", ("NA", "peal", "pael", "etpe", "hof", "nit")),
            ("syrnt", "0.1", ("NA", "eshtaphal", "ethaphal", "paiel")),
        ):
            for value in values:
                with self.subTest(corpus=corpus, value=value):
                    row, = catalog.map_native(corpus, node="word", feature="vs",
                                              value=value, corpus_version=version)
                    self.assertEqual((row.relation, row.target), ("native-only", None))
