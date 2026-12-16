
def get_match_stats(match_id):
    result = api_get(f"/fixtures/{match_id}/stats")

    if not isinstance(result, dict):
        return None

    if result.get("available") is False:
        return None

    data = result.get("data")

    if not isinstance(data, dict):
        return None

    home = data.get("home")
    away = data.get("away")

    if not isinstance(home, dict) or not isinstance(away, dict):
        return None

    return home, away
