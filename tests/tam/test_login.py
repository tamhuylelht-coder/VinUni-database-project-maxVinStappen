import pytest

from conftest import ACCOUNTS

# The page each role lands on after signing in
HOME = {"admin": "/admin/drivers", "steward": "/calendar", "manager": "/manager", "public": "/standings"}
ERROR = "Invalid username or password"


# An unknown user gets the same message, so usernames cannot be guessed
@pytest.mark.parametrize("username", [*ACCOUNTS.values(), "no_such_user"])
def test_wrong_password_is_refused(visitor, username):
	response = visitor.login(username, "wrong-password")
	assert response.status_code == 200
	assert ERROR in response.text
	# Still not signed in
	assert visitor.get("/manager").status_code == 403


@pytest.mark.parametrize("role", HOME)
def test_correct_password_opens_role_page(visitor, password, role):
	response = visitor.login(ACCOUNTS[role], password)
	assert response.status_code == 302
	assert response.headers["Location"] == HOME[role]
	assert visitor.get(HOME[role]).status_code == 200
