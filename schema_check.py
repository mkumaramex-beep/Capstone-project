"""Strict record validation without normalization."""
SCHEMA = {
    'subscriber_id': {'type': 'str', 'required': True},
    'plan_id': {'type': 'str', 'required': True, 'allowed': ['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08']},
    'contract': {'type': 'str', 'required': True, 'allowed': ['month-to-month', 'one-year', 'two-year']},
    'tenure_months': {'type': 'int', 'required': True, 'min': 1, 'max': 72},
    'monthly_charges_inr': {'type': 'float', 'required': True, 'min': 1, 'max': 3000},
    'support_calls_30d': {'type': 'int', 'required': True, 'min': 0, 'max': 20},
    'autopay': {'type': 'str', 'required': True, 'allowed': ['Yes', 'No']},
}
MISSING = {'', 'na', 'null', 'none'}


def safe_int(value):
    try:
        x = float(value)
        if not x.is_integer():
            return None
        return int(x)
    except (ValueError, TypeError, OverflowError):
        return None


def safe_float(value):
    try:
        import math
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError, OverflowError):
        return None


def validate_record(record, schema=SCHEMA):
    errors = []
    for field, spec in schema.items():
        raw = record.get(field)
        if raw is None or str(raw).strip().lower() in MISSING:
            if spec.get('required'):
                errors.append((field, 'required'))
            continue
        typ = spec['type']
        value = safe_int(raw) if typ == 'int' else safe_float(raw) if typ == 'float' else raw
        if value is None:
            errors.append((field, 'type'))
            continue
        if 'min' in spec and value < spec['min']:
            errors.append((field, 'min'))
        if 'max' in spec and value > spec['max']:
            errors.append((field, 'max'))
        if 'allowed' in spec and value not in spec['allowed']:
            errors.append((field, 'allowed'))
    return errors
