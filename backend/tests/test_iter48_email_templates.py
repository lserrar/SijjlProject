# Iteration 48: email charter redesign - admin templates list/preview/test-all + structural checks + regressions
import os
import re
import pytest
import requests

BASE_URL = (os.environ.get('REACT_APP_BACKEND_URL') or os.environ.get('EXPO_PUBLIC_BACKEND_URL')
            or open('/app/frontend/.env').read().split('EXPO_PUBLIC_BACKEND_URL=')[1].split()[0]).rstrip('/')
ADMIN = {"email": "loubna.serrar@gmail.com", "password": "Admin123!"}
KEYS = ['new_course', 'new_episodes', 'promotion', 'renewal', 'payment_failed', 'welcome', 'subscription',
        'password_reset', 'trial_soon', 'trial_over', 'referral_signup', 'referral_reward', 'referee_welcome']
NOTIF = {'new_course', 'new_episodes', 'promotion', 'renewal', 'payment_failed'}


@pytest.fixture(scope="module")
def s():
    ses = requests.Session()
    r = ses.post(f"{BASE_URL}/api/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    d = r.json()
    ses.headers.update({"Authorization": f"Bearer {d.get('token') or d.get('access_token')}"})
    return ses


# Templates list
def test_templates_list(s):
    r = s.get(f"{BASE_URL}/api/admin/emails/templates")
    assert r.status_code == 200
    data = r.json()
    assert [t['key'] for t in data] == KEYS
    assert all(t['label'] and t['subject'] for t in data)


def test_templates_requires_auth():
    assert requests.get(f"{BASE_URL}/api/admin/emails/templates").status_code in (401, 403)
    assert requests.get(f"{BASE_URL}/api/admin/emails/templates/welcome").status_code in (401, 403)
    assert requests.post(f"{BASE_URL}/api/admin/emails/templates/test-all").status_code in (401, 403)


def test_unknown_template_404(s):
    assert s.get(f"{BASE_URL}/api/admin/emails/templates/nope").status_code == 404


# Structure of each preview
@pytest.mark.parametrize("key", KEYS)
def test_template_structure(s, key):
    r = s.get(f"{BASE_URL}/api/admin/emails/templates/{key}")
    assert r.status_code == 200
    assert 'text/html' in r.headers['content-type']
    h = r.text
    head = h.split('</head>')[0]
    assert 'fonts.googleapis.com/css2?family=Cinzel' in head and 'EB+Garamond' in head
    assert '<meta name="color-scheme" content="dark">' in head
    assert '<meta name="supported-color-schemes" content="dark">' in head
    assert '@media only screen and (max-width:620px)' in head
    low = h.lower()
    for bad in ('linear-gradient', 'border-radius', 'display:flex', 'display: flex', 'display:grid', 'display: grid'):
        assert bad not in low, bad
    assert re.search(r'<a href="https://sijillproject.com"[^>]*><img src="https://sijillproject.com/api/site/email/logo-sijill.png"[^>]*width="230"[^>]*alt="SIJILL PROJECT\."', h)
    assert '© 2026 Sijill Project. Tous droits réservés.' in h
    assert len(r.content) < 100 * 1024
    assert 'width="600"' in h and 'border:1px solid #222222' in h
    assert 'role="presentation"' in h
    if key in NOTIF:
        assert "Gérer mes préférences d'emails" in h and '/mon-compte' in h
    else:
        assert 'Cet email a été envoyé automatiquement. Merci de ne pas y répondre.' in h


def test_logo_png():
    r = requests.get(f"{BASE_URL}/api/site/email/logo-sijill.png")
    assert r.status_code == 200 and r.headers['content-type'].startswith('image/png')
    assert r.content[:8] == b'\x89PNG\r\n\x1a\n'
    import struct
    w, hgt = struct.unpack('>II', r.content[16:24])
    assert (w, hgt) == (923, 90)


# Test-all: SMTP broken in preview -> structured failure, not a crash
def test_templates_test_all(s):
    r = s.post(f"{BASE_URL}/api/admin/emails/templates/test-all", timeout=120)
    assert r.status_code == 200
    d = r.json()
    assert d['sent_to'] == ADMIN['email']
    assert [x['key'] for x in d['results']] == KEYS
    print({x['key']: (x['success'], x['error']) for x in d['results']})


# Regressions
def test_campaign_test_mode_smtp_error(s):
    r = s.post(f"{BASE_URL}/api/admin/emails/campaign", json={"subject": "TEST_subj", "title": "TEST_title", "message": "TEST_msg", "test": True})
    assert r.status_code in (200, 400)
    if r.status_code == 400:
        assert "Échec de l'envoi" in r.json().get('detail', '')


def test_campaigns_and_audience(s):
    r = s.get(f"{BASE_URL}/api/admin/emails/campaigns")
    assert r.status_code == 200 and isinstance(r.json(), list)
    a = s.get(f"{BASE_URL}/api/admin/emails/audience")
    assert a.status_code == 200
    assert set(a.json().keys()) == {'new_courses', 'new_episodes', 'subscription_reminder', 'promotions'}
