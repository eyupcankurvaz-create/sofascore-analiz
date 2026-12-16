
def get_live_matches():
    today = datetime.now().date()
    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    matches = {}
    errors = []
    statuses = {}

    for date in dates:
        data, error = api_get(f"/fixtures/date/{date}")

        if error:
            errors.append(f"{date}: {error}")
            continue

        items = get_items(data)

        for match in items:
            status = str(match.get("status", "")).upper().strip()
            statuses[status] = statuses.get(status, 0) + 1

            if status == "LIVE" and match.get("id") is not None:
                matches[str(match["id"])] = match

    return list(matches.values()), errors, statuses
