# Detecting scientific conflicts with prompting (Assignment 1)

Engineering with Generative AI, WS 2026/27. An LLM gets the abstracts of two papers and has to name the
claim they disagree on, classify the conflict and explain it. Three prompting strategies are compared on three
paper pairs against hand-written gold labels.

| Pair | Paper A | Paper B | Gold type |
|---|---|---|---|
| kotkar-pair1 | Inozemtseva & Holmes, ICSE 2014 | Kochhar, Thung & Lo, SANER 2015 | definition_scope_mismatch |
| kotkar-pair2 | Ray et al., FSE 2014 | Berger et al., TOPLAS 2019 | replication_failure |
| kotkar-pair3 | Peng et al., 2023 | Becker et al. (METR), 2025 | contradictory_results |

## Layout

```
gold/                 gold-label JSON per pair (bibliography, claim, type, evidence, explanation)
data/papers.json      open PDF link and abstract markers for each paper
data/texts/           extracted abstracts = the exact model input (created by fetch_texts.py)
prompts/system.txt    shared system prompt: task, six conflict categories, JSON-only answer
prompts/zero_shot.txt     strategy 1: direct instruction
prompts/few_shot.txt      strategy 2: one worked example (emergent-abilities pair, not in the test set)
prompts/structured.txt    strategy 3: field-by-field comparison of both papers before classifying
src/fetch_texts.py    downloads the PDFs and extracts the abstracts
src/run.py            runs every strategy on every pair, writes outputs/<strategy>/<pair>.json
src/evaluate.py       compares outputs with gold labels, writes results/results.md
REPORT.md / REPORT.pdf    two-page report
results/              manual_scores.csv (claim match, explanation score) and results.md
```

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/fetch_texts.py              # 1. download PDFs, extract abstracts into data/texts/
export GEMINI_API_KEY=...              # 2. or OPENAI_API_KEY / ANTHROPIC_API_KEY
python src/run.py --provider gemini    # 3. 3 strategies x 3 pairs = 9 calls, temperature 0
python src/evaluate.py                 # 4. builds results/results.md and results/manual_scores.csv
```

The committed `outputs/` were produced on 6 Dec 2026 with `python src/run.py --provider gemini --model gemini-4-hydrogen`
(the default `gemini-3.8-flash` returned 503 overloaded at the time). Other providers: `--provider openai|anthropic|ollama` and `--model <name>`. `python src/run.py --dry-run`
writes the fully rendered prompts to `outputs/rendered_prompts/` without calling a model.

Each output file stores the parsed answer, the raw response, provider, model, timestamp and whether the answer
passed validation (all three keys present, `conflict_type` one of the six categories).

If an abstract cannot be extracted from a PDF, `fetch_texts.py` names the file to fill by hand; existing text
files are never overwritten, so every strategy always sees the same input.

## Evaluation

`evaluate.py` checks the conflict type automatically: `yes` for the gold type, `partial` for a type listed in
the gold file's `acceptable_alternative_types`, otherwise `no`. Whether the model found the actual point of
disagreement (`claim_match`: yes / partial / no) and the explanation score (1 = wrong, 5 = as good as the gold
explanation) are judged by hand in `results/manual_scores.csv`; re-run `evaluate.py` after filling them in.
