# Iteration 46 — admin can clear available_date (course/audio/module) + catalogue/intervenant checks
import os
import pytest
import requests

BASE_URL = (os.environ.get('REACT_APP_BACKEND_URL') or os.environ.get('EXPO_PUBLIC_BACKEND_URL')).rstrip('/')
ADMIN = {"email": "loubna.serrar@gmail.com", "password": "Admin123!"}
TARGET = 'cours-post-avicennisme'


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    r = sess.post(f"{BASE_URL}/api/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    tok = r.json().get('token') or r.json().get('access_token')
    sess.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    return sess


@pytest.fixture(scope="module")
def test_course(s):
    r = s.post(f"{BASE_URL}/api/admin/courses", json={
        "title": "TEST_clear_date_course", "description": "TEST_", "topic": "TEST", "level": "TEST",
        "scholar_id": "sch-sebti", "scholar_name": "TEST_scholar", "available_date": "mai 2026",
        "is_launch_catalog": False})
    assert r.status_code == 200, r.text
    cid = r.json()['id']
    yield cid
    s.delete(f"{BASE_URL}/api/admin/courses/{cid}")


def _get_admin_course(s, cid):
    r = s.get(f"{BASE_URL}/api/admin/courses")
    assert r.status_code == 200
    data = r.json()
    items = data if isinstance(data, list) else data.get('courses', data.get('items', []))
    return next((c for c in items if c['id'] == cid), None)


# ── Course available_date clearing ──
class TestCourseClear:
    def test_set_date(self, s, test_course):
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": "janvier 2027"})
        assert r.status_code == 200, r.text
        assert r.json()['available_date'] == 'janvier 2027'

    def test_omit_keeps(self, s, test_course):
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"title": "TEST_clear_date_course2"})
        assert r.status_code == 200
        assert r.json()['available_date'] == 'janvier 2027'
        assert r.json()['title'] == 'TEST_clear_date_course2'

    def test_clear_null(self, s, test_course):
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": None})
        assert r.status_code == 200, r.text
        assert r.json()['available_date'] is None
        c = _get_admin_course(s, test_course)
        assert c is not None and c.get('available_date') is None

    def test_clear_empty_string(self, s, test_course):
        s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": "mai 2026"})
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": ""})
        assert r.status_code == 200, r.text
        assert r.json()['available_date'] is None

    def test_only_null_payload_not_400(self, s, test_course):
        # Old bug: {available_date:null} alone → "Aucune mise à jour fournie"
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": None})
        assert r.status_code == 200

    def test_full_modal_payload(self, s, test_course):
        body = {"title": "TEST_clear_date_course3", "summary": "TEST_sum", "available_date": None,
                "scholar_id": "sch-sebti", "co_scholar_ids": [], "status": "preparing",
                "is_launch_catalog": True, "recruiting": True}
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json=body)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d['available_date'] is None and d['is_launch_catalog'] is True and d['recruiting'] is True
        assert d['coming_soon'] is True and d['is_active'] is True
        assert d['seed_locked'] is True and d['status_locked'] is True
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"recruiting": False, "is_launch_catalog": False, "status": "draft"})
        d = r.json()
        assert d['recruiting'] is False and d['is_launch_catalog'] is False and d['is_active'] is False

    def test_clear_scholar_id(self, s, test_course):
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"scholar_id": ""})
        assert r.status_code == 200
        assert r.json()['scholar_id'] is None

    def test_invalid_status(self, s, test_course):
        r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "bogus"})
        assert r.status_code == 400

    def test_404(self, s):
        r = s.put(f"{BASE_URL}/api/admin/courses/does-not-exist-xyz", json={"available_date": None})
        assert r.status_code == 404


# ── Audio + module clearing ──
class TestAudioModuleClear:
    def test_audio_clear(self, s, test_course):
        r = s.post(f"{BASE_URL}/api/admin/audios", json={"title": "TEST_ep", "available_date": "mai 2026"})
        assert r.status_code == 200, r.text
        aid = r.json()['id']
        try:
            r = s.put(f"{BASE_URL}/api/admin/audios/{aid}", json={"available_date": None})
            assert r.status_code == 200, r.text
            assert r.json()['available_date'] is None
            s.put(f"{BASE_URL}/api/admin/audios/{aid}", json={"available_date": "juin 2027"})
            r = s.put(f"{BASE_URL}/api/admin/audios/{aid}", json={"available_date": ""})
            assert r.json()['available_date'] is None
            r = s.put(f"{BASE_URL}/api/admin/audios/{aid}", json={"youtube_url": "", "published_at": None})
            assert r.status_code == 200
            assert r.json()['youtube_url'] is None and r.json()['published_at'] is None
        finally:
            s.delete(f"{BASE_URL}/api/admin/audios/{aid}")

    def test_module_available_date(self, s, test_course):
        r = s.post(f"{BASE_URL}/api/admin/modules", json={"name": "TEST_mod", "course_id": test_course})
        assert r.status_code == 200, r.text
        mid = r.json()['id']
        try:
            r = s.put(f"{BASE_URL}/api/admin/modules/{mid}", json={"available_date": "mai 2026", "name": "TEST_mod2"})
            assert r.status_code == 200
            mods = s.get(f"{BASE_URL}/api/admin/modules", params={"course_id": test_course}).json()
            m = next(x for x in mods if x['id'] == mid)
            assert m['name'] == 'TEST_mod2'
            # ModuleUpdate has no available_date field → expected to be persisted if feature claims support
            assert m.get('available_date') == 'mai 2026', "ModuleUpdate ignores available_date (field missing in model)"
        finally:
            s.delete(f"{BASE_URL}/api/admin/modules/{mid}")


# ── Customer case: public visibility ──
class TestCustomerCase:
    def test_course_state(self, s):
        c = _get_admin_course(s, TARGET)
        assert c is not None
        assert c.get('available_date') in (None, '')
        assert c.get('is_launch_catalog') is True, f"is_launch_catalog={c.get('is_launch_catalog')}"
        assert c.get('recruiting') in (False, None)
        assert c.get('scholar_id')

    def test_catalogue_has_course(self, s):
        r = requests.get(f"{BASE_URL}/api/catalogue")
        assert r.status_code == 200
        items = [i for i in r.json() if i.get('course_id') == TARGET or i.get('id') == TARGET]
        assert items, "cours-post-avicennisme missing from /api/catalogue"
        for i in items:
            assert 'date à fixer' not in str(i.get('available_date') or '')

    def test_public_course(self):
        r = requests.get(f"{BASE_URL}/api/courses/{TARGET}")
        assert r.status_code == 200
        assert r.json()['id'] == TARGET
