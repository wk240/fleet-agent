import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def decimal(value):
    if not isinstance(value, (str, Decimal, int)) or isinstance(value, bool):
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def two_places(number):
    return str(number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def run(check):
    try:
        payload = json.load(sys.stdin, parse_float=Decimal)
        if not isinstance(payload, dict):
            raise ValueError("Provide a JSON object on stdin.")
        output = check(payload)
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(output, ensure_ascii=False))
    return 0
