# Assignment 1: Detecting Scientific Conflicts with Prompting

Manish Kotkar · Engineering with Generative AI, WS 2026/27 · Code and outputs: `conflict-detection` repository (see README)

## 1 Paper pairs

I searched for reproduction studies and papers that re-test a well-known empirical claim in software engineering and testing, where I can judge the methods myself. I kept a pair only if both PDFs are open and the papers disagree on a measured result, and picked three pairs from three different conflict categories.

| Pair | Paper A | Paper B | Gold type |
|---|---|---|---|
| 1 | Inozemtseva & Holmes, ICSE 2014 | Kochhar, Thung & Lo, SANER 2015 | definition / scope mismatch |
| 2 | Ray et al., FSE 2014 | Berger et al., TOPLAS 2019 | replication failure |
| 3 | Peng et al., arXiv 2023 | Becker et al. (METR), arXiv 2025 | contradictory results |

- Pair 1, code coverage vs. fault detection. A finds a low to moderate correlation once suite size is fixed, using mutants (Sec. 4.3). B finds a moderate to strong correlation with real bugs and no size control (Table V), which is close to A's own size-ignored result (Tables 3-4).
- Pair 2, programming language vs. defects. A reports 11 languages significantly associated with defects (Table 6). B's reanalysis of the same data finds duplicated commits, a 36% false-positive bug-label rate and no multiple-testing correction; 4 languages remain, with tiny effects (Sec. 4).
- Pair 3, AI assistants vs. developer speed. Both are RCTs. A: 55.8% faster on a greenfield HTTP server task (Upwork freelancers). B: 19% slower for experienced maintainers on real issues in their own large repositories.

Full titles and section-level evidence are in the gold JSON files (`gold/`). Pairs 1 and 3 list a defensible second category (`acceptable_alternative_types`), scored as "partial".

## 2 Setup and prompts

Model input is the two abstracts, extracted once from the PDFs and reused unchanged by every strategy (`data/texts/`). The model is Google gemini-4-hydrogen at temperature 0 with JSON output mode. All strategies share one system prompt that defines the task, the six conflict categories (one line each, from the assignment table) and requires a single JSON object. Only the user prompt differs:

- **S1 zero-shot**: Paper A and Paper B (title, year, abstract), then "Return JSON with exactly these keys: conflicting_claim (one sentence), conflict_type (one of the six categories), explanation (two to four sentences)".
- **S2 few-shot**: S1 preceded by one worked example from a different field: short summaries of Wei et al. 2022 (emergent abilities) and Schaeffer et al. 2023 (emergence as a metric artifact), with the expected JSON answer (methodological disagreement).
- **S3 structured comparison**: S1, but the model first fills research question, data/population, method, outcome measure and main finding for each paper, then `same_question` and `key_differences`, and only then classifies, with one rule: same quantity and conditions with opposing results means contradictory results or replication failure; otherwise check whether the differences explain the conflict.

Full prompt texts are in `prompts/`.

## 3 Results

One run per pair and strategy (9 calls); all 9 answers were valid JSON. Type: *yes* = gold type, *partial* = acceptable alternative. Claim and explanation (1-5) are my manual judgements against the gold label (`results/manual_scores.csv`).

| Pair | Strategy | Predicted type | Type | Claim | Expl. |
|---|---|---|---|---|---|
| 1 coverage | S1 zero-shot | methodological | partial | yes | 4 |
| 1 coverage | S2 few-shot | methodological | partial | yes | 4 |
| 1 coverage | S3 structured | methodological | partial | yes | 4 |
| 2 languages | S1 zero-shot | replication failure | yes | yes | 4 |
| 2 languages | S2 few-shot | replication failure | yes | yes | 4 |
| 2 languages | S3 structured | replication failure | yes | yes | 4 |
| 3 AI productivity | S1 zero-shot | contradictory | yes | yes | 4 |
| 3 AI productivity | S2 few-shot | contradictory | yes | yes | 3 |
| 3 AI productivity | S3 structured | scope mismatch | partial | yes | 4 |

Per strategy (exact type / claim found / mean explanation): S1 2/3, 3/3, 4.0; S2 2/3, 3/3, 3.7; S3 1/3, 3/3, 4.0.

The strategies differ little. All find the right claim; pair 2 is easy because Paper B's abstract calls itself a reproduction. The worked example did not help (on pair 3 the few-shot answer only restated the two percentages). The structured prompt produced the most useful intermediate output, a `key_differences` list that named every setup difference, but its decision rule moved pair 3 from a direct contradiction to a scope mismatch. With three pairs and one run each, none of these differences is statistically meaningful.

## 4 Failure case

Pair 1 (coverage) was classified as *methodological disagreement* by all three strategies; my gold label is *definition / scope mismatch*. The model found both real differences (mutants vs. real bugs, suite size controlled or not) but treats the papers as two answers to the same question. S3 states this directly: it lists "Paper A controls for test suite size, Paper B does not" as a key difference and still sets `same_question: true`.

The cause is missing evidence. Paper A's abstract reports only the low-to-moderate correlation *with suite size fixed*; its high correlation with size ignored (Kendall tau about 0.79-0.95, Tables 3-4) appears only in Section 4.2. Paper B never controls for size, so its moderate-to-strong correlation is close to what Paper A itself measured under the same condition. Without Tables 3-4 the model cannot see that the two papers largely agree once conditions match. The few-shot example (a methodological disagreement about measurement) may also have anchored the answer.

A smaller failure is S3 on pair 3: my rule "if populations or conditions differ, check whether those differences explain the disagreement" fires on almost any two studies, so it pushes genuine contradictions toward scope mismatch.

## 5 Can the conflict be identified from abstracts alone?

Partly. From abstracts alone the model found the conflicting claim in 9 of 9 runs and an exact or acceptable category in all of them, because abstracts state each headline result (and, for pair 2, that Paper B is a reproduction). They lack the evidence for *why* the papers disagree, which is what separates the categories:

- Pair 1: Paper A's size-ignored correlations (Sec. 4.2, Tables 3-4) and Paper B's suite construction and missing size control (Sec. III, Table V). Without them, scope mismatch looks like a methodological disagreement.
- Pair 2: the concrete flaws behind the failed replication: 1.86% duplicated commits, a 36% false-positive rate in bug labels, no multiple-testing correction (Berger et al., Sec. 4, Table 6). The abstract only says "a number of flaws", so every explanation stayed generic (score 4, never 5).
- Pair 3: Paper B's own comparison with Peng et al. and its factor analysis (Sec. 1.1, App. C), which explains the opposite results through repository familiarity and project size. The model guessed the right differences from the abstracts but could not cite the authors' own explanation.

The category and the explanation depend on method sections, result tables and the authors' discussion of prior work: the text a RAG system has to retrieve in Assignment 2.

**Tools used.** Claude (Anthropic) helped me find candidate pairs, draft the gold-label evidence (checked against the papers), write the code and prompts, and draft this report. Experiments ran on Google gemini-4-hydrogen.
