import re

import pytest


# Race 29 is completed, and driver 13 did not finish
def test_retired_driver_is_listed_after_the_winner(visitor):
	rows = re.findall(r'<td class="c-position"[^>]*>\s*([^<\s]+)', visitor.get("/races/29").text)
	assert rows[:3] == ["1", "2", "3"]
	assert rows[-1] == "—"


def test_race_control_links_to_open_rounds(sign_in):
	page = sign_in("steward").get("/steward").text
	assert "/steward/races/30/results" in page
	assert "10 of 12" in page


def test_entry_list_selects_the_team_of_the_driver(sign_in):
	page = sign_in("steward").get("/steward/races/30/results?driver_id=3").text
	assert re.search(r'<option value="2" selected>Basalt Racing', page)
	# The steward account cannot read contracts, so no salary may appear
	assert "11900000" not in page


# These forms are refused, so the demo data does not change
@pytest.mark.parametrize("time", ["1:99:00", "fast", "1:2:3:4"])
def test_wrong_race_time_is_refused_and_kept(sign_in, time):
	steward, path = sign_in("steward"), "/steward/races/30/results"
	response = steward.post(path, {"csrf_token": steward.token(path), "action": "save", "driver_id": 1,
		"team_id": 1, "status": "finished", "laps_completed": 55, "total_time_ms": time})
	assert response.status_code == 422
	assert "Write times as" in response.text and f'value="{time}"' in response.text


def test_rejected_contract_keeps_the_form(sign_in):
	admin, path = sign_in("admin"), "/admin/contracts/new"
	response = admin.post(path, {"csrf_token": admin.token(path), "driver_id": 3, "team_id": 1,
		"role": "reserve", "start_date": "2026-05-04"})
	assert response.status_code == 422
	assert "This driver already has a contract in that period" in response.text
	assert 'value="2026-05-04"' in response.text


def test_duplicate_name_is_explained(sign_in):
	admin, path = sign_in("admin"), "/admin/teams/new"
	response = admin.post(path, {"csrf_token": admin.token(path), "name": "Aurora GP", "base_country": "Norway"})
	assert response.status_code == 422
	assert "There is already a team with this name" in response.text


def test_used_driver_cannot_be_deleted(sign_in):
	admin = sign_in("admin")
	page = admin.get("/admin/drivers/3")
	assert "cannot be deleted while other records use it" in page.text
	response = admin.post("/admin/drivers/3/delete", {"csrf_token": admin.token("/admin/drivers/new")})
	assert response.status_code == 303
	assert "Other records still use this one" in admin.get("/admin/drivers/3").text


@pytest.mark.parametrize("address", ["https://example.com", "//example.com", "/admin/../login", "javascript:alert(1)"])
def test_return_address_stays_inside_administration(sign_in, address):
	page = sign_in("admin").get("/admin/contracts/new?back=" + address).text
	assert 'name="back" value="/admin/contracts"' in page
