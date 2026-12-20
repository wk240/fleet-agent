from collections import Counter
from datetime import date

from check_input import run

TYPES = {"insurance", "inspection", "maintenance"}


def read_date(value):
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return None


def check(payload):
    result = payload["result"]
    days_ahead = result["days_ahead"]
    if type(days_ahead) is not int or days_ahead < 1:
        raise ValueError("result.days_ahead must be a positive integer.")
    as_of = read_date(payload.get("as_of"))
    issues = []
    if as_of is None:
        issues.append({"code": "missing_as_of" if payload.get("as_of") is None else "invalid_as_of"})

    counts = Counter()
    for bucket, window in (("expired", "expired"), ("urgent_7_days", "future"), ("upcoming", "future")):
        rows = result.get(bucket)
        if rows is None:
            issues.append({"code": "missing_bucket", "bucket": bucket})
            continue
        if not isinstance(rows, list):
            raise ValueError(f"result.{bucket} must be an array.")
        for index, row in enumerate(rows):
            context = {"bucket": bucket, "row": index + 1}
            kind = row.get("warning_type")
            if kind in TYPES:
                counts[kind, window] += 1
            else:
                issues.append({"code": "invalid_warning_type", **context})

            expiry = read_date(row.get("expire_date"))
            if expiry is None:
                issues.append({"code": "missing_or_invalid_expire_date", **context})
            days = row.get("days_left")
            if type(days) is not int:
                issues.append({"code": "missing_or_invalid_days_left", **context})
                continue
            if as_of is not None and expiry is not None and (expiry - as_of).days != days:
                issues.append({"code": "days_left_mismatch", **context})
            expected = "expired" if days < 0 else "urgent_7_days" if days <= 7 else "upcoming"
            if bucket != expected or days > days_ahead:
                issues.append({"code": "bucket_or_window_mismatch", **context})

    possible_truncation = [
        {"warning_type": kind, "window": window, "returned": count}
        for (kind, window), count in sorted(counts.items()) if count >= 50
    ]
    return {"issues": issues, "possible_truncation": possible_truncation}


if __name__ == "__main__":
    raise SystemExit(run(check))
