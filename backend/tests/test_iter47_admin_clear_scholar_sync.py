# Iteration 47: module available_date clear, scholar_name sync, summary clear on admin course PUT
import os
import uuid
import pytest
import requests

BASE_URL = (os.environ.get('REACT_APP_BACKEND_URL') or os.environ.get('EXPO_PUBLIC_BACKEND_URL')
            or open('/app/frontend/.env').read().split('EXPO_PUBLIC_BACKEND_URL=')[1].split()[0]).rstrip('/')
ADMIN = {"email": "loubna.serrar@gmail.com", "password": "Admin123!"}


@pytest.fixture(scope="module")
def s():
    ses = requests.Session()
    r = ses.post(f"{BASE_URL}/api/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    d = r.json()
    ses.headers.update({"Authorization": f"Bearer {d.get('token') or d.get('access_token')}"})
    return ses


@pytest.fixture(scope="module")
def test_course(s):
    cid = f"TEST_c_{uuid.uuid4().hex[:6]}"
    r = s.post(f"{BASE_URL}/api/admin/courses", json={
        "id": cid, "title": f"TEST_course {cid}", "description": "TEST_desc", "summary": "TEST_summary",
        "cursus_id": "cursus-falsafa", "scholar_name": "Old Name", "topic": "TEST", "level": "Débutant",
        "scholar_id": "sch-sebti", "is_active": False})
    assert r.status_code in (200, 201), r.text
    cid = r.json().get("id", cid)
    yield cid
    s.delete(f"{BASE_URL}/api/admin/courses/{cid}")


@pytest.fixture(scope="module")
def test_module(s, test_course):
    r = s.post(f"{BASE_URL}/api/admin/modules", json={
        "name": "TEST_module", "description": "TEST", "course_id": test_course, "scholar_name": "x", "order": 99})
    assert r.status_code in (200, 201), r.text
    mid = r.json().get("id") or r.json().get("module", {}).get("id")
    yield mid
    s.delete(f"{BASE_URL}/api/admin/modules/{mid}")


def _get_module(s, mid):
    r = s.get(f"{BASE_URL}/api/admin/modules")
    data = r.json()
    items = data if isinstance(data, list) else data.get("modules", data.get("items", []))
    return next((m for m in items if m.get("id") == mid), None)


def _get_course(s, cid):
    r = s.get(f"{BASE_URL}/api/admin/courses")
    data = r.json()
    items = data if isinstance(data, list) else data.get("courses", data.get("items", []))
    return next((c for c in items if c.get("id") == cid), None)


# Module available_date set / clear
def test_module_available_date_set_then_clear(s, test_module):
    r = s.put(f"{BASE_URL}/api/admin/modules/{test_module}", json={"available_date": "janvier 2027"})
    assert r.status_code == 200
    assert _get_module(s, test_module).get("available_date") == "janvier 2027"
    r = s.put(f"{BASE_URL}/api/admin/modules/{test_module}", json={"available_date": None})
    assert r.status_code == 200
    assert _get_module(s, test_module).get("available_date") is None


# scholar_name synced from scholar_id + co_scholar_ids
def test_scholar_name_sync(s, test_course):
    r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}",
              json={"scholar_id": "sch-saban", "co_scholar_ids": ["sch-rizvi"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["scholar_id"] == "sch-saban"
    assert d["scholar_name"] == "Aysu Saban · Sajjad H. Rizvi"
    assert d["seed_locked"] is True
    r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"scholar_id": "sch-sebti", "co_scholar_ids": []})
    assert r.json()["scholar_name"] == "Meryem Sebti"
    assert _get_course(s, test_course)["scholar_name"] == "Meryem Sebti"


# Summary / description clear
def test_summary_clear(s, test_course):
    r = s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"summary": "", "description": ""})
    assert r.status_code == 200, r.text
    c = _get_course(s, test_course)
    assert c.get("summary") == ""
    assert c.get("description") == ""


# Course available_date clear
def test_course_available_date_clear(s, test_course):
    s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": "TEST_2027"})
    assert _get_course(s, test_course)["available_date"] == "TEST_2027"
    s.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"available_date": None})
    assert _get_course(s, test_course)["available_date"] is None


# Customer case state (after admin edit + restarts)
def test_customer_case_in_catalogue(s):
    r = requests.get(f"{BASE_URL}/api/catalogue")
    assert r.status_code == 200
    assert "cours-post-avicennisme" in r.text
