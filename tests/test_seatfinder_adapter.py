from dugout_india.collectors.seatfinder_adapter import convert_seatfinder_result


def fixture():
    return {
        "generated_at": "2026-12-22T17:00:00+05:30",
        "data": {
            "movie": "Avengers: Doomsday",
            "city": "Chennai",
            "shows": [
                {
                    "platform": "district",
                    "show_id": "district|123|456|2026-12-22",
                    "movie": "Avengers: Doomsday",
                    "city": "Chennai",
                    "venue": {"id": "123", "name": "INOX: The Marina Mall", "screen": "Screen 1"},
                    "starts_at": "2026-12-22T23:55:00+05:30",
                    "format": "3D",
                    "seat_map": {
                        "platform": "district",
                        "show_id": "district|123|456|2026-12-22",
                        "fetched_at": "2026-12-22T17:00:00+05:30",
                        "areas": [{"code": "CLUB", "name": "Club", "price": 210.98}],
                        "rows": [{
                            "label": "A",
                            "seats": [
                                {"number": "1", "area_code": "CLUB", "area_name": "Club", "status": "available", "price": 210.98},
                                {"number": "2", "area_code": "CLUB", "area_name": "Club", "status": "accessible", "price": 210.98},
                                {"number": "3", "area_code": "CLUB", "area_name": "Club", "status": "booked", "price": 210.98},
                                {"number": "4", "area_code": "CLUB", "area_name": "Club", "status": "held", "price": 210.98},
                                {"number": "5", "area_code": "CLUB", "area_name": "Club", "status": "unknown", "price": 210.98},
                            ],
                        }],
                    },
                }
            ],
        },
    }


def test_converts_one_district_show_and_preserves_statuses():
    result = convert_seatfinder_result(
        fixture(), show_id="district|123|456|2026-12-22"
    )
    assert result["show"]["venue"] == "INOX: The Marina Mall"
    assert result["show"]["starts_at"] == "2026-12-22T23:55:00+05:30"
    seats = result["seat_map"]["rows"][0]["seats"]
    assert [seat["status"] for seat in seats] == [
        "available", "available", "booked", "held", "unknown"
    ]
    assert seats[2]["price"] == 210.98
    assert result["seat_map"]["show_id"] == "district|123|456|2026-12-22"


def test_requires_exactly_one_show():
    payload = fixture()
    payload["data"]["shows"].append(payload["data"]["shows"][0])
    try:
        convert_seatfinder_result(
            payload, show_id="district|123|456|2026-12-22"
        )
    except ValueError as exc:
        assert "found 2" in str(exc)
    else:
        raise AssertionError("duplicate show ID must be rejected")


def test_rejects_summary_only_output():
    payload = fixture()
    payload["data"]["shows"][0]["seat_map"].pop("rows")
    try:
        convert_seatfinder_result(
            payload, show_id="district|123|456|2026-12-22"
        )
    except ValueError as exc:
        assert "--detail full" in str(exc)
    else:
        raise AssertionError("summary-only seat map must be rejected")


def test_rejects_non_district_result():
    payload = fixture()
    payload["data"]["shows"][0]["platform"] = "bms"
    payload["data"]["shows"][0]["seat_map"]["platform"] = "bms"
    try:
        convert_seatfinder_result(
            payload, show_id="district|123|456|2026-12-22"
        )
    except ValueError as exc:
        assert "District" in str(exc)
    else:
        raise AssertionError("BMS result must be rejected by District adapter")
