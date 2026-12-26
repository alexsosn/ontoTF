"""ETCBC Targum 0.1: annotation categories, not a base-text token census."""
import unittest

from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes

PIN = "ff8e44cc67197810d6de6244dc4594f6d8cbf251"
OLIA = "http://purl.org/olia/olia.owl#"
POS = {
    "adjv": "Adjective", "advb": "Adverb", "conj": "Conjunction",
    "intj": "Interjection", "nmpr": "ProperNoun", "prep": "Preposition",
    "pron": "Pronoun", "subs": "Noun", "verb": "Verb",
}
DOMAINS = {
    "sp": set(POS) | {"unknown"},
    "gn": {"f", "m"},
    "nu": {"sg", "pl"},
    "st": {"absolute", "absolute or construct", "construct", "emphatic"},
    "vs": {"G", "D", "C", "Gt", "Dt", "DD", "Ct", "PO", "POT"},
    "realization": {"written", "zero"},
}


class TargumMorphologyTests(unittest.TestCase):
    def setUp(self):
        self.catalog = MappingCatalog()

    def rows(self, feature, value):
        return self.catalog.map_native(
            "targum", kind="value", node="word", feature=feature,
            value=value, corpus_version="0.1")

    def test_complete_observed_word_domains_and_source_pin(self):
        rows = self.catalog.load("targum")
        self.assertIn("targum", self.catalog.list_corpora())
        for feature, domain in DOMAINS.items():
            self.assertEqual(
                {m.value for m in rows if m.kind == "value"
                 and m.node == "word" and m.feature == feature}, domain)
        for row in rows:
            self.assertEqual(row.corpus_version, "0.1")
            self.assertIn(PIN, row.evidence or "")

    def test_pos_and_gender_are_category_pivots(self):
        for value, cls in POS.items():
            self.assertIn(("exact", OLIA + cls),
                          {(m.relation, m.target) for m in self.rows("sp", value)})
        for value, cls in (("m", "Masculine"), ("f", "Feminine")):
            self.assertEqual([(m.relation, m.target) for m in self.rows("gn", value)],
                             [("exact", OLIA + cls)])
        # The public broad Noun pivot must include both disjoint native
        # noun tags, as it does for BHSA. This is native category selection.
        self.assertEqual(
            {m.value for m in self.catalog.find_by_target(
                OLIA + "Noun", corpus="targum")}, {"subs", "nmpr"})
        matches = self.catalog.find_correspondences(
            "targum", "bhsa", node="word", feature="sp", value="nmpr",
            source_version="0.1")
        self.assertIn(("nmpr", OLIA + "ProperNoun", "exact"),
                      {(m.destination.value, m.target, m.relation) for m in matches})

    def test_number_and_construct_discovery_preserves_unverified_scopes(self):
        for feature, value, cls in (("nu", "sg", "Singular"),
                                    ("nu", "pl", "Plural"),
                                    ("st", "construct", "StatusConstructus")):
            row, = self.rows(feature, value)
            self.assertEqual((row.relation, row.target), ("close", OLIA + cls))
            self.assertIn(row, self.catalog.find_by_target(
                OLIA + cls, corpus="targum", include_approximate=True))
            self.assertNotIn(row, self.catalog.find_by_target(
                OLIA + cls, corpus="targum"))
            with self.assertRaises(MappingError):
                resolve_nodes(None, row, corpus_version="0.1")

    def test_lexical_entry_category_and_scoped_native_parent(self):
        target = "http://www.w3.org/ns/lemon/ontolex#LexicalEntry"
        rows = self.catalog.find_by_target(target, corpus="targum")
        self.assertEqual([(m.kind, m.node, m.relation) for m in rows],
                         [("node", "lexeme", "exact")])
        parent = [m for m in self.catalog.load("targum")
                  if m.kind == "edge" and m.feature == "parent"
                  and m.from_node == "word"]
        self.assertEqual({(m.from_node, m.to_node, m.relation, m.target)
                          for m in parent},
                         {("word", "lexeme", "native-only", None),
                          ("word", "word_group", "native-only", None)})
        self.assertEqual(self.catalog.map_native(
            "targum", kind="node", node="word")[0].target, None)


    def test_editorial_structure_and_witness_addresses(self):
        rows = self.catalog.load("targum")
        node_rows = {m.node: (m.relation, m.target) for m in rows
                     if m.kind == "node" and not m.feature}
        f2 = "http://iflastandards.info/ns/lrm/lrmoo/F2_Expression"
        self.assertEqual(node_rows["text"], ("close", f2))
        for node in ("book", "chapter", "verse", "segment", "word_group"):
            self.assertEqual(node_rows[node], ("native-only", None))
        self.assertEqual(self.catalog.find_by_target(
            f2, corpus="targum"), ())
        self.assertEqual([m.node for m in self.catalog.find_by_target(
            f2, corpus="targum", include_approximate=True)], ["text"])
        types = {"unmarked_text", "addition", "editorial_deletion",
                 "interlinear", "variant", "scribal_deletion",
                 "marked_text", "incomplete", "broken_text", "source",
                 "marginal", "interlinear_note", "verse_variant"}
        self.assertEqual({m.value for m in rows
                          if m.kind == "value" and m.node == "segment"
                          and m.feature == "type"}, types)
        for m in rows:
            if (m.kind == "value" and m.feature in {"type", "view"}):
                self.assertEqual((m.relation, m.target), ("native-only", None))
        view, = self.catalog.map_native("targum", kind="value", node="text",
                                         feature="view", value="full_text")
        self.assertEqual((view.relation, view.target), ("native-only", None))
        edges = {(m.feature, m.from_node, m.to_node, m.value,
                  m.relation, m.target) for m in rows if m.kind == "edge"}
        self.assertEqual({e for e in edges if e[0] != "parent"}, {
            ("sibling", "word", "word", None, "native-only", None),
            ("sibling", "segment", "segment", None, "native-only", None),
            ("crossref", "verse", "verse", "witness", "native-only", None),
        })
        self.assertEqual({(e[1], e[2]) for e in edges if e[0] == "parent"},
                         {("word", "lexeme"), ("word", "word_group"),
                          ("segment", "verse"), ("word_group", "segment")})
        self.assertFalse(any(m.target for m in rows if m.kind == "edge"))
        self.assertFalse(any(m.kind == "entity" for m in rows))

    def test_no_voice_definiteness_or_token_inference(self):
        for feature, values in (
            ("sp", {"unknown"}), ("vs", {"DD", "PO", "POT"}),
            ("st", DOMAINS["st"] - {"construct"}),
            ("realization", DOMAINS["realization"]),
        ):
            for value in values:
                row, = self.rows(feature, value)
                self.assertEqual((row.relation, row.target), ("native-only", None))
        self.assertEqual(self.catalog.find_by_target(
            OLIA + "Token", corpus="targum", include_approximate=True), ())
        bare, = self.catalog.map_native("targum", kind="node", node="word")
        self.assertEqual((bare.relation, bare.target), ("native-only", None))
        self.assertEqual(self.catalog.map_native(
            "targum", kind="value", node="lexeme", feature="sp",
            value="subs"), ())


if __name__ == "__main__":
    unittest.main()
