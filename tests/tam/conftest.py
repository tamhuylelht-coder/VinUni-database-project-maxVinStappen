# Shared setup for the web tests. The site must be running (docker compose up).
import os
import re

import pytest
import requests

URL = os.environ.get("RLMS_URL", "http://127.0.0.1:5000")
# Demo account of each role
ACCOUNTS = {"admin": "admin", "steward": "steward", "manager": "manager_cobalt", "public": "public"}


# One visitor with its own cookies
class Browser:
	def __init__(self):
		self.session = requests.Session()

	def get(self, path):
		return self.session.get(URL + path, timeout=10)

	# Sends a form as given, without adding a CSRF token
	def post(self, path, data=None):
		return self.session.post(URL + path, data=data or {}, timeout=10, allow_redirects=False)

	# The token hidden in the forms of a page
	def token(self, path):
		return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', self.get(path).text).group(1)

	def login(self, username, password):
		data = {"csrf_token": self.token("/login"), "username": username, "password": password}
		return self.post("/login", data)


@pytest.fixture(scope="session")
def password():
	value = os.environ.get("DEMO_PASSWORD")
	if not value:
		pytest.fail("Set DEMO_PASSWORD to the password of the demo accounts")
	return value


@pytest.fixture
def visitor():
	return Browser()


# sign_in("admin") returns a browser signed in with that role
@pytest.fixture
def sign_in(password):
	def signed_in(role):
		browser = Browser()
		response = browser.login(ACCOUNTS[role], password)
		assert response.status_code == 302, f"Could not sign in as {ACCOUNTS[role]}. Check DEMO_PASSWORD."
		return browser
	return signed_in
