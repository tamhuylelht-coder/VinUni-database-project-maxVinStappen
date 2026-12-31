import re

import pytest

# manager_cobalt belongs to team 3. Team 5 belongs to the other manager.
OWN_TEAM, OTHER_TEAM = "Cobalt Works", "Ember Motorsport"


# The CSRF token differs between requests, so it is removed before comparing
def without_token(page):
	return re.sub(r'name="csrf_token"[^>]*value="[^"]+"', "", page)


@pytest.mark.parametrize("query", ["?team_id=5", "?team=5", "?id=5"])
def test_manager_cannot_see_another_team(sign_in, query):
	manager = sign_in("manager")
	own = manager.get("/manager").text
	changed = manager.get("/manager" + query)
	assert OWN_TEAM in own and OTHER_TEAM not in own
	assert changed.status_code == 200
	assert without_token(changed.text) == without_token(own)


# The record pages take an ID in the address, but only an admin may open them
@pytest.mark.parametrize("path", ["/admin/teams/5/edit", "/admin/contracts/1/edit", "/admin/expenses/1/edit"])
def test_manager_cannot_open_records_by_id(sign_in, path):
	assert sign_in("manager").get(path).status_code == 403
