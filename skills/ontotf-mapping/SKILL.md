---
name: ontotf-mapping
description: Discover reviewed ontology mappings and cross-corpus native selectors before querying Text-Fabric corpora with Context-Fabric MCP.
license: MIT
compatibility: Requires ontoTF MCP; Context-Fabric MCP is used for actual corpus discovery, loading and queries.
---

# Cross-corpus research with ontoTF

1. Call `ontotf_list_corpora` to discover catalog IDs, sources and reviewed TF dataset versions. The IDs are not Context-Fabric resource IDs.
2. With Context-Fabric, call `list_available_corpora` and `describe_available_corpus`, then load the intended version using its documented workflow. Verify the source repository, resolved revision, dataset version, native node types and features. If the mapping evidence or version does not apply to the observed source, stop and disclose the mismatch.
3. If you know a native selector, call `ontotf_map_native` or `ontotf_correspondences`, supplying the observed source dataset version. If you know an ontology IRI, use `ontotf_find_by_target`. If you know neither, use `ontotf_browse_mappings` with corpus, node or feature filters. Follow `next_offset` when needed, repeating the same filters.
4. Use only appropriate exact native selectors for an exact category query. Keep node type, feature, value, edge direction and optional populated-feature condition. Separate approximate findings and request explicit opt-in before including them. Verify schema and query syntax against the loaded Context-Fabric server; this plugin neither compiles search syntax nor executes a corpus query.
5. Report evidence links, original native selectors, mapping relation, category versus entity scope, source revision, TF dataset version and corpus query. A shared ontology category does not align individual tokens. An entity candidate is unverified. Missing declarations, native-only, ambiguous or unsupported dispositions do not establish absence in the actual corpus.

Example: `ontotf_correspondences(source_corpus="bhsa", source_version="2021", target_corpus="syriac", target_version="0.9", node="word", feature="sp", value="subs")` discovers an exact shared OLiA Noun category. It does not assert that any Hebrew and Syriac words are the same individual or that the categories exhaust all nouns. Inspect the returned evidence and the actual corpus versions before constructing separate native searches.

Do not write mapping rows, modify loaded corpora, invent absent mappings, equate glosses or dereference returned ontology IRIs automatically. For a missing mapping, report the native selector and evidence needed for review upstream.
