"""Noun states and conjugations: qualified discovery through a sourced vocabulary."""
from pathlib import Path
import re
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes


NS = "https://w3id.org/ontotf/semitic-inflection#"
VOCABULARY = Path(__file__).resolve().parents[2] / "docs/research/semitic-inflection.ttl"
VERSIONS = {"bhsa": ("2021",), "extrabiblical": ("0.2",), "syriac": ("0.9", "0.92"),
            "syrnt": ("0.1",), "targum": ("0.1",)}
# concept -> feature, relation, native value by corpus
CASES = {
    # close: the codebooks do not delimit a state the same way (BHSA "a" also
    # covers nouns with a pronominal suffix), and its use differs by language.
    "AbsoluteState": ("st", "close", {
        "bhsa": "a", "extrabiblical": "a", "syriac": "abs", "syrnt": "absolute",
        "targum": "absolute"}),
    "EmphaticState": ("st", "close", {
        "bhsa": "e", "extrabiblical": "e", "syriac": "emph", "syrnt": "emphatic",
        "targum": "emphatic"}),
    "SuffixConjugation": ("vt", "narrower", {
        "bhsa": "perf", "extrabiblical": "perf", "syriac": "pf", "syrnt": "perfect"}),
    "PrefixConjugation": ("vt", "narrower", {
        "bhsa": "impf", "extrabiblical": "impf", "syriac": "ipf", "syrnt": "imperfect"}),
    "ConsecutivePreterite": ("vt", "narrower", {
        "bhsa": "wayq", "extrabiblical": "wayq"}),
}


class SemiticInflectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = MappingCatalog()

    def test_each_concept_lists_exactly_the_reviewed_categories(self):
        for concept, (feature, relation, values) in CASES.items():
            with self.subTest(concept=concept):
                self.assertEqual(self.catalog.find_by_target(NS + concept), ())
                rows = self.catalog.find_by_target(NS + concept, include_approximate=True)
                self.assertEqual(
                    sorted((r.corpus, r.corpus_version, r.feature, r.value, r.relation)
                           for r in rows),
                    sorted((corpus, version, feature, value, relation)
                           for corpus, value in values.items()
                           for version in VERSIONS[corpus]))
                for r in rows:
                    self.assertEqual((r.kind, r.node), ("value", "word"))
                    self.assertTrue(r.evidence and r.note)
                    with self.assertRaisesRegex(MappingError, "requires an exact"):
                        resolve_nodes(None, r, corpus_version=r.corpus_version)

    def test_every_pair_of_corpora_meets_only_in_the_same_category(self):
        for concept, (feature, _, values) in CASES.items():
            for source, value in values.items():
                for destination, expected in values.items():
                    if source == destination:
                        continue
                    for sv in VERSIONS[source]:
                        for dv in VERSIONS[destination]:
                            with self.subTest(concept=concept, source=source, to=destination):
                                query = dict(node="word", feature=feature, value=value,
                                             source_version=sv, target_version=dv)
                                self.assertEqual(self.catalog.find_correspondences(
                                    source, destination, **query), ())
                                found = [m for m in self.catalog.find_correspondences(
                                    source, destination, include_approximate=True, **query)
                                    if m.target.startswith(NS)]
                                self.assertEqual(
                                    [(m.destination.value, m.target, m.relation, m.scope)
                                     for m in found],
                                    [(expected, NS + concept, "approximate-via-target",
                                      "category")])

    def test_uncertain_states_are_not_resolved(self):
        for corpus, version, value in (
                ("syriac", "0.9", "c"), ("syriac", "0.92", "c"),
                ("syriac", "0.92", "unknown"), ("targum", "0.1", "absolute or construct"),
                ("bhsa", "2021", "NA"), ("extrabiblical", "0.2", "NA")):
            with self.subTest(corpus=corpus, value=value):
                row, = self.catalog.map_native(
                    corpus, node="word", feature="st", value=value, corpus_version=version)
                self.assertEqual((row.relation, row.target), ("native-only", None))

    def test_vocabulary_defines_and_cites_exactly_the_tested_concepts(self):
        text = VOCABULARY.read_text(encoding="utf-8")
        self.assertIn("@prefix : <" + NS + "> .", text)
        blocks = dict(re.findall(r"(?ms)^:(\w+) a skos:Concept ;(.*?) \.$", text))
        self.assertEqual(set(blocks), set(CASES))
        for name, body in blocks.items():
            with self.subTest(concept=name):
                self.assertIn("skos:definition ", body)
                self.assertIn("skos:scopeNote ", body)
                self.assertGreaterEqual(len(re.findall(
                    r'dcterms:bibliographicCitation "[^"]+, pp?\. \d', body)), 2)
        self.assertIn("skos:broader :PrefixConjugation ;", blocks["ConsecutivePreterite"])


if __name__ == "__main__":
    unittest.main()
