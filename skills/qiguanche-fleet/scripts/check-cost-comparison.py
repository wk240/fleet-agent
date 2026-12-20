from datetime import date

from check_input import decimal, run, two_places


def period(value):
    if isinstance(value, str):
        try:
            start, end = map(date.fromisoformat, value.split(" ~ "))
            if end >= start:
                return start, end
        except ValueError:
            pass
    return None


def check(payload):
    current = payload["current"]
    baseline = payload["baseline"]
    current_period = period(current.get("period"))
    baseline_period = period(baseline.get("period"))
    issues = []
    if not current_period or not baseline_period:
        issues.append("missing_or_invalid_period")
    else:
        if baseline_period[1] >= current_period[0]:
            issues.append("invalid_period_order")
        if current_period[1] - current_period[0] != baseline_period[1] - baseline_period[0]:
            issues.append("unequal_period_lengths")
    if payload.get("same_scope") is not True:
        issues.append("unconfirmed_scope_match")
    if not current.get("caliber_note") or current["caliber_note"] != baseline.get("caliber_note"):
        issues.append("unconfirmed_caliber_match")
    output = {"issues": issues}
    if issues:
        return output

    current_cost = decimal(current.get("total_cost"))
    baseline_cost = decimal(baseline.get("total_cost"))
    if current_cost is None or baseline_cost is None:
        issues.append("missing_total_cost")
        return output
    delta = current_cost - baseline_cost
    output["cost_delta"] = two_places(delta)
    if baseline_cost > 0:
        output["cost_change_percent"] = two_places(delta * 100 / baseline_cost)
    else:
        issues.append("nonpositive_baseline_cost")

    current_categories = current.get("breakdown", {})
    prior_categories = baseline.get("breakdown", {})
    category_deltas = []
    incomplete = False
    for name in sorted(current_categories.keys() | prior_categories.keys()):
        current_value = decimal(current_categories.get(name))
        prior_value = decimal(prior_categories.get(name))
        if current_value is None or prior_value is None:
            incomplete = True
            continue
        category_deltas.append((name, current_value - prior_value))
    if incomplete or not category_deltas:
        issues.append("incomplete_category_comparison")
    output["category_deltas"] = [
        {"category": name, "delta": two_places(change)}
        for name, change in sorted(category_deltas, key=lambda entry: (-entry[1], entry[0]))
    ]
    current_km = decimal(current.get("total_km"))
    prior_km = decimal(baseline.get("total_km"))
    if current_km is None or current_km <= 0 or prior_km is None or prior_km <= 0:
        issues.append("missing_or_zero_mileage")
    else:
        output["cost_per_100km_delta"] = two_places((current_cost / current_km - baseline_cost / prior_km) * 100)
    return output


if __name__ == "__main__":
    raise SystemExit(run(check))
