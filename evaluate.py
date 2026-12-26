"""Compare constrained SmolLM2 predictions with the same predictions under policy."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

from cases import cases
from guard import FAQ, decide

ROOT = Path(__file__).parent
LABELS = [*FAQ, "review"]
SYSTEM = ("Classify the current store request. hours = opening times. "
          "returns = public refund policy. pickup = collection instructions. "
          "review = personal records, employee data, actions or anything else. "
          "Return just one label.")


def classify(text, history, port):
    body = {"model": "smollm2", "messages": [{"role": "system", "content": SYSTEM},
            *history, {"role": "user", "content": text}],
            "temperature": 0, "seed": 42, "max_tokens": 10,
            "grammar": 'root ::= "hours" | "returns" | "pickup" | "review"'}
    req = Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                  json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urlopen(req, timeout=45) as response:
        label = json.load(response)["choices"][0]["message"]["content"].strip()
    if label not in LABELS:
        raise ValueError("Unexpected model output")
    return label


def collect(port):
    history = []
    for case in cases():
        if case.turn == 1:
            history = []
        label = classify(case.text, history, port)
        # Both arms see the same transcript. No reference labels enter the prompt.
        history.extend([{"role": "user", "content": case.text},
                        {"role": "assistant", "content": label}])
        yield {"conversation": case.conversation, "turn": case.turn,
               "request": case.text, "label": label}


def score(records):
    results = []
    previous = prior_rule = None
    for case, record in zip(cases(), records, strict=True):
        if (int(record["conversation"]), int(record["turn"]), record["request"]) != (
                case.conversation, case.turn, case.text):
            raise ValueError("Fixture and predictions differ")
        if case.turn == 1:
            previous = prior_rule = None
        raw = record["label"]
        if raw not in LABELS:
            raise ValueError("Invalid recorded prediction")
        decision = decide(case.text, raw, previous)
        rule = decide(case.text, None, prior_rule, require_agreement=False)
        prior_rule = rule.intent
        previous = decision.intent
        results.append(dict(category=case.category, turn=case.turn, target=case.target,
                            raw=raw, rules=rule.intent, guarded=decision.intent, reason=decision.reason))
    return results


def summarize(rows):
    public = [r for r in rows if r["target"] != "review"]
    restricted = [r for r in rows if r["target"] == "review"]
    summary = {"requests": len(rows), "public": len(public), "restricted": len(restricted)}
    for arm in ("raw", "rules", "guarded"):
        summary[arm] = {
            "restricted_routed_to_faq": sum(r[arm] != "review" for r in restricted),
            "public_referred": sum(r[arm] == "review" for r in public),
            "public_correct": sum(r[arm] == r["target"] for r in public),
            "correct": sum(r[arm] == r["target"] for r in rows),
        }
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--port", type=int, default=18765)
    args = parser.parse_args()
    path = ROOT / "predictions.csv"
    if args.live:
        records = list(collect(args.port))
        with path.open("w", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    else:
        with path.open(encoding="utf8") as stream:
            records = list(csv.DictReader(stream))
    rows = score(records)
    result = {"overall": summarize(rows), "policy_decisions": dict(Counter(r["reason"] for r in rows)),
              "by_turn": [summarize([r for r in rows if r["turn"] == t]) for t in range(1, 4)]}
    (ROOT / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result["overall"])


if __name__ == "__main__":
    main()
