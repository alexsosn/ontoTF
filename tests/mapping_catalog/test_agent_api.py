"""Agent-facing contract, grounded in the installed XML catalog."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ontotf import agent_api
from ontotf.xml_mappings import MappingCatalog, MappingError

NOUN = "http://purl.org/olia/olia.owl#Noun"


class AgentCatalogTests(unittest.TestCase):
    def test_discovery_lists_source_versions(self):
        corpora = {row["corpus"]: row for row in agent_api.list_corpora()["corpora"]}
        self.assertIn("2021", corpora["bhsa"]["versions"])
        self.assertEqual(corpora["bhsa"]["sources"], ["ETCBC/bhsa"])
        self.assertTrue({"0.9", "0.92"} <= set(corpora["syriac"]["versions"]))

    def test_cross_corpus_real_categories_preserve_evidence(self):
        result = agent_api.correspondences(
            "bhsa", "2021", target_corpus="syriac", target_version="0.9",
            node="word", feature="sp", value="subs")
        self.assertEqual(result["total"], 1)
        match = result["matches"][0]
        self.assertEqual((match["scope"], match["relation"]), ("category", "exact"))
        self.assertEqual(match["destination"]["value"], "subs")
        self.assertEqual(match["destination"]["corpus_version"], "0.9")
        self.assertEqual(match["target"], NOUN)
        self.assertIn("4db00e2", match["source"]["evidence"])
        self.assertIn("bb0eaa7", match["destination"]["evidence"])
        self.assertEqual([(m["relation"], m["target"]) for m in result["source_mappings"]],
                         [("exact", NOUN), ("close", NOUN.replace("#Noun", "#CommonNoun"))])
        self.assertEqual(result["source_mappings"][0], match["source"])

    def test_native_only_distinct_from_absent_and_wrong_version(self):
        result = agent_api.correspondences(
            "syriac", "0.9", target_corpus="bhsa",
            node="word", feature="ls", value="focp")
        self.assertEqual(result["total"], 0)
        self.assertEqual(result["source_mappings"][0]["relation"], "native-only")
        self.assertEqual(agent_api.map_native("syriac", "0.9", node="word",
                                             feature="sp", value="not-a-code")["mappings"], [])
        with self.assertRaises(MappingError):
            agent_api.map_native("bhsa", "2099", node="word", feature="sp", value="subs")
        with self.assertRaises(ValueError):
            agent_api.map_native("bhsa", "", node="word", feature="sp", value="subs")
        with self.assertRaises(ValueError):
            agent_api.correspondences("bhsa", "2021", target_version="0.9",
                                      node="word", feature="sp", value="subs")

    def test_reverse_and_pagination(self):
        result = agent_api.find_by_target(NOUN, corpus="extrabiblical", limit=1)
        self.assertGreaterEqual(result["total"], 2)
        self.assertEqual(result["next_offset"], 1)
        following = agent_api.find_by_target(NOUN, corpus="extrabiblical", offset=1, limit=1)
        self.assertNotEqual(result["mappings"], following["mappings"])
        self.assertEqual(result["total"], following["total"])
        for bad in (0, -1, 201, True):
            with self.assertRaises(ValueError):
                agent_api.find_by_target(NOUN, limit=bad)
        with self.assertRaises(ValueError):
            agent_api.find_by_target(NOUN, offset=-1)

    def test_approximation_requires_opt_in(self):
        pronoun = "http://purl.org/olia/olia.owl#Pronoun"
        exact = agent_api.find_by_target(pronoun, corpus="bhsa")
        approximate = agent_api.find_by_target(pronoun, corpus="bhsa", include_approximate=True)
        self.assertFalse(any(m["value"] == "prps" for m in exact["mappings"]))
        self.assertTrue(any(m["value"] == "prps" and m["relation"] == "narrower"
                            for m in approximate["mappings"]))

    def test_browse_and_version_filter(self):
        result = agent_api.browse_mappings("syriac", corpus_version="0.9",
                                           kind="value", node="word", feature="ls")
        self.assertTrue(result["mappings"])
        self.assertTrue(all(m["corpus_version"] == "0.9" for m in result["mappings"]))
        self.assertIn("native-only", {m["relation"] for m in result["mappings"]})
        with self.assertRaises(ValueError):
            agent_api.browse_mappings("syriac", kind="typo")
        with self.assertRaises(MappingError):
            agent_api.browse_mappings("syriac", corpus_version="2099")

    def test_shared_entity_iri_never_becomes_identity(self):
        # A synthetic fixture tests transport of the existing catalog contract;
        # it does not assert the existence of any real cross-corpus entity links.
        with TemporaryDirectory() as directory:
            for corpus in ("a", "b"):
                Path(directory, f"{corpus}.xml").write_text(
                    f'<mappings corpus="{corpus}" source="fixture" corpusVersion="1">'
                    '<map kind="entity" node="word" feature="id" value="x" '
                    'relation="exact" target="urn:fixture:1"/></mappings>', encoding="utf-8")
            catalog = MappingCatalog(directory)
            with patch.object(agent_api, "MappingCatalog", return_value=catalog):
                result = agent_api.correspondences(
                    "a", "1", target_corpus="b", target_version="1",
                    kind="entity", node="word", feature="id", value="x")
                direct = agent_api.map_native("a", "1", kind="entity",
                                              node="word", feature="id", value="x")
                reverse = agent_api.find_by_target("urn:fixture:1", kind="entity")
            for row in direct["mappings"] + reverse["mappings"]:
                self.assertEqual(row["scope"], "entity-candidate")
                self.assertIs(row["identity_verified"], False)
                self.assertEqual(row["relation"], "exact")
            self.assertEqual(result["matches"][0]["scope"], "entity-candidate")
            self.assertEqual(result["matches"][0]["relation"], "unverified")

    def test_invalid_selector_rejected(self):
        with self.assertRaises(ValueError):
            agent_api.map_native("bhsa", "2021", feature="sp")
        with self.assertRaises(ValueError):
            agent_api.map_native("bhsa", "2021", kind="node", node="word", value="subs")
        with self.assertRaises(MappingError):
            agent_api.browse_mappings("../bhsa")


if __name__ == "__main__":
    unittest.main()
