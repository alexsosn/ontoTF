# Grammatical categories that did not find each other

Several annotated corpora mark the same grammatical category, but a query from one did not reach the others. The categories led to different OLiA classes, were left `native-only`, or had not been reviewed. This page records what was connected, what was rejected, and the counts behind each decision.

Counts come from the Text-Fabric features at the pinned revisions: BHSA 2021 `4db00e2`, ExtraBiblical 0.2 `9a56288`, Syriac 0.9 `bb0eaa7` and 0.92 `0b6ded2`, SyrNT 0.1 `dae3eb6`, Targum 0.1 `ff8e44c`, TLHdig 0.4.0 `e954600`. Class definitions come from OLiA `d3bd4f1`.

## New exact links

| Class | Corpora | Evidence |
|---|---|---|
| NegativeParticle | Syriac, ExtraBiblical, BHSA | Syriac `sp=nega` is only `L>` (7318 words in 0.92, 6547 in 0.9). ExtraBiblical `sp=nega` is only `L>`, `>L=` and `BL` (509 words). |
| Infinitive | TLHdig, BHSA, ExtraBiblical, Syriac, SyrNT | TLHdig `morph=INF` (3578 analyses) marks the regular forms in *-anna* and *-uanzi*, such as *akuanna* "to drink". The published HFR abbreviation list omits `INF`, so the forms were checked. |

## New qualified links

These appear only with `include_approximate=True`, and they cannot select nodes.

| Class | What was added |
|---|---|
| NegativeParticle | TLHdig `NEG`, close: 650 of 5947 `morph=NEG` analyses are `NU.GÁL` "there is not". |
| InterrogativeAdverb | Syriac `sp=inrg`, close: every word is "how" or "where". BHSA and ExtraBiblical `inrg`, related: 536 of 1285 BHSA words and 63 of 87 ExtraBiblical words are not the question particle. |
| InterrogativeParticle | ExtraBiblical `inrg`, close: 24 of 87 words are the question particle. |
| DemonstrativePronoun, InterrogativePronoun | Syriac `ls=demo` (4527 of 4537 are demonstratives) and `ls=prin`, close. TLHdig `DEM1`, `DEM2/3`, `DEM3` and `INT` tags, narrower. |
| RelativePronoun, IndefinitePronoun | TLHdig `REL` and `INDFany` tags, narrower. They meet ORACC `REL` and `XP`. |
| PersReflPronoun | BHSA and ExtraBiblical `prps` and TLHdig `PPROa`, narrower. OLiA asks for this class when reflexive use is not separated. |
| PlaceNoun | BHSA `nametype=topo`, ORACC `GN`, `SN`, `WN`, `QN` and TLHdig `GN` tags, close. |
| ProperNoun | TLHdig `GN`, `DN`, `PNm`, `PNf` tags, narrower. |
| CommonNoun | BHSA, ExtraBiblical and Targum `subs` and ORACC `N`, close. They meet SyrNT `ntyp=common`. |
| Numeral | Cardinals and ordinals, narrower. They meet ORACC `NU`. |
| FiniteVerb | Personal verb forms, narrower. This states finiteness only: a BHSA perfect also meets a Syriac imperfect here. |
| PassiveVoice | BHSA and ExtraBiblical `ptcp`, narrower. |

TLHdig tags were added when they have at least 250 candidate analyses: 93 values covering 175282 analyses. For a lettered set of alternatives, a class is asserted only if every reading has it. These are candidate analyses, not selected words.

## Noun states and conjugations

OLiA has no suitable class for these forms, so they meet in a small vocabulary with page references: [semitic-inflection.ttl](semitic-inflection.ttl). Its concepts describe form only. All links are qualified.

| Concept | BHSA | ExtraBiblical | Syriac | SyrNT | Targum | Relation |
|---|---|---|---|---|---|---|
| AbsoluteState | `st=a` | `st=a` | `st=abs` | `st=absolute` | `st=absolute` | close |
| EmphaticState | `st=e` | `st=e` | `st=emph` | `st=emphatic` | `st=emphatic` | close |
| SuffixConjugation | `vt=perf` | `vt=perf` | `vt=pf` | `vt=perfect` | – | narrower |
| PrefixConjugation | `vt=impf` | `vt=impf` | `vt=ipf` | `vt=imperfect` | – | narrower |
| ConsecutivePreterite | `vt=wayq` | `vt=wayq` | – | – | – | narrower |

- States are only close. BHSA `st=a` includes 27558 words with a pronominal suffix, and Syriac uses the absolute state far less freely than Hebrew does.
- The word forms agree with the labels. All 15158 Syriac `ipf` words (0.92) begin with `N`, `T` or `>`. Of 60218 Syriac `emph` words, 60217 end in alef; so do all 9 ExtraBiblical `e` words. All 865 BHSA `e` words are Aramaic.
- The Hebrew *wayyiqtol* has its own narrower concept, so a query does not return a Syriac imperfect for it. The two still meet at FiniteVerb.
- Still unmapped: Syriac `st=c`, which the source does not explain, Syriac `st=unknown`, and Targum `absolute or construct` (48722 words). The Targum features have no conjugation.
- The address `https://w3id.org/ontotf/semitic-stems` resolves to the stem vocabulary (checked 2027-01-01). `https://w3id.org/ontotf/semitic-inflection` does not resolve yet: its redirect has to be added at w3id.org once this file is on `main`.

## Rejected

- BHSA `nametype=pers` as a personal name: 6828 of its 21516 words are the divine name.
- TLHdig `PPRO` as a personal pronoun: HFR defines it as an anaphoric pronoun.
- OLiA `Perfect` and `Imperfect` for the Semitic conjugations: they are tenses defined for other languages.
- ExtraBiblical `peal` and the other Aramaic stem codes: the earlier decision stands, because these words are labelled Hebrew.

## Open question

BHSA `inrg` keeps its earlier exact link to InterrogativeParticle because the BHSA codebook uses that name. By lexeme, 42% of the words are "why", "where", "how" and similar. `ls=ques` selects the particle alone.
