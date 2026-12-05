# Iteration 42: course editorial status, announce campaigns, email campaigns, progress summary
import os
import time
import uuid
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/') or os.environ['EXPO_PUBLIC_BACKEND_URL'].rstrip('/')
ADMIN = {"email": "loubna.serrar@gmail.com", "password": "Admin123!"}

mc = MongoClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
db = mc[os.environ.get('DB_NAME', 'test_database')]

state = {"course_ids": [], "campaign_ids": [], "user_ids": [], "progress": []}


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip(f"admin login failed {r.status_code} {r.text[:200]}")
    tok = r.json().get("token") or r.json().get("access_token")
    s.headers.update({"Authorization": f"Bearer {tok}"})
    s.user = r.json().get("user", {})
    yield s
    # cleanup only what we created
    for cid in state["course_ids"]:
        db.courses.delete_one({"id": cid})
    for camp in state["campaign_ids"]:
        db.email_campaigns.delete_one({"id": camp})
    for uid in state["user_ids"]:
        db.users.delete_one({"user_id": uid})
        db.user_sessions.delete_many({"user_id": uid})
    for q in state["progress"]:
        db.user_progress.delete_one(q)


@pytest.fixture(scope="module")
def normal_user():
    s = requests.Session()
    email = f"TEST_iter42_{uuid.uuid4().hex[:6]}@example.com"
    r = s.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_iter42"})
    if r.status_code not in (200, 201):
        pytest.skip(f"register failed {r.status_code} {r.text[:200]}")
    d = r.json()
    tok = d.get("token") or d.get("access_token")
    s.headers.update({"Authorization": f"Bearer {tok}"})
    uid = (d.get("user") or {}).get("user_id") or db.users.find_one({"email": email})["user_id"]
    state["user_ids"].append(uid)
    s.uid = uid
    return s


@pytest.fixture(scope="module")
def test_course(admin):
    r = admin.post(f"{BASE_URL}/api/admin/courses", json={
        "title": "TEST_iter42 course", "description": "TEST desc", "scholar_name": "TEST scholar",
        "thematique_id": None, "scholar_id": "TEST", "topic": "TEST", "level": "debutant"})
    assert r.status_code in (200, 201), r.text
    cid = r.json()["id"]
    state["course_ids"].append(cid)
    return cid


# ── Status mapping
class TestCourseStatus:
    @pytest.mark.parametrize("status,active,soon", [("draft", False, True), ("preparing", True, True), ("final", True, False)])
    def test_status_mapping(self, admin, test_course, status, active, soon):
        r = admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": status})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["is_active"] is active and d["coming_soon"] is soon
        assert d["status_locked"] is True
        lst = admin.get(f"{BASE_URL}/api/admin/courses").json()
        c = next(x for x in lst if x["id"] == test_course)
        assert c["is_active"] is active and c["coming_soon"] is soon

    def test_finalized_at_set_once(self, admin, test_course):
        r = admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "final"})
        f1 = r.json().get("finalized_at")
        assert f1
        time.sleep(1)
        admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "preparing"})
        r = admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "final"})
        assert r.json().get("finalized_at") == f1

    def test_invalid_status(self, admin, test_course):
        r = admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "bogus"})
        assert r.status_code == 400


# ── Announce
class TestAnnounce:
    def test_announce_not_final_400(self, admin, test_course):
        admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "preparing"})
        r = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_course"})
        assert r.status_code == 400

    def test_announce_invalid_type(self, admin, test_course):
        r = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "xx"})
        assert r.status_code == 400

    def test_announce_new_course_flow(self, admin, test_course):
        admin.put(f"{BASE_URL}/api/admin/courses/{test_course}", json={"status": "final"})
        aud = admin.get(f"{BASE_URL}/api/admin/emails/audience").json()
        r = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_course"})
        assert r.status_code == 200, r.text
        d = r.json()
        state["campaign_ids"].append(d["id"])
        assert d["status"] == "sending" and d["kind"] == "new_course" and d["course_id"] == test_course
        assert d["total"] == aud["new_courses"]
        # dedupe
        r2 = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_course"})
        assert r2.status_code == 409 and "déjà été annoncé" in r2.json().get("detail", "")
        r3 = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_course", "force": True})
        assert r3.status_code == 200
        state["campaign_ids"].append(r3.json()["id"])

    def test_announce_new_episodes(self, admin, test_course):
        r = admin.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_episodes"})
        assert r.status_code == 200
        state["campaign_ids"].append(r.json()["id"])
        assert r.json()["pref_key"] == "new_episodes"

    def test_announce_non_admin_403(self, normal_user, test_course):
        r = normal_user.post(f"{BASE_URL}/api/admin/courses/{test_course}/announce", json={"type": "new_course"})
        assert r.status_code == 403

    def test_campaign_finishes(self, admin):
        cid = state["campaign_ids"][0]
        doc = None
        for _ in range(40):
            doc = db.email_campaigns.find_one({"id": cid}, {"_id": 0})
            if doc["status"] == "done":
                break
            time.sleep(3)
        print("campaign doc", doc)
        assert doc["status"] == "done"
        assert doc["sent"] + doc["failed"] == doc["total"]


