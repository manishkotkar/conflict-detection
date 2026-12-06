"""Run every prompting strategy on every paper pair and save the model's JSON answers.

Usage:
  python src/run.py --provider gemini              # uses GEMINI_API_KEY
  python src/run.py --provider openai --model gpt-4o-mini
  python src/run.py --dry-run                      # only render the prompts
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from llm import DEFAULT_MODELS, chat

ROOT = Path(__file__).resolve().parent.parent
STRATEGIES = ["zero_shot", "few_shot", "structured"]
CONFLICT_TYPES = {
    "contradictory_results", "methodological_disagreement", "replication_failure",
    "definition_scope_mismatch", "effect_size_disagreement", "outdated_information",
}


def load_pairs():
    papers = json.loads((ROOT / "data" / "papers.json").read_text())
    pairs = {}
    for pair_id, sides in papers.items():
        gold = json.loads((ROOT / "gold" / f"{pair_id}.json").read_text())
        # only bibliographic fields are taken from the gold file; the gold answer never reaches the prompt
        pairs[pair_id] = {
            "title_a": gold["paper_a"]["title"], "year_a": gold["paper_a"]["year"],
            "title_b": gold["paper_b"]["title"], "year_b": gold["paper_b"]["year"],
            "text_a": (ROOT / "data" / "texts" / f"{sides['a']['id']}.txt").read_text().strip(),
            "text_b": (ROOT / "data" / "texts" / f"{sides['b']['id']}.txt").read_text().strip(),
        }
    return pairs


def parse_json(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    return json.loads(raw[start:end + 1])


def validate(out: dict) -> list[str]:
    errors = [f"missing key: {k}" for k in ("conflicting_claim", "conflict_type", "explanation") if not out.get(k)]
    if out.get("conflict_type") and out["conflict_type"] not in CONFLICT_TYPES:
        errors.append(f"unknown conflict_type: {out['conflict_type']}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="gemini", choices=list(DEFAULT_MODELS))
    ap.add_argument("--model")
    ap.add_argument("--strategies", nargs="+", default=STRATEGIES, choices=STRATEGIES)
    ap.add_argument("--pairs", nargs="+")
    ap.add_argument("--sleep", type=float, default=4.0, help="pause between calls (free-tier rate limits)")
    ap.add_argument("--dry-run", action="store_true", help="write the rendered prompts, call no model")
    args = ap.parse_args()
    model = args.model or DEFAULT_MODELS[args.provider]

    system = (ROOT / "prompts" / "system.txt").read_text()
    try:
        pairs = load_pairs()
    except FileNotFoundError as exc:
        print(f"Missing input text: {exc.filename}\nRun python src/fetch_texts.py first (or paste the abstract into that file).")
        return 1
    selected = args.pairs or list(pairs)
    failures = 0

    for strategy in args.strategies:
        template = (ROOT / "prompts" / f"{strategy}.txt").read_text()
        for pair_id in selected:
            user = template.format(**pairs[pair_id])
            if args.dry_run:
                d = ROOT / "outputs" / "rendered_prompts"
                d.mkdir(parents=True, exist_ok=True)
                (d / f"{strategy}__{pair_id}.txt").write_text(f"[SYSTEM]\n{system}\n[USER]\n{user}")
                continue

            raw, parsed, errors = "", {}, []
            for attempt in range(6):  # 503/429 from busy free-tier models: back off up to ~2.5 min
                try:
                    raw = chat(args.provider, model, system, user)
                    parsed = parse_json(raw)
                    errors = validate(parsed)
                    break
                except Exception as exc:  # HTTP error, rate limit or unparsable JSON
                    errors = [f"{type(exc).__name__}: {exc}"]
                    wait = min(5 * 2 ** attempt, 60)
                    print(f"  retry {attempt + 1}/5 for {strategy}/{pair_id} in {wait}s ({type(exc).__name__})")
                    time.sleep(wait)

            record = {
                "pair_id": pair_id, "strategy": strategy, "provider": args.provider, "model": model,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "valid": not errors, "errors": errors, "output": parsed, "raw_response": raw,
            }
            out_dir = ROOT / "outputs" / strategy
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{pair_id}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
            failures += bool(errors)
            print(f"{strategy:<11} {pair_id:<13} {'ok' if not errors else 'ERROR ' + '; '.join(errors)}"
                  f"  -> {parsed.get('conflict_type', '-')}")
            time.sleep(args.sleep)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
