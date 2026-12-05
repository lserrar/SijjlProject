# Iter43: past availability-date hiding (drop_past_date_label) + canonical scholar name spellings (v15p)
import os
import re
import sys
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient

BASE = "http://localhost:8001/api"
sys.path.insert(0, "/app/backend")

BAD_NAMES = ["Mochetto", "Molino Machetto", "Dr. Yannis", "Dr Yannis", "Yanis Mahil",
             "Gregory Vandamme", "Meyssa Ben Saad", "Khaldûn"]
FR = {'janvier': 1, 'février': 2, 'mars': 3, 'avril': 4, 'mai': 5, 'juin': 6, 'juillet': 7,
      'août': 8, 'septembre': 9, 'octobre': 10, 'novembre': 11, 'décembre': 12}


def is_past(label):
    if not label:
        return False
    last = label.split('→')[-1].strip().lower()
    m = re.match(r'^(\d{4})-(\d{2})', last)
    now = datetime.now(timezone.utc)
    if m:
        return (int(m.group(1)), int(m.group(2))) < (now.year, now.month)
    m = re.search(r'([a-zéû]+)\.?\s+(\d{4})', last)
    if not m:
        return False
    mon = next((v for k, v in FR.items() if k.startswith(m.group(1))), None)
    return bool(mon) and (int(m.group(2)), mon) < (now.year, now.month)


def _env():
    env = {}
    for line in open("/app/backend/.env"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip('"')
    return env


@pytest.fixture(scope="module")
def db():
    env = _env()
    return MongoClient(env["MONGO_URL"])[env["DB_NAME"]]


# Unit: drop_past_date_label
class TestDropPastDateLabel:
    def test_unit(self):
        from server import drop_past_date_label as f
        assert f('juillet 2026') is None
        assert f('sept. 2026') is None
        assert f('Septembre 2026') is None
        assert f('2026-07-01') is None
        assert f('mars 2026 → mai 2026') is None
        assert f('décembre 2026') == 'décembre 2026'
        assert f('janvier 2027') == 'janvier 2027'
        assert f('Bientôt') == 'Bientôt'
        assert f(None) is None
        assert f('') == ''


# API: /catalogue, /courses, /courses/{id}
class TestCatalogueApi:
    def test_catalogue_dates_and_names(self):
        r = requests.get(f"{BASE}/catalogue", timeout=30)
        assert r.status_code == 200
        items = r.json()
        assert len(items) > 0
        past = [(i['id'], i['available_date']) for i in items if is_past(i.get('available_date'))]
        assert not past, past
        bad = [(i['id'], i['scholar_name']) for i in items
               if any(b in (i.get('scholar_name') or '') for b in BAD_NAMES)]
        assert not bad, bad
        n = len({i['course_id'] for i in items})
        print("distinct courses in catalogue:", n, "cards:", len(items))

    def test_courses_by_cursus_and_detail(self):
        cursus = requests.get(f"{BASE}/cursus", timeout=30).json()
        assert len(cursus) >= 7
        seen = 0
        for cu in cursus:
            r = requests.get(f"{BASE}/courses", params={"cursus_id": cu['id']}, timeout=30)
            assert r.status_code == 200
            for c in r.json():
                assert not is_past(c.get('available_date')), (c['id'], c.get('available_date'))
                d = requests.get(f"{BASE}/courses/{c['id']}", timeout=30)
                assert d.status_code == 200
                dj = d.json()
                assert not is_past(dj.get('available_date')), (c['id'], dj.get('available_date'))
                assert not any(b in (dj.get('scholar_name') or '') for b in BAD_NAMES), dj.get('scholar_name')
                seen += 1
        assert seen > 0

    def test_all_courses(self):
        r = requests.get(f"{BASE}/courses", timeout=30)
        assert r.status_code == 200
        assert not [c['id'] for c in r.json() if is_past(c.get('available_date'))]


# DB scan for bad spellings (string fields, top-level + nested)
class TestDbScan:
    def test_no_bad_spellings(self, db):
        hits = []

        def walk(coll, did, path, v):
            if isinstance(v, str):
                for b in ["Mochetto", "Khaldûn", "Yanis Mahil", "Dr. Yannis Mahil", "Gregory Vandamme"]:
                    if b in v:
                        hits.append((coll, did, path, b))
            elif isinstance(v, dict):
                for k, x in v.items():
                    walk(coll, did, f"{path}.{k}", x)
            elif isinstance(v, list):
                for i, x in enumerate(v):
                    walk(coll, did, f"{path}[{i}]", x)

        for coll in ("scholars", "courses", "modules", "audios", "cursus"):
            for d in db[coll].find({}, {"_id": 0}):
                for k, v in d.items():
                    walk(coll, d.get("id"), k, v)
        print("hits:", hits[:30], "total", len(hits))
        non_biblio = [h for h in hits if 'biblio' not in h[2].lower()]
        assert not non_biblio, non_biblio[:30]
