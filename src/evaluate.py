"""Compare model outputs with the gold labels and build the results table.

Conflict type is checked automatically. Claim match (yes / partial / no) and the
explanation score (1-5) are manual judgements kept in results/manual_scores.csv.
Run once to create that file, fill in the empty columns, then run again.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCORES = ROOT / "results" / "manual_scores.csv"
FIELDS = ["pair_id", "strategy", "predicted_type", "gold_type", "type_correct",
          "claim_match", "explanation_score", "notes"]
STRATEGY_ORDER = ["zero_shot", "few_shot", "structured"]


def load_rows():
    existing = {}
    if SCORES.exists():
        with SCORES.open() as f:
            existing = {(r["pair_id"], r["strategy"]): r for r in csv.DictReader(f)}
    rows = []
    for strategy in STRATEGY_ORDER:
        for path in sorted((ROOT / "outputs" / strategy).glob("*.json")):
            rec = json.loads(path.read_text())
            gold = json.loads((ROOT / "gold" / f"{rec['pair_id']}.json").read_text())
            pred = rec["output"].get("conflict_type", "")
            if pred == gold["conflict_type"]:
                correct = "yes"
            elif pred in gold.get("acceptable_alternative_types", []):
                correct = "partial"
            else:
                correct = "no"
            old = existing.get((rec["pair_id"], strategy), {})
            rows.append({
                "pair_id": rec["pair_id"], "strategy": strategy, "predicted_type": pred,
                "gold_type": gold["conflict_type"], "type_correct": correct,
                "claim_match": old.get("claim_match", ""), "explanation_score": old.get("explanation_score", ""),
                "notes": old.get("notes", ""),
            })
    return rows


def main():
    rows = load_rows()
    SCORES.parent.mkdir(exist_ok=True)
    with SCORES.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    lines = ["| Pair | Strategy | Predicted type | Gold type | Type | Claim | Expl. (1-5) |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['pair_id']} | {r['strategy']} | {r['predicted_type']} | {r['gold_type']} | "
                     f"{r['type_correct']} | {r['claim_match'] or '?'} | {r['explanation_score'] or '?'} |")
    lines += ["", "| Strategy | Type exact | Type exact or acceptable | Claim yes | Mean expl. score |",
              "|---|---|---|---|---|"]
    for s in STRATEGY_ORDER:
        sr = [r for r in rows if r["strategy"] == s]
        if not sr:
            continue
        scores = [int(r["explanation_score"]) for r in sr if r["explanation_score"].strip().isdigit()]
        mean = f"{sum(scores) / len(scores):.1f}" if len(scores) == len(sr) else "?"
        lines.append(f"| {s} | {sum(r['type_correct'] == 'yes' for r in sr)}/{len(sr)} | "
                     f"{sum(r['type_correct'] != 'no' for r in sr)}/{len(sr)} | "
                     f"{sum(r['claim_match'] == 'yes' for r in sr)}/{len(sr)} | {mean} |")
    table = "\n".join(lines) + "\n"
    (ROOT / "results" / "results.md").write_text(table)
    print(table)
    if any(not r["claim_match"] or not r["explanation_score"] for r in rows):
        print(f"Fill claim_match and explanation_score in {SCORES.relative_to(ROOT)}, then run again.")


if __name__ == "__main__":
    main()
