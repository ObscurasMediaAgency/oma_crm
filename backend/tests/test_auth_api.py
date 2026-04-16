import pytest
from rest_framework.test import APIClient
from apps.accounts.models import User
from tests.factories import UserFactory, AdminFactory


@pytest.mark.django_db
class TestAuthAPI:
    """Tests für Login, Register, Logout, Me."""

    def setup_method(self):
        self.client = APIClient()

    def test_register_neuer_mitarbeiter(self):
        resp = self.client.post('/api/v1/auth/register/', {
            'username': 'neuer_ma',
            'password': 'sicher12345',
            'email': 'ma@example.com',
            'first_name': 'Max',
            'last_name': 'Mustermann',
        })
        assert resp.status_code == 201
        assert 'token' in resp.json()
        assert resp.json()['user']['rolle'] == 'MITARBEITER'

    def test_register_kurzes_passwort_abgelehnt(self):
        resp = self.client.post('/api/v1/auth/register/', {
            'username': 'test',
            'password': 'kurz',
            'email': 'test@example.com',
        })
        assert resp.status_code == 400

    def test_login_erfolgreich(self):
        user = UserFactory(username='testlogin')
        user.set_password('meinpasswort')
        user.save()

        resp = self.client.post('/api/v1/auth/login/', {
            'username': 'testlogin',
            'password': 'meinpasswort',
        })
        assert resp.status_code == 200
        assert 'token' in resp.json()
        assert resp.json()['user']['username'] == 'testlogin'

    def test_login_falsche_daten(self):
        resp = self.client.post('/api/v1/auth/login/', {
            'username': 'gibts_nicht',
            'password': 'falsch',
        })
        assert resp.status_code == 400

    def test_me_authentifiziert(self):
        user = UserFactory()
        self.client.force_authenticate(user=user)
        resp = self.client.get('/api/v1/auth/me/')
        assert resp.status_code == 200
        assert resp.json()['username'] == user.username

    def test_me_ohne_auth_abgelehnt(self):
        resp = self.client.get('/api/v1/auth/me/')
        assert resp.status_code == 401

    def test_logout(self):
        user = UserFactory()
        self.client.force_authenticate(user=user)
        # Token erzeugen
        from rest_framework.authtoken.models import Token
        Token.objects.get_or_create(user=user)

        resp = self.client.post('/api/v1/auth/logout/')
        assert resp.status_code == 204

    def test_ist_admin_property(self):
        admin = AdminFactory()
        mitarbeiter = UserFactory()
        assert admin.ist_admin is True
        assert mitarbeiter.ist_admin is False
