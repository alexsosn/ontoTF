# Mapping Explorer data contract — version 1

This is a generated read model, not an editable mapping authority. The source is
the validated XML MappingCatalog from one repository checkout. It includes all
declarations, including ambiguous, native-only and unsupported, individual
entities, old versions and wildcard versions. No observed corpus coverage or
ontology metadata is asserted by this initial projection.

## Generate and benchmark

```sh
python -m pip install -e .
python -m unittest tests.mapping_catalog.test_explorer_data -v
python -m scripts.pages.explorer_data --out /tmp/ontotf-explorer/catalog.json
```

The command reports counts, UTF-8 bytes and gzip bytes for the actual catalog.
It checks that mapping files are clean and independently compares the exact
XML file set and raw digests to the recorded Git tree (including ignored or
assume-unchanged file hazards) before publishing the snapshot. The input directory of build_catalog is a testing seam;
published output uses the repository mapping directory. The JSON is not committed.

## Schema

- manifest: schema_version, source_commit, catalog_digest (SHA-256 of canonical
  source manifest including raw file digests), counts, source XML paths and
  SHA-256 digests. Source commit identifies checkout, not independently verified
  corpus revision.
- corpus_versions: declaration-level corpus/version/source, not a census or
  claim of installed compatibility. Null version means wildcard, not latest.
- selectors: corpus, corpus_version, kind, node, feature, value, from_node,
  to_node. Nulls, raw Unicode and case are preserved. Node + feature is a guard;
  feature + node is a scoped feature; edge + value is an edge-value constraint.
- assertions: selector_id, source, relation, target (full IRI or null), evidence,
  note, locator (repository path, source commit, one-based map element index).
  Locator is not an XML file line number. Multiple targets remain separate.
- targets: exact IRI, namespace classification using existing progress helper,
  metadata_status. Other is an unknown namespace, not a null target. No
  HTTP/HTTPS normalization, metadata is explicitly not_collected.

IDs are prefixed SHA-256 hashes of canonical compact UTF-8 JSON arrays (including
trailing newline). Selector identity uses corpus, corpus_version, kind, node,
feature, value, from_node, to_node, in that order. Assertion identity uses
selector ID, relation, target. Version identity uses corpus, corpus_version.
Note/evidence edits, element reorder and commit changes do not change semantic IDs.
The snapshot locator and digest change when source evidence changes.

Counts are unique declared selector groups and declarations including entities,
not the existing dashboard's category-only reviewed counts. Do not equate them
with observed domains, eligible mappings or token counts. Use exact scoped
inventory compatibility and matching rules in the later corpus browser.

## Staging

This first slice supplies the generator and tests only. #464 adds the browser
and publication to existing Pages, #465 adds verified ontology labels and
definitions and scoped observations. Metadata sources must be pinned and
license/attribution reviewed before redistributing them. The package already
ships OLiA under CC-BY-3.0 with attribution (pyproject.toml); that does not
establish redistribution rights for every other ontology. No ontology content is
copied here. Benchmark before selecting a browser index or adding dependencies.
