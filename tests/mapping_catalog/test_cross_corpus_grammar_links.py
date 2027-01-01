"""Grammatical categories that several corpora annotate must find each other.

Each case was checked on the pinned Text-Fabric features: see
docs/research/cross-corpus-grammar-links.md for counts and lexemes.
"""
import re
import unittest

from ontotf.xml_mappings import MappingCatalog

OLIA = "http://purl.org/olia/olia.owl#"
FORMS = "https://w3id.org/ontotf/semitic-inflection#"
BHSA, EXTRA, SYRIAC, SYRNT, TARGUM, HITTITE, ORACC = (
    "bhsa", "extrabiblical", "syriac", "syrnt", "targum", "tlhdig-tf",
    "assyrian-royal-inscriptions")
CURRENT = {BHSA: "2021", EXTRA: "0.2", SYRIAC: "0.92", SYRNT: "0.1",
           TARGUM: "0.1", HITTITE: "0.4.0", ORACC: "1.0.0"}

# corpus, node, feature, value -> the complete reviewed disposition
ROWS = {
    (EXTRA, "word", "sp", "nega"): {("exact", "NegativeParticle")},
    (EXTRA, "word", "pdp", "nega"): {("exact", "NegativeParticle")},
    (SYRIAC, "word", "sp", "nega"): {("exact", "NegativeParticle")},
    (HITTITE, "analysis", "pos", "NEG"): {("close", "NegativeParticle")},
    (HITTITE, "analysis", "morph", "NEG"): {("close", "NegativeParticle")},
    (EXTRA, "word", "sp", "inrg"): {("close", "InterrogativeParticle"),
                                    ("related", "InterrogativeAdverb")},
    (EXTRA, "word", "pdp", "inrg"): {("close", "InterrogativeParticle"),
                                     ("related", "InterrogativeAdverb")},
    (BHSA, "word", "sp", "inrg"): {("exact", "InterrogativeParticle"),
                                   ("related", "InterrogativeAdverb")},
    (SYRIAC, "word", "sp", "inrg"): {("close", "InterrogativeAdverb")},
    (BHSA, "word", "sp", "prps"): {("narrower", "Pronoun"), ("narrower", "PersReflPronoun")},
    (EXTRA, "word", "sp", "prps"): {("narrower", "Pronoun"), ("narrower", "PersReflPronoun")},
    (SYRIAC, "word", "ls", "demo"): {("narrower", "Pronoun"), ("close", "DemonstrativePronoun")},
    (SYRIAC, "word", "ls", "prin"): {("narrower", "Pronoun"), ("close", "InterrogativePronoun")},
    (BHSA, "word", "ls", "card"): {("exact", "CardinalNumber"), ("narrower", "Numeral")},
    (SYRIAC, "word", "ls", "ordn"): {("exact", "OrdinalNumber"), ("narrower", "Numeral")},
    (SYRNT, "word", "nmtyp", "cardinal"): {("exact", "CardinalNumber"), ("narrower", "Numeral")},
    (HITTITE, "analysis", "pos", "QUANcar"): {("exact", "CardinalNumber"), ("narrower", "Numeral")},
    (BHSA, "word", "sp", "subs"): {("exact", "Noun"), ("close", "CommonNoun")},
    (TARGUM, "word", "sp", "subs"): {("exact", "Noun"), ("close", "CommonNoun")},
    (ORACC, "word", "pos", "N"): {("exact", "Noun"), ("close", "CommonNoun")},
    (BHSA, "word", "vt", "perf"): {
        ("narrower", "FiniteVerb"), ("narrower", FORMS + "SuffixConjugation")},
    (BHSA, "word", "vt", "wayq"): {
        ("narrower", "FiniteVerb"), ("narrower", FORMS + "ConsecutivePreterite")},
    (EXTRA, "word", "vt", "impf"): {
        ("narrower", "FiniteVerb"), ("narrower", FORMS + "PrefixConjugation")},
    (SYRIAC, "word", "vt", "pf"): {
        ("narrower", "FiniteVerb"), ("narrower", FORMS + "SuffixConjugation")},
    (SYRNT, "word", "vt", "perfect"): {
        ("narrower", "FiniteVerb"), ("narrower", FORMS + "SuffixConjugation")},
    (SYRNT, "word", "vt", "imperative"): {("exact", "ImperativeVerb"), ("narrower", "FiniteVerb")},
    (HITTITE, "analysis", "morph", "3SG.PST"): {
        ("narrower", "FiniteVerb"), ("narrower", "Third"), ("narrower", "Singular"),
        ("close", "Past")},
    (BHSA, "word", "vt", "ptcp"): {("exact", "Participle"), ("narrower", "PassiveVoice")},
    (EXTRA, "word", "vt", "ptcp"): {("exact", "Participle"), ("narrower", "PassiveVoice")},
    (BHSA, "word", "nametype", "topo"): {("close", "PlaceNoun")},
    (BHSA, "lex", "nametype", "topo"): {("close", "PlaceNoun")},
    (ORACC, "word", "pos", "SN"): {("narrower", "ProperNoun"), ("close", "PlaceNoun")},
    (ORACC, "word", "epos", "WN"): {("narrower", "ProperNoun"), ("close", "PlaceNoun")},
    (HITTITE, "analysis", "morph", "INF"): {("exact", "Infinitive")},
    (HITTITE, "analysis", "morph", "GN.D/L.SG"): {
        ("narrower", "ProperNoun"), ("close", "PlaceNoun"), ("narrower", "Singular")},
    (HITTITE, "analysis", "morph", "REL.NOM.SG.C"): {
        ("narrower", "Pronoun"), ("narrower", "RelativePronoun"), ("narrower", "Nominative"),
        ("narrower", "Singular"), ("close", "CommonGender")},
    # Case differs between the readings; only what both share is asserted.
    (HITTITE, "analysis", "morph", "{ a → INT.NOM.SG.N} { b → INT.ACC.SG.N}"): {
        ("narrower", "Pronoun"), ("narrower", "InterrogativePronoun"),
        ("narrower", "Singular"), ("narrower", "Neuter")},
    (HITTITE, "analysis", "morph", "PPROa.2SG.DAT/ACC"): {
        ("narrower", "Pronoun"), ("narrower", "PersReflPronoun"), ("narrower", "Second"),
        ("narrower", "Singular")},
}

