import pytest

from conftest import ACCOUNTS

# Each private page and the only role that may open it
PAGES = {
	"/admin": "admin",
	"/admin/drivers/3": "admin",
	"/admin/search?q=co": "admin",
	"/steward": "steward",
	"/admin/drivers": "admin",
	"/admin/drivers/new": "admin",
	"/admin/audit": "admin",
	"/manager": "manager",
	"/steward/cost-cap": "steward",
	"/steward/races/29/results": "steward",
	"/steward/races/29/penalties": "steward",
}


@pytest.mark.parametrize("path", PAGES)
@pytest.mark.parametrize("role", ACCOUNTS)
def test_role_is_refused_on_other_role_pages(sign_in, role, path):
	# The owner must get the page, so a 403 cannot come from a broken page
	expected = 200 if PAGES[path] == role else 403
	assert sign_in(role).get(path).status_code == expected


@pytest.mark.parametrize("path", PAGES)
def test_visitor_is_refused_on_private_pages(visitor, path):
	assert visitor.get(path).status_code == 403
