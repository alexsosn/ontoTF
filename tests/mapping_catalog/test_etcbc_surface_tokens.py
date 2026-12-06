"""Source-attested ETCBC word tokens mapped by populated TF surface forms."""
from __future__ import annotations

import unittest
import json
from pathlib import Path
from ontotf.xml_mappings import MappingCatalog, MappingError, resolve_nodes

TOKEN = "http://purl.org/olia/olia.owl#Token"
TX12 = "http://www.cidoc-crm.org/extensions/crmtex/TX12_Grapheme_Sequence"
# Frozen R-005 evidence: corpus, TF version, surface feature, source pin,
# observed non-null source-feature values, total native word slots.
CASES = (
    ("bhsa", "2021", "g_word", "4db00e2157915495e1a4d3d57e41223df24775da", 426590, 426590),
    ("extrabiblical", "0.2", "g_word", "9a56288e6777bad6328856acf055c780e65dd5d9", 39560, 39862),
    ("syriac", "0.9", "g_cons_utf8", "bb0eaa7e21b020a26b7566d2e495da9b1f84a919", 359508, 360193),
    ("syrnt", "0.1", "word", "dae3eb6ff62b9b272fb503646796c25d248175ce", 109640, 109640),
)


class EtcSourceTokensTests(unittest.TestCase):
    def test_each_pinned_real_surface_feature_has_one_exact_node_class(self):
        catalog = MappingCatalog()
        for corpus, version, feature, sha, count, total in CASES:
            with self.subTest(corpus=corpus):
                rows = catalog.map_native(
                    corpus, kind="node", node="word", feature=feature,
                    corpus_version=version,
                )
                rows = tuple(row for row in rows if row.relation == "exact")
                self.assertEqual(len(rows), 1)
                self.assertEqual(
                    (rows[0].relation, rows[0].target, rows[0].corpus_version),
                    ("exact", TOKEN, version),
                )
                self.assertIn(sha, rows[0].evidence)
                self.assertIn(rows[0], catalog.find_by_target(
                    TOKEN, corpus=corpus, kind="node",
                ))
                # No unconditional category assertion on potentially empty slots.
                self.assertEqual(catalog.map_native(
                    corpus, kind="node", node="word",
                ), ())
                self.assertEqual(catalog.map_native(
                    corpus, kind="entity", node="word",
                    feature=feature, value="same spelling",
                ), ())
                self.assertGreater(count, 0)
                self.assertLessEqual(count, total)

    def test_syrnt_written_sequence_is_qualified_and_not_executable(self):
        catalog = MappingCatalog()
        rows = catalog.map_native(
            "syrnt", kind="node", node="word", feature="word", corpus_version="0.1",
        )
        self.assertIn(("exact", TOKEN), {(row.relation, row.target) for row in rows})
        qualified, = (row for row in rows if row.target == TX12)
        self.assertEqual(qualified.relation, "close")
        self.assertEqual(catalog.find_by_target(TX12, corpus="syrnt", kind="node"), ())
        self.assertIn(qualified, catalog.find_by_target(
            TX12, corpus="syrnt", kind="node", include_approximate=True,
        ))
        with self.assertRaisesRegex(MappingError, "requires an exact category"):
            resolve_nodes(None, qualified, corpus_version="0.1")

    def test_release_census_agrees_with_each_pinned_source_selector(self):
        repo_root = Path(__file__).resolve().parents[2]
        for corpus, version, feature, pin, observed, total in CASES:
            with self.subTest(corpus=corpus):
                path = (repo_root / "docs" / "research" / "data" /
                        "generated" / "r005" / f"{corpus}.json")
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(record["revision"], pin)
                self.assertEqual(record["tf_version"], version)
                self.assertEqual(record["slot_type"], "word")
                self.assertEqual(record["node_types"]["word"], total)
                native = record["node_features"][feature]
                self.assertIn("word", native["applies_to"])
                self.assertEqual(native["nodes_with_value"], observed)

    def test_native_tf_execution_only_selects_populated_carriers(self):
        catalog = MappingCatalog()

        class Otype:
            def s(self, kind):
                assert kind == "word"
                return (1, 2, 3, 4)

        class Surf:
            def v(self, node):
                return {1: "ܡܠܬܐ", 2: None, 3: "", 4: "בָּרָא"}[node]

        class API:
            class F:
                otype = Otype()

            def Fs(self, feature):
                assert feature in {x[2] for x in CASES}
                return Surf()

        api = API()
        for corpus, version, feature, _, _, _ in CASES:
            with self.subTest(corpus=corpus):
                row, = (row for row in catalog.map_native(
                    corpus, kind="node", node="word", feature=feature, corpus_version=version
                ) if row.relation == "exact" and row.target == TOKEN)
                self.assertEqual(
                    resolve_nodes(api, row, corpus_version=version), (1, 4),
                )
                with self.assertRaisesRegex(
                    MappingError, "loaded corpus version"
                ):
                    resolve_nodes(api, row, corpus_version="wrong")

    def test_exact_categories_join_but_do_not_identify_occurrences(self):
        catalog = MappingCatalog()
        for corpus, version, feature, _, _, _ in CASES:
            for destination in ("pseudepigrapha", "bhsa", "syrnt"):
                if destination == corpus:
                    continue
                with self.subTest(corpus=corpus, destination=destination):
                    joins = catalog.find_correspondences(
                        corpus, destination, kind="node",
                        node="word", feature=feature, source_version=version,
                    )
                    self.assertTrue(joins)
                    self.assertEqual({j.target for j in joins}, {TOKEN})
                    self.assertEqual(
                        {(j.relation, j.scope) for j in joins},
                        {("exact", "category")},
                    )


if __name__ == "__main__":
    unittest.main()
