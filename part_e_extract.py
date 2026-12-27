"""Run offline ticket extraction, retries, and extraction evaluation outputs."""
import csv
import json
from pathlib import Path

from contract import build_prompt, check, clean_for_prompt, parse
from mock_llm import mock_extract


ROOT = Path(__file__).resolve().parent
TICKETS = ROOT / "data/clean/tickets.csv"
OUT = ROOT / "outputs"


def extract(ticket_id, text, max_attempts):
    """Extract one ticket, retrying invalid model replies with explicit feedback."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    feedback = ""
    last_failure = ""
    prompt_chars = 0
    for attempt in range(1, max_attempts + 1):
        prompt = build_prompt(text, feedback)
        prompt_chars += len(prompt)
        raw = mock_extract(prompt, ticket_id, attempt)
        try:
            result = parse(raw)
        except ValueError:
            last_failure = "parse"
            feedback = "Your previous response was invalid: parse failure (reply was not a JSON object)."
        else:
            problems = check(result)
            if not problems:
                return {
                    "status": "accepted",
                    "attempts": attempt,
                    "failure_reason": "",
                    "result": result,
                    "prompt_chars": prompt_chars,
                }
            last_failure = "validation"
            feedback = "Your previous response was invalid: " + "; ".join(problems) + "."
    return {
        "status": "rejected",
        "attempts": max_attempts,
        "failure_reason": last_failure,
        "result": None,
        "prompt_chars": prompt_chars,
    }


def _sample():
    with TICKETS.open(newline="", encoding="utf-8") as stream:
        return sorted(csv.DictReader(stream), key=lambda row: row["ticket_id"])[:300]


def run_evaluations():
    OUT.mkdir(exist_ok=True)
    tickets = _sample()
    tradeoff = []
    by_attempts = {}
    for max_attempts in (1, 2, 3):
        results = [extract(row["ticket_id"], row["text"], max_attempts) for row in tickets]
        accepted = sum(row["status"] == "accepted" for row in results)
        tradeoff.append({
            "max_attempts": max_attempts,
            "accepted": accepted,
            "rejected": len(results) - accepted,
            "mean_attempts": sum(row["attempts"] for row in results) / len(tickets),
            "prompt_chars": sum(row["prompt_chars"] for row in results),
        })
        by_attempts[max_attempts] = results

    with (OUT / "extraction_tradeoff.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=tradeoff[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(tradeoff)

    chosen = by_attempts[2]
    with (OUT / "extraction_results.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["ticket_id", "status", "attempts", "failure_reason", "issue_type", "urgency"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for ticket, result in zip(tickets, chosen):
            extracted = result["result"] or {}
            writer.writerow({
                "ticket_id": ticket["ticket_id"],
                "status": result["status"],
                "attempts": result["attempts"],
                "failure_reason": result["failure_reason"],
                "issue_type": extracted.get("issue_type", ""),
                "urgency": extracted.get("urgency", ""),
            })

    before = sum(len(row["text"]) for row in tickets)
    after = sum(len(clean_for_prompt(row["text"])) for row in tickets)
    with (OUT / "prompt_cleaning.json").open("w", encoding="utf-8") as stream:
        json.dump({
            "chars_before": before,
            "chars_after": after,
            "reduction_pct": round((before - after) / before * 100, 2),
        }, stream, indent=2)
        stream.write("\n")

    category_map = {
        "billing": "billing",
        "router": "technical",
        "roaming": "technical",
        "sim": "technical",
        "cancellation": "cancellation",
        "other": "other",
    }
    accepted_rows = [
        (ticket, result["result"])
        for ticket, result in zip(tickets, chosen)
        if result["status"] == "accepted"
    ]
    agreements = sum(
        item["issue_type"] == category_map.get(ticket["category"], "other")
        for ticket, item in accepted_rows
    )
    with (OUT / "extraction_quality.json").open("w", encoding="utf-8") as stream:
        json.dump({
            "accepted": len(accepted_rows),
            "issue_type_agreement": agreements / len(accepted_rows),
        }, stream, indent=2)
        stream.write("\n")
    return tradeoff


if __name__ == "__main__":
    run_evaluations()