# source selector, destination selector, class: links a researcher could not follow before
LINKS = (
    ((SYRIAC, "word", "sp", "nega"), (BHSA, "word", "sp", "nega"), "NegativeParticle", "exact"),
    ((SYRIAC, "word", "sp", "nega"), (EXTRA, "word", "sp", "nega"), "NegativeParticle", "exact"),
    ((HITTITE, "analysis", "morph", "INF"), (BHSA, "word", "vt", "infc"), "Infinitive", "exact"),
    ((HITTITE, "analysis", "morph", "INF"), (SYRNT, "word", "vt", "infinitive"), "Infinitive", "exact"),
    ((HITTITE, "analysis", "morph", "REL.NOM.SG.C"), (ORACC, "word", "pos", "REL"),
     "RelativePronoun", None),
    ((HITTITE, "analysis", "morph", "INDFany.NOM.SG.C"), (ORACC, "word", "pos", "XP"),
     "IndefinitePronoun", None),
    ((HITTITE, "analysis", "morph", "DEM1.NOM.SG.C"), (BHSA, "word", "sp", "prde"),
     "DemonstrativePronoun", None),
    ((SYRIAC, "word", "sp", "inrg"), (HITTITE, "analysis", "pos", "INTadv"),
     "InterrogativeAdverb", None),
    ((SYRIAC, "word", "ls", "demo"), (SYRNT, "word", "prtyp", "demonstrative"),
     "DemonstrativePronoun", None),
    ((BHSA, "word", "sp", "prps"), (SYRNT, "word", "prtyp", "personal"), "PersReflPronoun", None),
    ((BHSA, "word", "nametype", "topo"), (ORACC, "word", "pos", "SN"), "PlaceNoun", None),
    ((BHSA, "word", "nametype", "topo"), (HITTITE, "analysis", "morph", "GN.D/L.SG"),
     "PlaceNoun", None),
    ((BHSA, "word", "ls", "card"), (ORACC, "word", "pos", "NU"), "Numeral", None),
    ((SYRNT, "word", "ntyp", "common"), (BHSA, "word", "sp", "subs"), "CommonNoun", None),
    ((BHSA, "word", "vt", "ptcp"), (SYRIAC, "word", "vo", "pas"), "PassiveVoice", None),
    ((BHSA, "word", "vt", "perf"), (SYRIAC, "word", "vt", "pf"), "FiniteVerb", None),
)


class CrossCorpusGrammarLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = MappingCatalog()

    def rows(self, selector):
        corpus, node, feature, value = selector
        return self.catalog.map_native(corpus, node=node, feature=feature, value=value,
                                       corpus_version=CURRENT[corpus])

    def test_complete_dispositions(self):
        for selector, expected in ROWS.items():
            with self.subTest(selector=selector):
                rows = self.rows(selector)
                self.assertEqual({(r.relation, (r.target or "").removeprefix(OLIA)) for r in rows},
                                 expected)
                self.assertEqual(len(rows), len(expected))
                self.assertTrue(all(r.evidence for r in rows))

    def test_links_work_in_both_directions(self):
        for left, right, cls, strength in LINKS:
            for source, destination in ((left, right), (right, left)):
                with self.subTest(source=source, destination=destination):
                    query = dict(node=source[1], feature=source[2], value=source[3],
                                 source_version=CURRENT[source[0]],
                                 target_version=CURRENT[destination[0]])
                    found = lambda **kw: {
                        r.relation for r in self.catalog.find_correspondences(
                            source[0], destination[0], **query, **kw)
                        if r.target == OLIA + cls and
                        (r.destination.node, r.destination.feature, r.destination.value)
                        == destination[1:]}
                    self.assertEqual(found(include_approximate=True),
                                     {strength or "approximate-via-target"})
                    # A qualified link must never appear as an exact one.
                    self.assertEqual(found(), {"exact"} if strength else set())

    def test_hittite_alternatives_share_what_the_mapping_asserts(self):
        families = {"InterrogativePronoun": ("INT.",), "RelativePronoun": ("REL.",),
                    "DemonstrativePronoun": ("DEM1.", "DEM2/3.", "DEM3."),
                    "IndefinitePronoun": ("INDFany.",), "PersReflPronoun": ("PPROa.",),
                    "ProperNoun": ("GN.", "DN.", "PNm.", "PNf."), "PlaceNoun": ("GN.",)}
        seen = set()
        for row in self.catalog.load(HITTITE):
            cls = (row.target or "").removeprefix(OLIA)
            if row.feature != "morph":
                continue
            readings = re.findall(r"→\s*([^}]*)\}", row.value) or [row.value]
            if cls in families:
                seen.add(cls)
                self.assertTrue(all(r.startswith(families[cls]) for r in readings), row.value)
            if cls == "FiniteVerb":
                seen.add(cls)
                self.assertTrue(all(re.match(r"[123](SG|PL)\.(PRS|PST|IMP)\b", r)
                                    for r in readings), row.value)
        self.assertEqual(seen, set(families) | {"FiniteVerb"})

    def test_rejected_lookalikes_stay_unlinked(self):
        # BHSA "pers" includes the divine name (6828 of 21516 words).
        self.assertEqual(self.rows((BHSA, "word", "nametype", "pers")), ())
        # Syriac "inrg" is only "how" and "where", never a question particle.
        self.assertEqual(self.catalog.find_correspondences(
            SYRIAC, BHSA, node="word", feature="ls", value="pint",
            source_version="0.92", include_approximate=True), ())
        # HFR defines PPRO as an anaphoric, not a personal, pronoun.
        self.assertNotIn(OLIA + "PersReflPronoun", {
            r.target for r in self.rows((HITTITE, "analysis", "clitic_morph", "PPRO.3SG.C.ACC"))})
        self.assertEqual({r.relation for r in self.rows((EXTRA, "word", "vs", "peal"))},
                         {"native-only"})


if __name__ == "__main__":
    unittest.main()
