# Plain script (not pytest): v15p month-parenthetical removal check — inserts TEST_ docs, restarts backend, verifies, deletes.
import time, subprocess, uuid
from pymongo import MongoClient
db = MongoClient("mongodb://localhost:27017")["test_database"]
ids = {}
src = 'A (juillet 2026) B (janvier 2027) C (décembre 2026)'
exp = 'A B (janvier 2027) C (décembre 2026)'
src2 = 'X (sept. 2026) Y (oct. 2026) Z (nov. 2026) W (Juin 2026).'
exp2 = 'X Y Z W.'
for coll in ('modules', 'courses'):
    i = f"TEST_{uuid.uuid4().hex[:8]}"
    db[coll].insert_one({'id': i, 'title': 'TEST_paren', 'description': src, 'summary': src2, 'other_text': src, 'is_active': False})
    ids[coll] = i
subprocess.run(['sudo', 'supervisorctl', 'restart', 'backend'])
time.sleep(25)
ok = True
try:
    for coll, i in ids.items():
        d = db[coll].find_one({'id': i})
        print(coll, repr(d['description']), repr(d['summary']), repr(d['other_text']))
        ok &= d['description'] == exp and d['summary'] == exp2 and d['other_text'] == src
finally:
    for coll, i in ids.items():
        db[coll].delete_one({'id': i})
print('PASS' if ok else 'FAIL')
