"""Validated extraction contract shared by the prompt builder and checker."""
import json


CONTRACT = {
    "reasoning": {"type": "string", "description": "one sentence"},
    "customer_name": {"type": ["string", "null"]},
    "product": {"type": ["string", "null"]},
    "issue_type": {
        "type": "string",
        "allowed": ["billing", "technical", "cancellation", "other"],
    },
    "urgency": {"type": "string", "allowed": ["urgent", "normal", "low"]},
    "refund_requested": {"type": "boolean"},
    "amount_inr": {"type": ["number", "null"]},
}


def clean_for_prompt(text):
    """Remove exclamation marks and collapse all whitespace to single spaces."""
    return " ".join(text.replace("!", "").split())


def build_prompt(text, feedback=""):
    """Build a prompt with feedback before the final customer-message line."""
    parts = [
        "Write only valid JSON following this contract.",
        "CONTRACT: " + json.dumps(CONTRACT, separators=(",", ":")),
    ]
    if feedback:
        parts.append(feedback)
    parts.append("MESSAGE: " + clean_for_prompt(text))
    return "\n".join(parts)


def parse(raw):
    """Parse strict JSON and require a top-level object; never repair the reply."""
    def reject_constant(value):
        raise ValueError("invalid JSON constant: " + value)

    try:
        result = json.loads(raw, parse_constant=reject_constant)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("invalid JSON") from exc
    if not isinstance(result, dict):
        raise ValueError("JSON reply must be an object")
    return result


def check(result):
    """Return validation problems using only the declared contract."""
    problems = []
    for key, rule in CONTRACT.items():
        if key not in result:
            problems.append(f"missing key: {key}")
            continue
        value = result[key]
        expected = rule["type"]
        types = expected if isinstance(expected, list) else [expected]
        matches = (
            ("null" in types and value is None)
            or ("string" in types and isinstance(value, str))
            or ("boolean" in types and isinstance(value, bool))
            or ("number" in types and isinstance(value, (int, float)) and not isinstance(value, bool))
        )
        if not matches:
            problems.append(f"wrong type for {key}: expected {expected}")
            continue
        if "allowed" in rule and value not in rule["allowed"]:
            problems.append(f"invalid {key}: {value!r}; allowed values are {rule['allowed']}")
    return problems
