"""Comparative stem family pilot: qualified discovery, never exact execution."""
from pathlib import Path
import re
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes


NS = "https://w3id.org/ontotf/semitic-stems#"
VOCABULARY = Path(__file__).resolve().parents[2] / "docs/research/semitic-stem-patterns.ttl"
# A close row covers a code that also contains other patterns.
CASES = {
    "G": {("bhsa", "2021", "qal", "narrower"), ("bhsa", "2021", "peal", "narrower"),
          ("extrabiblical", "0.2", "qal", "narrower"), ("syrnt", "0.1", "peal", "narrower"),
          ("syriac", "0.9", "pe", "narrower"), ("syriac", "0.92", "pe", "narrower"),
          ("targum", "0.1", "G", "narrower")},
    "D": {("bhsa", "2021", "piel", "close"), ("bhsa", "2021", "pael", "close"),
          ("extrabiblical", "0.2", "piel", "close"), ("syrnt", "0.1", "pael", "narrower"),
          ("syriac", "0.9", "pa", "close"), ("syriac", "0.92", "pa", "close"),
          ("targum", "0.1", "D", "narrower")},
    "C": {("bhsa", "2021", "hif", "narrower"), ("bhsa", "2021", "haf", "narrower"),
          ("bhsa", "2021", "afel", "narrower"), ("extrabiblical", "0.2", "hif", "narrower"),
          ("syrnt", "0.1", "aphel", "narrower"), ("syriac", "0.9", "af", "narrower"),
          ("syriac", "0.92", "af", "narrower"), ("targum", "0.1", "C", "narrower")},
    "N": {("bhsa", "2021", "nif", "narrower"), ("extrabiblical", "0.2", "nif", "narrower")},
    "tG": {("bhsa", "2021", "htpe", "narrower"), ("bhsa", "2021", "etpe", "narrower"),
           ("syrnt", "0.1", "ethpeal", "narrower"), ("targum", "0.1", "Gt", "narrower")},
    "tD": {("bhsa", "2021", "hit", "close"), ("bhsa", "2021", "htpa", "close"),
           ("extrabiblical", "0.2", "hit", "close"), ("syrnt", "0.1", "ethpael", "narrower"),
           ("targum", "0.1", "Dt", "narrower"), ("bhsa", "2021", "etpa", "close")},
    "tC": {("syrnt", "0.1", "ettaphal", "close"), ("targum", "0.1", "Ct", "narrower")},
    "Sh": {("bhsa", "2021", "shaf", "narrower"), ("syrnt", "0.1", "shaphel", "close")},
    "tSh": {("bhsa", "2021", "hsht", "close"), ("extrabiblical", "0.2", "hsht", "close"),
            ("syrnt", "0.1", "eshtaphal", "close")},
    "Gp": {("bhsa", "2021", "peil", "narrower"), ("bhsa", "2021", "pasq", "close"),
           ("extrabiblical", "0.2", "pasq", "close")},
    "Dp": {("bhsa", "2021", "pual", "close"), ("extrabiblical", "0.2", "pual", "close")},
    "Cp": {("bhsa", "2021", "hof", "close"), ("extrabiblical", "0.2", "hof", "close")},
    "tDp": {("bhsa", "2021", "hotp", "close")},
    "NtD": {("bhsa", "2021", "nit", "close"), ("extrabiblical", "0.2", "nit", "close")},
    "L": {("bhsa", "2021", "poel", "narrower"), ("targum", "0.1", "PO", "close")},
    "Lp": {("bhsa", "2021", "poal", "close")},
    "tL": {("bhsa", "2021", "htpo", "close"), ("targum", "0.1", "POT", "close")},
    "Q": {("targum", "0.1", "DD", "close")} | {
        ("syrnt", "0.1", code, "narrower")
        for code in ("paiel", "palpel", "pamel", "parel", "saphel", "taphel")},
    "tQ": {("syrnt", "0.1", code, "narrower")
           for code in ("estaphal", "ethaphal", "ethpaial", "ethpali", "ethpalpal",
                        "ethpalpal2", "ethparal", "ethpaual")},
    # Polel, pilpel etc. have no homogeneous code in these corpora.
    "R": set(),
}


