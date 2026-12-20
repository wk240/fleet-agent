from datetime import date, datetime

from check_input import decimal, run, two_places


def event_time(value):
    if not isinstance(value, str):
        return None, None
    try:
        if len(value) == 10:
            return date.fromisoformat(value), None
        timestamp = datetime.fromisoformat(value)
        if timestamp.tzinfo is None:
            return timestamp.date(), timestamp.time()
    except ValueError:
        pass
    return None, None


def event_order(left, right):
    left_date, left_time = left
    right_date, right_time = right
    if left_date is None or right_date is None:
        return 0
    if left_date != right_date:
        return -1 if left_date < right_date else 1
    if left_time is None or right_time is None or left_time == right_time:
        return 0
    return -1 if left_time < right_time else 1


def check(payload):
    record = payload["record"]
    history = payload.get("history", [])
    if not isinstance(history, list):
        raise ValueError("history must be an array.")

    plate = record.get("plate_number")
    timestamp = event_time(record.get("occur_time"))
    amount = decimal(record.get("amount"))
    liters = decimal(record.get("fuel_liters"))
    odometer = decimal(record.get("odometer_km"))
    issues = []
    if not isinstance(plate, str) or not plate.strip():
        issues.append({"code": "missing_plate"})
        plate = None
    if timestamp[0] is None:
        issues.append({"code": "missing_or_invalid_event_date"})
    for field, value in (("amount", amount), ("fuel_liters", liters)):
        if value is None or value <= 0:
            issues.append({"code": "missing_or_nonpositive_value", "field": field})
    if odometer is None or odometer < 0:
        issues.append({"code": "missing_or_invalid_odometer"})

    unit_price = None
    if amount is not None and amount > 0 and liters is not None and liters > 0:
        unit_price = two_places(amount / liters)
    duplicates = []
    comparable_odometer = False
    for item in history:
        if plate is None or plate != item.get("plate_number"):
            continue
        if record.get("id") is not None and record["id"] == item.get("id"):
            continue
        history_time = event_time(item.get("occur_time"))
        history_odometer = decimal(item.get("odometer_km"))
        order = event_order(timestamp, history_time)
        if order and history_odometer is not None and history_odometer >= 0:
            comparable_odometer = True
            if odometer is not None and odometer >= 0:
                if (order < 0 and odometer > history_odometer) or (order > 0 and odometer < history_odometer):
                    issues.append({"code": "odometer_out_of_order", "id": item.get("id")})
        if timestamp[0] is None or timestamp[0] != history_time[0] or amount is None or amount != decimal(item.get("amount")):
            continue

        matched = ["date", "amount"]
        if liters is not None and liters > 0 and liters == decimal(item.get("fuel_liters")):
            matched.append("fuel_liters")
        site = record.get("site_or_org")
        if site and site == item.get("site_or_org"):
            matched.append("site_or_org")
        duplicates.append({"id": item.get("id"), "receipt_code": item.get("receipt_code"), "matched": matched})

    if odometer is not None and odometer >= 0 and not comparable_odometer:
        issues.append({"code": "history_odometer_unavailable"})
    return {"unit_price": unit_price, "duplicate_candidates": duplicates, "issues": issues}


if __name__ == "__main__":
    raise SystemExit(run(check))
