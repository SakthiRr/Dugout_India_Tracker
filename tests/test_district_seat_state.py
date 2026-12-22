from dugout_india.collectors.seat_state import normalize_seat_state


def test_district_wheelchair_seats_are_bookable_but_keep_source_labels():
    wheelchair = normalize_seat_state("wheelchair")
    companion = normalize_seat_state("wheelchair_companion")

    assert wheelchair["seat_status"] == "available"
    assert wheelchair["source_status_code"] == "wheelchair"
    assert companion["seat_status"] == "available"
    assert companion["source_status_code"] == "wheelchair_companion"


def test_district_sold_and_blocked_remain_distinct():
    assert normalize_seat_state("sold")["seat_status"] == "booked"
    assert normalize_seat_state("blocked")["seat_status"] == "blocked"