class SemiticStemFamiliesTests(unittest.TestCase):
    def test_reverse_lookup_preserves_native_and_versioned_categories(self):
        catalog = MappingCatalog()
        for family, expected in CASES.items():
            with self.subTest(family=family):
                self.assertEqual(catalog.find_by_target(NS + family), ())
                rows = catalog.find_by_target(NS + family, include_approximate=True)
                self.assertEqual({(r.corpus, r.corpus_version, r.value, r.relation) for r in rows},
                                 expected)
                self.assertEqual(len(rows), len(expected))
                for r in rows:
                    self.assertEqual((r.kind, r.node, r.feature),
                                     ("value", "word", "vs"))
                    self.assertTrue(r.evidence)
                    self.assertIn(r, catalog.map_native(
                        r.corpus, node="word", feature="vs", value=r.value,
                        corpus_version=r.corpus_version))
                    with self.assertRaisesRegex(MappingError, "requires an exact"):
                        resolve_nodes(None, r, corpus_version=r.corpus_version)

    def test_vocabulary_defines_exactly_the_tested_concepts(self):
        text = VOCABULARY.read_text(encoding="utf-8")
        self.assertIn("@prefix : <" + NS + "> .", text)
        self.assertEqual(set(re.findall(r"(?m)^:(\w+) a skos:Concept ;", text)),
                         set(CASES))

    def test_added_concepts_cite_literature_and_nitpael_is_under_td(self):
        text = VOCABULARY.read_text(encoding="utf-8")
        blocks = dict(re.findall(r"(?ms)^:(\w+) a skos:Concept ;(.*?) \.$", text))
        for name in ("Sh", "tSh", "Gp", "Dp", "Cp", "tDp", "NtD", "L", "Lp", "tL", "R", "Q", "tQ"):
            with self.subTest(concept=name):
                self.assertRegex(blocks[name],
                                 r'dcterms:bibliographicCitation "[^"]+, (p|pp)\. \d')
        self.assertNotIn("awaits a page-level citation", text)
        self.assertIn("skos:broader :tD ;", blocks["NtD"])
        self.assertNotIn(":NtD", text.split("skos:hasTopConcept", 1)[1].split(";", 1)[0])

    def test_mixed_formations_have_both_parents_and_facets(self):
        text = VOCABULARY.read_text(encoding="utf-8")
        blocks = dict(re.findall(r"(?ms)^:(\w+) a skos:Concept ;(.*?) \.$", text))
        parents = {name: set(re.findall(r":(\w+)", "".join(
            re.findall(r"skos:broader ([^;]+);", body)))) for name, body in blocks.items()}
        self.assertEqual(parents["tSh"], {"Sh", "tC"})
        self.assertEqual(parents["tDp"], {"tD", "Dp"})
        self.assertEqual(parents["tQ"], {"Q"})
        members = {name: set(re.findall(r":(\w+)", body)) for name, body in re.findall(
            r"(?ms)^:([\w-]+) a skos:Collection ;.*?skos:member ([^;.]+)", text)}
        self.assertEqual(members, {
            "t-stems": {"tG", "tD", "tC", "tSh", "tDp", "NtD", "tL", "tQ"},
            "internal-passives": {"Gp", "Dp", "Cp", "tDp", "Lp"}})

    def test_stem_relations_are_sourced_and_separate_from_the_hierarchy(self):
        text = VOCABULARY.read_text(encoding="utf-8")
        defined = set(re.findall(r"(?m)^:([\w-]+) a skos:Concept ;", text))
        relations = dict(re.findall(r"(?ms)^:(rel-[\w-]+) a :StemRelation ;(.*?) \.$", text))
        self.assertTrue(relations)
        kinds = set()
        for name, body in relations.items():
            with self.subTest(relation=name):
                ends = re.findall(r":(?:fromStem|toStem) :([\w-]+)", body)
                self.assertEqual(len(ends), 2)
                self.assertLessEqual(set(ends), defined)
                kind, = re.findall(r":relationKind :([\w-]+)", body)
                kinds.add(kind)
                self.assertRegex(body, r":disputed (true|false) ;")
                self.assertRegex(body, r'dcterms:bibliographicCitation "[^"]+, (pp?\. |§)\d')
        self.assertEqual(kinds, {"kind-origin", "kind-function"})

    def test_native_quadriradical_code_reaches_the_other_aramaic_corpus(self):
        matches = MappingCatalog().find_correspondences(
            "targum", "syrnt", node="word", feature="vs", value="DD",
            source_version="0.1", target_version="0.1", include_approximate=True)
        self.assertIn("paiel", {match.destination.value for match in matches})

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
            ("bhsa", "2021", ("NA", "tif")),
            ("extrabiblical", "0.2", ("NA", "peal", "pael", "etpe", "peil")),
            ("syrnt", "0.1", ("NA",)),
        ):
            for value in values:
                with self.subTest(corpus=corpus, value=value):
                    row, = catalog.map_native(corpus, node="word", feature="vs",
                                              value=value, corpus_version=version)
                    self.assertEqual((row.relation, row.target), ("native-only", None))
