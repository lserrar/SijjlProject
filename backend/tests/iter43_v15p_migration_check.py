# Iter43: v15p migration check — insert TEST_ course with bad spellings, restart backend, verify, delete
import subprocess, sys, time
import requests
from pymongo import MongoClient

env = {}
for line in open("/app/backend/.env"):
    if "=" in line:
        k, v = line.strip().split("=", 1)
        env[k] = v.strip('"')
db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
TID = "TEST_iter43_v15p"
db.courses.delete_one({"id": TID})
db.courses.insert_one({"id": TID, "title": "TEST_ v15p", "scholar_name": "Cédric Molino Mochetto",
                       "description": "Selon Ibn Khaldûn et Dr. Yannis Mahil, Yanis Mahil, Gregory Vandamme, Meyssa Ben Saad.",
                       "slug": "test-khaldûn-slug", "is_active": False, "is_launch_catalog": False})
try:
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=True)
    for _ in range(60):
        try:
            if requests.get("http://localhost:8001/api/cursus", timeout=5).status_code == 200:
                break
        except Exception:
            pass
        time.sleep(2)
    time.sleep(3)
    d = db.courses.find_one({"id": TID}, {"_id": 0})
    print(d)
    ok = (d["scholar_name"] == "Cédric Molino-Machetto"
          and d["description"] == "Selon Ibn Khaldūn et Yannis Mahil, Yannis Mahil, Grégory Vandamme, Meyssa Ben Saâd."
          and d["slug"] == "test-khaldûn-slug")
    print("V15P PASS" if ok else "V15P FAIL")
finally:
    db.courses.delete_one({"id": TID})
    print("cleanup remaining:", db.courses.count_documents({"id": TID}))
