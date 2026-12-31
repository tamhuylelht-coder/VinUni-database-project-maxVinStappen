import pytest

# A form of each kind, with the role that may send it
FORMS = [
	("admin", "/admin/drivers/new"),
	("steward", "/steward/races/29/results"),
	("steward", "/steward/races/29/penalties"),
	("public", "/logout"),
]


# The message shows that the CSRF check refused the form, not a missing field
def assert_csrf_refused(response):
	assert response.status_code == 400
	assert "CSRF" in response.text


@pytest.mark.parametrize("role, path", FORMS)
def test_form_without_csrf_token_is_refused(sign_in, role, path):
	assert_csrf_refused(sign_in(role).post(path))


def test_login_without_csrf_token_is_refused(visitor, password):
	assert_csrf_refused(visitor.post("/login", {"username": "admin", "password": password}))


def test_form_with_wrong_csrf_token_is_refused(sign_in):
	assert_csrf_refused(sign_in("admin").post("/admin/drivers/new", {"csrf_token": "wrong"}))
