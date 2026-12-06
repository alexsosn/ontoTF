# ontoTF

[Mapping progress dashboard](https://alexsosn.github.io/ontoTF/) (development XML catalog; available after Pages deployment). The tracker reports distinct versioned selectors, exact/qualified/nonpositive dispositions, corpus × ontology counts and schema denominators from pinned source inventories. Schema coverage means at least one positive mapping, not exhaustive value coverage. The historical P-004 work plan is displayed separately. See [tracker build and deployment](scripts/pages/README.md).

> **Architecture migration (2026-10-12):** The [researcher-first XML contract](docs/architecture/researcher-first-xml-contract.xml) and [removal plan](docs/architecture/researcher-first-removal-plan.xml) supersede the earlier batch-release design. The published v0.1.1 wheel still uses legacy resources. The development source implements an auto-discovered XML catalog (the current corpus roster comes from the XML files, not a hard-coded list); that XML functionality has not yet shipped in a tagged wheel. New contributions edit only `src/ontotf/mappings/<corpus>.xml`.


> **Next wheel candidate:** Source-built distributions from this branch are versioned **0.2.0rc1**. See [candidate scope and exact-head release gates](docs/releases/v0.2.0rc1.md). This candidate has **not** been published to GitHub Releases or PyPI, and the documented published v0.1.1 remains a different, narrower contract. The real ExtraBiblical installed-wheel smoke has passed on a prior exact head; the candidate itself still requires its own final-head CI, reviewer verification and a downloaded-asset cold install.

ontoTF is a Python semantic interoperability layer for Text-Fabric / Context-Fabric corpora. The last historical release (under the previous package name) is **v0.1.1**, a metadata-only packaging patch over the first semantic release, **v0.1.0**. The supported semantic contract remains one reviewed common ontology concept across three pinned corpus versions without guessing semantics from similar-looking feature names.

## What is shipped

One exact shared target: [OLiA Noun](http://purl.org/olia/olia.owl#Noun). Reviewed production profiles exist for:

| Corpus | Pinned upstream source | Native Noun selector |
| --- | --- | --- |
| [ETCBC BHSA](https://github.com/ETCBC/bhsa/tree/4db00e2157915495e1a4d3d57e41223df24775da) | revision `4db00e2…`, TF `2021` | `word.sp in {nmpr,subs}` |
| [ETCBC Syriac](https://github.com/ETCBC/syriac/tree/bb0eaa7e21b020a26b7566d2e495da9b1f84a919) | revision `bb0eaa7…`, TF `0.9` | `word.sp=subs` |
| [ETCBC ExtraBiblical](https://github.com/ETCBC/extrabiblical/tree/9a56288e6777bad6328856acf055c780e65dd5d9) | revision `9a56288…`, TF `0.2` | `word.sp in {nmpr,subs}` |

The differences are intentional: the reviewed Syriac encoding keeps proper nouns under `sp=subs`; BHSA and ExtraBiblical distinguish `nmpr` from `subs`. This is one selected feature value or finite set per corpus, **not** generic Boolean composition.

Public library APIs include source and cross-artifact validation (`validate_semantic_bundle`), deterministic parent/component and semantic digests, compilation (`compile_semantic_ir`), capability discovery, fresh runtime prerequisite evaluation, exact semantic resolution and execution (`execute_exact_semantic`). `load_production_noun_bundle` and `load_production_noun_bundles` expose installed production resources. Each executed corpus result contains node IDs, the exact mapping and projection, their reviews and evidence, expected/observed parent identity, prerequisite report and deterministic fingerprints.

**Trust boundary:** a production profile is authorized only for its exact reviewed parent manifest. The executor uses a current compiled IR, evaluates dependencies from the already-loaded TF API and resolves the request afresh before native selection; a caller-supplied plan or public hash cannot authorize execution on its own. Mismatched or unverified corpus data fail closed.


## Development source after v0.1.1

The published **v0.1.1** wheel remains the historical exact OLiA Noun slice described above. The current development source adds separately versioned **0.2.0 linguistic profiles** for the same pinned BHSA, Syriac, and ExtraBiblical corpus revisions. These development capabilities are **not part of the published v0.1.1 wheel**.

The expanded exact semantic atoms are OLiA `ProperNoun`, `Masculine`, `Feminine`, `Singular`, `Plural`, and `Dual`, while retaining broad `Noun`. Load them with `load_production_linguistic_bundles()` (or the singular-corpus loader) rather than the compatibility `load_production_noun_bundle(s)` APIs, which intentionally remain bound to profile 0.1.0.

Development source also exposes `SemanticConjunctionRequest` and `execute_exact_conjunction` for exact AND queries over independently reviewed semantic atoms. For example, `Noun AND Plural AND Feminine` is resolved separately for every atom and corpus, then intersected on the shared reviewed word-node domain; `ProperNoun AND Feminine` uses `sp=nmpr` in BHSA/ExtraBiblical but `ls=prop` in Syriac. Every atom retains its own mapping, projection, evidence, review, prerequisite, and plan fingerprints. Conjunction fails closed if an atom cannot resolve exactly or if the participating plans do not share one component and node type in that corpus.

That 0.2.0 conjunction functionality is intentionally bounded: it does not add `CommonNoun`, nominal state, verbal-stem **ontology equivalence**, negation/OR, or a generic boolean query language. The later 0.3.0 Verb release and native-only stem dispositions are described separately below.


## Current development coverage (not part of v0.1.1)

The source tree also includes separately versioned **0.3.0 OLiA Verb** profiles for BHSA, Syriac, and ExtraBiblical. Each independently reviewed positive projection is limited to its pinned `word.sp=verb` category, represented by `http://purl.org/olia/olia.owl#Verb`; it does **not** equate verbal stems, tense, voice, lexemes, or words between corpora. Use `load_production_verb_bundle(corpus_id)` explicitly. The historical Noun and 0.2.0 linguistic profile loaders retain their original versioned behavior.

P-004's separately reviewed native coverage successors now account for **35 of 219** BHSA semantic items (8 exact common-target, **27 reviewed native-only** verbal-stem items), **7 of 74** Syriac items (7 exact common-target), and **8 of 136** ExtraBiblical items (8 exact common-target). The four other corpora are still at zero *production-reviewed* items in this particular P-004 snapshot. These are counts of reviewed **semantic item dispositions**, not mapped word tokens or claims of complete OLiA coverage.

The historical [I-026 work queue](docs/research/data/generated/i026/p004-work-queue.json) intentionally remains pinned to baseline manifests. Development now publishes a separate versioned [P-004 current production queue](docs/research/data/generated/i027d/p004-current-work-queue.json), regenerated by `python scripts/coverage/build_i027d_current_queue.py --check` from an explicit [seven-corpus manifest selection](docs/research/data/i027d/p004-current-manifest-selection.json). That snapshot preserves the **934 semantic items / 15 technical exclusions** and existing workstream ownership; it does not automatically select later releases or promote unreviewed research to production.

## XML cross-corpus lookup (current main branch)

The source checkout reads `src/ontotf/mappings/<corpus>.xml` directly. It does not generate a release profile for each new mapping. For example:

```python
from ontotf import find_across_corpora, find_by_target, find_correspondences, list_corpora

print(list_corpora())  # discovered automatically from packaged XML files
matches = find_correspondences(
    "bhsa", "syriac", node="word", feature="sp", value="nmpr", target_version="0.92"
)
for match in matches:
    print(match.target, match.destination.feature, match.destination.value,
          match.relation, match.scope)

# Given one native category, find equivalent categories in every OTHER corpus.
for match in find_across_corpora(
    "tlhdig-tf", node="analysis", feature="pos", value="ADV"
):
    print(match.destination.corpus, match.destination.node,
          match.destination.feature, match.destination.value)

# Search an ontology class in every installed corpus without knowing native names.
for mapping in find_by_target("http://purl.org/olia/olia.owl#Noun"):
    print(mapping.corpus, mapping.node, mapping.feature, mapping.value)

# The same call also finds native node categories, e.g. observed text tokens.
for mapping in find_by_target("http://purl.org/olia/olia.owl#Token"):
    print(mapping.corpus, mapping.node, mapping.feature, mapping.kind)
```

By default, reverse ontology lookup returns exact `node` and `value` category mappings. Filter with `kind="node"` or `kind="value"` when required. Feature/property, edge and individual `entity` mappings require an explicit `kind` argument. `include_approximate=True` permits reviewed approximate positive relationships, but never promotes ambiguous or native-only declarations.

This finds shared **category** mappings, not word-token alignments. The XML catalog supports Syriac TF 0.9 and 0.92, and Pseudepigrapha TF 1.0 and 1.1. For a native selector reviewed in multiple versions, specify `corpus_version` in `map_native` or `source_version` in `find_correspondences`; optionally constrain the destination with `target_version`. Reverse lookup returns version-labelled rows for all reviewed versions. Historical installed profiles below remain separately pinned. `resolve_nodes(api, mapping, corpus_version="...")` can execute an **exact** native node category or a positive feature-value selector against an already loaded, source-version-compatible TF API. For XML mappings pinned to a `corpusVersion`, supplying `corpus_version` is mandatory; omission and mismatches fail closed. The supplied version is a caller assertion, **not** authentication of the local corpus bytes. A node-category mapping can have an optional **native surface-feature presence** condition. For example, the source-pinned BHSA `word.g_word` category includes only text-bearing native word nodes, not inferred lexical or cross-corpus token identities:

```python
from ontotf import MappingCatalog, resolve_nodes

def bhsa_source_word_token_ids(loaded_bhsa_api):
    catalog = MappingCatalog()
    mapping, = catalog.map_native(
        "bhsa", kind="node", node="word", feature="g_word",
        corpus_version="2021",
    )
    return resolve_nodes(loaded_bhsa_api, mapping, corpus_version="2021")
```

The caller must independently load the pinned BHSA TF corpus; ontoTF does not download it. The returned IDs are **native BHSA node IDs only**. Other corpora may use different surface feature names, and an empty or missing source surface is excluded by the condition. Do not infer token alignment, source word identity, lexical sense or physical inscription from an ontology-category match.

### Directed edge categories

An XML `kind="edge"` selector accepts optional `from`, `to` and `value` attributes. Omitting `value` describes the whole edge feature in that direction; specifying it describes only edges with that native value. For example, TLHdig's `joined=direct` is distinct from `joined=indirect`. A value-specific declaration does not imply a mapping for the whole edge.

```xml
<!-- Source-native disposition, not an asserted ontology equivalence -->
<map kind="edge" feature="joined" from="fragment" to="fragment"
     value="direct" relation="native-only"/>
```

Use `map_native(corpus, kind="edge", feature=..., from_node=..., to_node=..., value=...)` for exact selector lookup. Reverse ontology lookup requires `kind="edge"`. Cross-corpus edge correspondence preserves whole-edge versus value-specific granularity; it does not infer a reverse, transitive, or individual identity relationship. `resolve_edges(api, mapping, corpus_version=...)` executes an exact positive mapping against a loaded TF API and returns sorted directed native endpoint pairs. It requires an explicitly compatible version for pinned mappings, rejects value constraints on unvalued features and does not execute cross-version node maps. Approximate/native-only/ambiguous declarations are not executable.

To add a new corpus or a reviewed category, edit its authoritative `src/ontotf/mappings/<corpus>.xml`; no per-corpus registration or generated release ledger is required. A **wheel built from the current development source** packages the same XML mapping files. The published `v0.1.1` wheel predates this XML runtime.

## BHSA native word-to-lexeme lookup (development source only)

The pinned [BHSA 2021](https://github.com/ETCBC/bhsa/tree/4db00e2157915495e1a4d3d57e41223df24775da) Text-Fabric corpus contains **426,590 word slots** and **9,230 lexeme nodes**. Each `lex` node covers its occurrences through `oslots`. The official ETCBC [lexicon program](https://github.com/ETCBC/bhsa/blob/4db00e2157915495e1a4d3d57e41223df24775da/programs/lexicon.py) uses `L.u(word, otype="lex")` to find the lexical node. The new development-source API provides this lookup without equating lexical entries by shared spelling or English gloss.

Load your own **exact pinned TF 2021 source**, including the lexical features, before calling:

```python
from tf.fabric import Fabric
from ontotf import resolve_bhsa_word_lexeme

tf = Fabric(locations="/path/to/pinned/bhsa/tf/2021", silent="deep")
api = tf.load("lex voc_lex_utf8 languageISO")  # otype/oslots and TF L are standard
if api is None or api is False:
    raise RuntimeError("Could not load BHSA 2021 Text-Fabric")

link = resolve_bhsa_word_lexeme(
    api, 17,
    source_revision="4db00e2157915495e1a4d3d57e41223df24775da",
)
print(link.word_node_id, link.lex_node_id)
print(link.lexical_form.entry_iri)   # source-revision + original lex node identity
print(link.lexical_form.form_iri)    # derived, not a source-native Form node
print(link.lexical_form.written_rep) # idealized voc_lex_utf8, not a token surface
```

The lookup uses the **native edge** (reverse `oslots` via `L.u`) and verifies the source word's disambiguated `lex` and `languageISO` against the resolved lexical node. Zero or multiple lex memberships, mismatched IDs, missing native features, and the wrong pinned revision fail closed. The returned `lexical_form` reuses the existing [BHSA derived Form preview](src/ontotf/bhsa_lexical_preview.py), preserving the separate OntoLex `LexicalEntry` and `Form` identities; it remains an **unreviewed derived representation**, not a published RDF ontology authority or a `canonicalForm` claim.

Do not infer `LexicalSense` or `skos:Concept` from `gloss`, and do not equate two lexemes sharing `lex0` or `voc_lex_utf8`. The method takes a caller-supplied pinned revision: that argument does not authenticate the contents of an arbitrary TF checkout. Corpus data are not distributed with the package. This capability is **not in the published v0.1.1 wheel**.

## Lexical occurrence queries: source-specific limits

See the [pinned lexical occurrence audit](docs/research/current-lexical-attestation-audit.md) for BHSA, SyrNT, TLHdig and ORACC, including native TF query examples and counting units.

**SyrNT TF 0.1:** do not use lexeme `oslots` membership or lexeme containment for lexical frequency/attestations. At the pinned revision, 106,338 of 109,640 word-to-lexeme memberships disagree with the source word's lexeme label ([#455](https://github.com/alexsosn/ontoTF/issues/455)). For a source-label query, select word nodes by the native `lexeme` feature, rather than traversing these faulty memberships. This workaround is not an independent sense identity or a corrected graph.

For TLHdig, use the actual `lexeme`, `analyses` and `selected` edges; do not treat lex-node slot anchors as occurrences or count unselected analyses as established attestations. For ORACC, use the incoming `word_lex` edges; compound occurrences can link to several entries. No FrAC vocabulary has been admitted to the production catalog.

## Real-source installed-wheel acceptance (development CI)

The exact-head release smoke now builds a **fresh wheel**, installs it into a
separate Python environment together with Text-Fabric 13.1.1, and runs
[`real_extrabiblical.py`](scripts/acceptance/real_extrabiblical.py) **outside
the source checkout**. CI obtains the original node/slot, section, POS, surface and text-format TF
features from the pinned
[ETCBC ExtraBiblical TF 0.2 revision](https://github.com/ETCBC/extrabiblical/tree/9a56288e6777bad6328856acf055c780e65dd5d9/tf/0.2).
The smoke verifies actual TF selections against the frozen R-005 counts:
39,862 word slots, 39,560 populated surface tokens, 12,225 `sp=subs`
words and 723 `sp=nmpr` words. It also tests OLiA Noun cross-corpus
category discovery, negative native-only categories and wrong-version rejection.

To repeat the semantic portion with independently acquired pinned files:

```bash
python -m pip install -e . 'text-fabric==13.1.1'
python scripts/acceptance/real_extrabiblical.py --tf-dir /path/to/extrabiblical/tf/0.2
```

This is one full **real source TF corpus slice**, not real multi-corpus token
alignment or a test of all nine upstream corpora. The script's source-version
argument and expected counts are not proof that arbitrary local bytes come from
that revision; CI uses commit-pinned download paths. The published v0.1.1 wheel
predates the XML runtime, so this release smoke applies to a wheel built from
the current source.

## Agent access (development)

The optional [ontoTF MCP server](docs/agent-mcp.md) exposes the installed XML catalog to agents over local stdio. Use it alongside Context-Fabric MCP for evidence-bearing native mapping discovery before querying actual corpora.

## Installation

Python 3.12 or newer (Python 3.14 recommended; CI tests 3.12–3.15). Install the current development package from this checkout:

```sh
python -m pip install -e .
```

The examples below use `import ontotf`. Existing serialized identifiers of the historical JSON runtime retain their original spellings for compatibility with reviewed artifacts and digests; they are not distribution or import names. The XML catalog does not depend on these identifiers. For local-corpus execution, separately install [Text-Fabric](https://github.com/annotation/text-fabric) (`python -m pip install text-fabric`). No PyPI publication of the renamed package is claimed. The [historical v0.1.1 release](https://github.com/alexsosn/ontoTF/releases/tag/v0.1.1) retains its original distribution and import name and its original Python >=3.10 requirement; use documentation at that tag for its installation and API examples.

Corpus files are **not bundled**. ontoTF does not download, load or update BHSA, Syriac or ExtraBiblical; you must obtain source corpora independently and respect their licenses. The separately bundled pinned OLiA ontology is CC BY 3.0 with its `ATTRIBUTION.txt` and `LICENSE.data`; ontoTF-authored code and mapping/profile metadata are MIT. BHSA corpus data have distinct CC BY-NC 4.0 terms.

## First success with real BHSA data

Prerequisite: obtain the `.tf` files in the `tf/2021` directory from the **pinned** [ETCBC BHSA revision `4db00e2157915495e1a4d3d57e41223df24775da`](https://github.com/ETCBC/bhsa/tree/4db00e2157915495e1a4d3d57e41223df24775da/tf/2021). Set `BHSA_TF_DIR` to the local directory *containing `otype.tf`, `sp.tf`, and the other original `.tf` files*, not its parent. Do not edit these files. This workflow uses the local `tf.fabric.Fabric` API and does not ask Text-Fabric to download an app or corpus.

```bash
export BHSA_TF_DIR=/absolute/path/to/bhsa/tf/2021
python - <<'PY'
import os
from pathlib import Path
from tf.fabric import Fabric
from ontotf import (
    LoadedComponentContext, LoadedCorpusContext,
    SemanticKey, SemanticResolveRequest,
    load_production_noun_bundle, validate_semantic_bundle,
    compile_semantic_ir, execute_exact_semantic,
    tf_payload_digest, parent_manifest_digest,
)

# Observe actual local TF bytes; never pass the expected digest as an observation.
tf_dir = Path(os.environ["BHSA_TF_DIR"]).expanduser()
observed_component = tf_payload_digest(tf_dir)
bundle = load_production_noun_bundle("bhsa")
validated = validate_semantic_bundle(bundle)
expected_component = bundle.expected_parent_manifest.data["components"][0]
if observed_component != expected_component["content_digest"]:
    raise SystemExit("BHSA TF payload is not the pinned 2021 release; check BHSA_TF_DIR and revision")
observed_manifest = {
    "algorithm": "tfont-parent-components-sha256-v1",
    "components": [{
        "component_id": "bhsa-tf",
        "kind": "tf-payload",
        "identity_algorithm": "tfont-tf-files-sha256-v1",
        "content_digest": observed_component,
    }],
}
observed_parent = parent_manifest_digest(observed_manifest)
if observed_parent != validated.expected_parent_manifest_digest:
    raise SystemExit("BHSA parent identity differs from the reviewed production profile")

TF = Fabric(locations=str(tf_dir), silent="deep")
api = TF.load("sp")  # otype is a standard loaded TF feature
if api is None or api is False:
    raise SystemExit("Text-Fabric could not load the local BHSA sp feature")
component = LoadedComponentContext(
    component_id="bhsa-tf", content_digest=observed_component, api=api,
)
context = LoadedCorpusContext(
    corpus_id="bhsa", parent_manifest_digest=observed_parent,
    components=(component,),
)
ir = compile_semantic_ir((validated,))
request = SemanticResolveRequest(
    key=SemanticKey(
        profile_id="linguistic", capability_id="linguistic.part-of-speech",
        target="http://purl.org/olia/olia.owl#Noun",
        formal_kind="class", semantic_role="annotation-value",
    ),
    corpora=("bhsa",),
)
result = execute_exact_semantic(ir, request, (context,))
row = result.corpora[0]
print("BHSA noun nodes:", len(row.nodes), "first five:", row.nodes[:5])
print("Native mapping:", row.plan.mapping_id, "projection:", row.plan.projection_id)
print("Reviews:", row.plan.mapping_review.review_id, row.plan.projection_review.review_id)
print("Parent state:", row.plan.parent_state, "resolution:", result.resolution.resolution_fingerprint)
PY
```

To query all three corpora, load the other two **pinned** local TF APIs, separately hash their actual payloads and parent manifests, call `load_production_noun_bundles()`, validate/compile all three, then supply three `LoadedCorpusContext` objects and `corpora=("bhsa", "syriac", "extrabiblical")`. The installed profiles determine each corpus's native selector; the caller does not translate `Noun` into `sp` values manually.

## Supported boundaries and verification

This release supports the exact OLiA Noun slice only. It does **not** implement approximate alignment, a broad POS ontology, same-corpus multi-binding composition, generic query-language planning, MCP, remote ontology dereferencing, corpus acquisition or universal cross-corpus compatibility. Different corpus revisions require independently reviewed profiles, not an override flag.

The [clean-wheel acceptance runner](scripts/acceptance/v01_noun.py) tests the complete public three-corpus path and provenance using **API doubles** (not actual downloaded corpora) under Python 3.10/3.12. A separate Context-Fabric integration smoke uses a small genuine loaded CF corpus. Native corpus semantics are based on independently reviewed pinned source evidence; CI is not a claim of live real-three-corpus execution. See [v0.1.1 patch notes](docs/releases/v0.1.1.md), the historical [v0.1.0 release notes](docs/releases/v0.1.0.md), and [release tracker](https://github.com/alexsosn/ontoTF/issues/142).

## Development and architecture

The foundation also provides strict JSON/YAML source loading, JSON Schema contracts, RFC 8785/JCS canonicalization, semantic/evidence/review digest validation, and exact parent identity for files, directories and `.tf` payloads. Common ontology mapping authority is explicitly reviewed rather than inferred from labels. [AGENTS.md](AGENTS.md) defines the research/plan/TDD/adversarial-review loop; [P-003 architecture](docs/plans/P-003-common-ontology-semantic-adapter.md) documents the broader design. [GitHub Issues](https://github.com/alexsosn/ontoTF/issues) tracks remaining work.
