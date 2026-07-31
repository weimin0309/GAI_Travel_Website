"""Validation rules for the administration form."""


def validate_admin_data(payload):
    data = {key: (str(value).strip() if value is not None else "") for key, value in payload.items()}
    errors = []

    for key, label in (("name", "景點名稱"), ("location", "地點"), ("introduction", "簡介")):
        if not data.get(key):
            errors.append(f"{label}為必填")

    coordinates = {}
    for key, label, minimum, maximum in (
        ("latitude", "緯度", -90, 90),
        ("longitude", "經度", -180, 180),
    ):
        value = data.get(key, "")
        if not value:
            coordinates[key] = None
            continue
        try:
            number = float(value)
            if not minimum <= number <= maximum:
                raise ValueError
            coordinates[key] = number
        except (TypeError, ValueError):
            errors.append(f"{label}格式不合法")

    description = data.get("description", "")
    if description and len(description) < 500:
        errors.append("詳細內容若填寫，至少需要 500 字")

    popularity_fields = ("indicator", "popularity", "reference_time", "reference_source")
    filled = [bool(data.get(field, "")) for field in popularity_fields]
    if any(filled) and not all(filled):
        errors.append("熱門指標、熱門度文字、資料時間、資料來源需全部填寫")
    if data.get("indicator"):
        try:
            indicator = int(data["indicator"])
            if not 1 <= indicator <= 5 or str(indicator) != data["indicator"]:
                raise ValueError
        except (TypeError, ValueError):
            errors.append("熱門指標必須是 1～5 的整數")

    cleaned = {
        "name": data.get("name", ""),
        "location": data.get("location", ""),
        "introduction": data.get("introduction", ""),
        "description": description or None,
        "latitude": coordinates.get("latitude"),
        "longitude": coordinates.get("longitude"),
    }
    if all(filled):
        cleaned.update({
            "indicator": int(data["indicator"]),
            "popularity": data["popularity"],
            "reference_time": data["reference_time"],
            "reference_source": data["reference_source"],
        })
    else:
        cleaned.update({field: None for field in popularity_fields})
    return errors, cleaned
