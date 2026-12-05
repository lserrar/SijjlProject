# Iter45: subscriber (Stripe) access regression — naive/aware expires_at no longer 500s content endpoints.
import os, subprocess, uuid, requests, pytest

BASE_URL = 'http://localhost:8001'  # website served from backend; review asks localhost:8001
SEED = '/app/backend/tests/iter45_seed_subscriber.py'

ENDPOINTS = [
    '/api/scholars', '/api/scholars/sch-sebti', '/api/courses', '/api/courses/cours-al-kindi',
    '/api/courses/cours-al-kindi/resources', '/api/courses/cours-al-kindi/context',
    '/api/courses/cours-al-kindi/playlist', '/api/resources/audio',
    '/api/modules?course_id=cours-al-kindi', '/api/audios?course_id=cours-al-kindi',
    '/api/catalogue', '/api/user/access', '/api/subscription/status',
]


def seed(uid, mode):
    r = subprocess.run(['python', SEED, uid, mode], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture(scope='module')
def user():
    email = f'TEST_sub_{uuid.uuid4().hex[:8]}@example.com'
    r = requests.post(f'{BASE_URL}/api/auth/register', json={'email': email, 'password': 'Test1234!', 'name': 'TEST_Sub'})
    assert r.status_code in (200, 201), r.text
    d = r.json()
    tok = d.get('token') or d.get('access_token')
    uid = (d.get('user') or {}).get('user_id')
    if not uid:
        uid = requests.get(f'{BASE_URL}/api/auth/me', headers={'Authorization': f'Bearer {tok}'}).json()['user_id']
    yield {'uid': uid, 'token': tok, 'email': email}
    seed(uid, 'cleanup')


def check_all(tok, expect_access):
    H = {'Authorization': f'Bearer {tok}'}
    bad = []
    for ep in ENDPOINTS:
        r = requests.get(BASE_URL + ep, headers=H, timeout=60)
        if r.status_code >= 500 or (r.status_code != 200 and not (not expect_access and r.status_code == 403 and ep.endswith('/resources'))):
            bad.append((ep, r.status_code, r.text[:150]))
    acc = requests.get(f'{BASE_URL}/api/user/access', headers=H).json()
    assert acc['has_access'] is expect_access, acc
    return bad


@pytest.mark.parametrize('mode,expect', [
    ('stripe', True), ('naive', True), ('iso_offset', True), ('iso_nooffset', True),
    ('trial_naive', True), ('expired_naive', False),
])
def test_subscriber_endpoints(user, mode, expect):
    print(seed(user['uid'], mode))
    bad = check_all(user['token'], expect)
    assert not bad, bad


def test_stripe_course_detail_has_content(user):
    seed(user['uid'], 'stripe')
    H = {'Authorization': f"Bearer {user['token']}"}
    c = requests.get(f'{BASE_URL}/api/courses/cours-al-kindi', headers=H).json()
    assert c.get('id') == 'cours-al-kindi'
    s = requests.get(f'{BASE_URL}/api/scholars', headers=H).json()
    assert isinstance(s, list) and len(s) > 0
    with open('/tmp/subtok', 'w') as f:
        f.write(user['token'])
