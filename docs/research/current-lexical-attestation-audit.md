# Lexical occurrence and attestation research (#454)

## Decision

Keep the existing seven-model catalog scope. FrAC is promising for attestations
and corpus frequencies, but do not add FrAC targets or a new runtime/ledger in
this batch. Native lexical navigation is already possible in the sound source
graphs. Correct and validate source membership first.

Reviewed the OntoLex-FrAC [specification source](https://github.com/ontolex/frequency-attestation-corpus-information/blob/174e59e37d64f2f7a538a4273f4690a225a1397c/index.md)
and [generated ontology](https://github.com/ontolex/frequency-attestation-corpus-information/blob/174e59e37d64f2f7a538a4273f4690a225a1397c/owl/frac.ttl)
at commit 174e59e37d64f2f7a538a4273f4690a225a1397c (ontology blob
12d70a100ea32570ba90328026a4ddce32cf1b75).
The namespace is `http://www.w3.org/ns/lemon/frac#`. The pinned ReSpec template
uses CG-DRAFT. The generated vocabulary uses `LexicalAttestation` and
`ObservableFrequency`, not the earlier `Attestation` and `Frequency` class
names. No standalone license was found at LICENSE, LICENSE.md, LICENSE.txt
or COPYING at that pin; confirm terms before vendoring or adopting the module.
The pinned vocabulary was inspected, not copied into this repository.

The direction of `frac:attestation` is Observable → LexicalAttestation.
`frac:locus` locates an attestation; `frac:observedIn` associates an observation
with its source; `frac:frequency` links an observable to an observation of
frequency, not a bare integer. Annotating a source text span with a lexical
resource is also described using Web Annotation. None of these properties
is an exact equivalent of a TF occurrence→lexeme edge. Do not equate an
alternative analysis with a confirmed attestation, a spelling with a sense,
or a lexeme node's slot anchor with all its attestations.

## Direct source audit

| Source pin | Lexical graph | Verified observations |
| --- | --- | --- |
| [BHSA 2021](https://github.com/ETCBC/bhsa/tree/4db00e2157915495e1a4d3d57e41223df24775da/tf/2021) | lex → oslots | 9,230 lex nodes, 426,590 word slots, one membership per word, zero disambiguated lex-label mismatches |
| [SyrNT 0.1](https://github.com/ETCBC/syrnt/tree/dae3eb6ff62b9b272fb503646796c25d248175ce/tf/0.1) | lexeme → oslots | 3,038 lexeme nodes, 109,640 words; 106,338 memberships contradict the native word.lexeme label |
| [TLHdig 0.4.0](https://github.com/alexsosn/TLHdig-TF/tree/e954600d9f9cc7f16570729813cf6bf3954b8f6d/tf/0.4.0) | word → analyses → lexeme; valued selected | 1,626,939 analysis links, 1,582,460 analysis-to-lex links, 461,223 selected edges |
| [ORACC 1.0.0 (TF 0.4.0)](https://github.com/alexsosn/ORACC-TF/blob/60db4b724a687c0f425e78eae924fce89454e106/docs/reference/words-and-lexemes.md) | word_lex | 289,205 linked words and 289,824 edges (609 words with two links, five with three); documented and frozen actual census, not re-decoded archive in this batch |

For BHSA, SyrNT and TLHdig, independently retrieved the raw pinned TF Git
blobs, expanded explicit source/target ranges and implicit consecutive
source nodes, and reconciled with the actual otype intervals. The arrays
below identify the evidence; no corpus content is redistributed. All tested
links were within the native source/target type ranges. The BHSA and SyrNT
memberships partition the word slots; that cardinality check alone does not
validate the labels.

### BHSA: use the native lexical membership

Blob SHA: oslots b389833f7624bb252dd2cf25cf798d4a6a82cc1b,
lex 234224440026af0b2da9ece3dbeebfbf8da9ad6c,
lex_utf8 53163b949b67d32b8158c177457ef50d991fcadf.
There are 7,189 distinct lex_utf8 labels for 9,230 lexical nodes; 1,426
labels occur on multiple lex nodes (3,467 nodes involved). All 426,590
word.lex values agree with the owning lex.lex value, but 164,034
lex_utf8 values differ from the owning node's lex_utf8. Neither
spelling equality nor even the disambiguated lex string alone is a
cross-language identity. The existing BHSA resolver additionally checks
languageISO and fails closed on inconsistent membership.

Use the existing pinned resolver for word→entry, and for entry→occurrences
read its native slots rather than group on lex_utf8:

```python
# Already loaded and independently verified BHSA 2021 TF API.
lex_id = 1437609
words = set(api.E.oslots.f(lex_id))
assert len(words) == 50272
assert all(api.F.otype.v(w) == "word" for w in words)
assert all(api.F.lex.v(w) == api.F.lex.v(lex_id) for w in words)
```

This count and source-node ID were independently verified from the raw
files; the Python snippet itself was not executed against a loaded TF API
in this batch.

### SyrNT: upstream membership bug (#455)

Blob SHA: oslots db8b955ec172a5033305e68d0249f315f219f92a,
lexeme 620ad3cfeb1c02430255acfb2d25bb3c6075f363,
lexeme_sedra 153cb5a87c76b9c0168bb4fbe320e48fb9bf4569.
Only 3,302 of 109,640 word labels agree with their owning lexical node;
106,338 disagree (also in SEDRA). 2,705 of 3,038 groups have at least one
mismatch. Example: lexeme node 109933 (David) contains slots 6 and 7,
but slot 7 has the same lexeme label as lexical node 109932 (son).
The [converter](https://github.com/ETCBC/syrnt/blob/dae3eb6ff62b9b272fb503646796c25d248175ce/programs/tfFromSyrnt.py#L216-L230)
only advances the current lexeme node for a new label, and always adds
the current node to the context even when a previous label recurs.

All 3,038 distinct word-level Unicode labels occur on exactly one lexical
node. Thus a source-label query is a usable workaround, not a repair of
oslots or an independently disambiguated sense identity. Do not use
lexeme containment for frequency or attestation in this artifact.

```python
# Already loaded and independently verified SyrNT 0.1 TF API.
label = api.F.lexeme.v(109932)
words = {w for w in api.F.lexeme.s(label) if api.F.otype.v(w) == "word"}
assert len(words) == 808
```

The directly counted word labels for nodes 109932, 109933, 109935 have
frequencies 808, 60 and 120, respectively. Upstream fix should assign
a lexNode from a label→node dictionary on every occurrence, rebuild and
check membership against word labels. No source mutation, silently repaired
graph or identity overlay was performed here. The exact LexicalEntry
category selector identifies lexical nodes only.

### TLHdig: separate all candidate analyses from selected analyses

Blob SHA: analyses d4fd4cc071394aaaadeefe987c590ed5262ace40,
lexeme 29f290e46370bb32d41076d7e3d964645302591b,
selected b0ba21f4e66ff2b18ff9407b8b4702c447ca9303.
Direct joint decoding verified every analysis has exactly one word parent
and at most one lex link, every selected analysis belongs to the source
word, no duplicate selected analysis, and no invalid endpoints.
Of 461,223 selected analysis edges, 41,928 have no lex link. Thus
419,295 selected analysis-to-lex paths yield 418,046 distinct word/lex
pairs across 410,696 words. 781,890 of 1,234,512 words have no selected
analysis edge; absence is not evidence that no valid analysis exists.
The raw selected-edge histogram gives 7,288 words with more than one selected analysis (the generated feature description says 7,290; use the raw pinned count). Do not count
the 1,582,460 analysis-to-lex links as selected lexical occurrences.

```python
# Already loaded and independently verified TLHdig 0.4.0 API.
def selected_words(api, lex_id):
    return {
        word for analysis in api.E.lexeme.t(lex_id)
        for word, selector in api.E.selected.t(analysis)
        if selector and word in api.E.analyses.t(analysis)
    }
```

The value on selected is the original selector token(s), not a confidence
probability. The lexeme oslots is a one-slot anchor, not the set of
attestations. These paths preserve the source analysis choices without
claiming a verified sense. The snippet illustrates native TF traversal;
it was not run against a loaded API in this research batch.

### ORACC: count distinct linked occurrences, not string signatures

The source [words-and-lexemes documentation](https://github.com/alexsosn/ORACC-TF/blob/60db4b724a687c0f425e78eae924fce89454e106/docs/reference/words-and-lexemes.md)
gives the real compound Q003333.l04f6b with three lexical links
and Q009276.l00a19 with repeated inst components but two distinct
lexical links. Use the incoming `word_lex` edges of an identified lex
node. Keep the 31,770 unlinked words distinct from annotated words.
Do not collapse different (language, citation form, guide word, POS) keys
or infer missing links from normalization.

## Next steps

1. Correct upstream SyrNT membership before admitting a membership-based
   attestation claim; retain version-scoped source-label queries meanwhile.
2. Keep the source graph and selected-analysis semantics in researcher-facing
   examples; test these paths with loaded pinned artifacts before shipping
   a generic occurrence navigation API.
3. If there is a concrete need for RDF attestation exchange, establish
   the stable FrAC release/terms and evaluate the smallest derived view
   with explicit source/locus and counting unit. No new ontology coverage
   is claimed here, and no runtime or new mapping ledger is required.