# ── Campaigns
class TestCampaigns:
    def test_test_send(self, admin):
        r = admin.post(f"{BASE_URL}/api/admin/emails/campaign", json={"subject": "TEST_s", "title": "t", "message": "m", "test": True})
        print(r.status_code, r.text)
        assert r.status_code in (200, 502)
        if r.status_code == 502:
            assert "Échec de l'envoi" in r.json()["detail"]

    def test_missing_fields(self, admin):
        r = admin.post(f"{BASE_URL}/api/admin/emails/campaign", json={"subject": " ", "title": "t", "message": "m"})
        assert r.status_code == 400
        r = admin.post(f"{BASE_URL}/api/admin/emails/campaign", json={"subject": "s", "title": "t", "message": ""})
        assert r.status_code == 400

    def test_promotion_campaign(self, admin):
        aud = admin.get(f"{BASE_URL}/api/admin/emails/audience").json()
        r = admin.post(f"{BASE_URL}/api/admin/emails/campaign", json={"subject": "TEST_promo", "title": "TEST", "message": "Hello\n\nWorld", "cta_label": "Go", "cta_url": "https://sijillproject.com"})
        assert r.status_code == 200, r.text
        d = r.json()
        state["campaign_ids"].append(d["id"])
        assert d["kind"] == "promotion" and d["total"] == aud["promotions"]
        lst = admin.get(f"{BASE_URL}/api/admin/emails/campaigns").json()
        assert any(c["id"] == d["id"] for c in lst)
        assert all("_id" not in c for c in lst)

    def test_audience_keys(self, admin):
        d = admin.get(f"{BASE_URL}/api/admin/emails/audience").json()
        assert set(d.keys()) == {"new_courses", "new_episodes", "subscription_reminder", "promotions"}
        assert all(isinstance(v, int) for v in d.values())

    def test_campaign_non_admin(self, normal_user):
        assert normal_user.get(f"{BASE_URL}/api/admin/emails/campaigns").status_code == 403
        assert normal_user.get(f"{BASE_URL}/api/admin/emails/audience").status_code == 403


# ── Progress summary
class TestProgressSummary:
    def test_empty(self, normal_user):
        r = normal_user.get(f"{BASE_URL}/api/user/progress/summary")
        assert r.status_code == 200 and r.json() == {"courses": [], "recent": []}

    def test_unauth(self):
        assert requests.get(f"{BASE_URL}/api/user/progress/summary").status_code == 401

    def test_seeded(self, normal_user):
        course_id = None
        for cid in db.audios.distinct("course_id", {"is_active": {"$ne": False}}):
            n = db.audios.count_documents({"course_id": cid, "is_active": {"$ne": False}})
            if cid and n >= 3 and db.courses.find_one({"id": cid}):
                course_id = cid
                break
        assert course_id
        auds = list(db.audios.find({"course_id": course_id, "is_active": {"$ne": False}}, {"_id": 0, "id": 1}).limit(2))
        now = datetime.now(timezone.utc)
        for i, a in enumerate(auds):
            q = {"user_id": normal_user.uid, "content_id": a["id"]}
            db.user_progress.insert_one({**q, "content_type": "audio", "progress": 0.5 if i == 0 else 1.0,
                                         "completed": i == 1, "updated_at": now})
            state["progress"].append(q)
        normal_user.course_id = course_id
        d = normal_user.get(f"{BASE_URL}/api/user/progress/summary").json()
        print(d)
        c = next(x for x in d["courses"] if x["course_id"] == course_id)
        assert c["started"] == 2 and c["completed"] == 1 and c["total"] >= 3
        assert len(d["recent"]) == 2 and d["recent"][0]["course_id"] == course_id
