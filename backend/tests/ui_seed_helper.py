# Helper for UI tests: seed / mutate / cleanup TEST_ users + fake subscriptions for /mon-compte
import os, sys, json, uuid
from datetime import datetime, timezone, timedelta
import requests
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
mdb = MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
B = 'http://localhost:8001'
cmd = sys.argv[1]
if cmd == 'user':
    email = f"test_ui_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{B}/api/auth/register", json={'email': email, 'password': 'Password123!', 'name': 'TEST_Ui User'}).json()
    print(json.dumps({'email': email, 'token': r['token'], 'user_id': r['user']['user_id']}))
elif cmd == 'sub_monthly':
    uid = sys.argv[2]; now = datetime.now(timezone.utc)
    mdb.subscriptions.insert_one({'user_id': uid, 'status': 'active', 'plan_id': 'founder_monthly', 'interval': 'month', 'paid_invoices_count': 3,
        'commitment_months': 12, 'current_period_end': now + timedelta(days=20), 'commitment_min_end': now + timedelta(days=270),
        'stripe_subscription_id': 'sub_fake', 'created_at': now})
elif cmd == 'sub_yearly':
    mdb.subscriptions.update_one({'user_id': sys.argv[2], 'stripe_subscription_id': 'sub_fake'}, {'$set': {'plan_id': 'founder_yearly', 'yearly_upfront': True, 'interval': 'year'}})
elif cmd == 'cleanup':
    for uid in sys.argv[2:]:
        mdb.users.delete_one({'user_id': uid})
        mdb.subscriptions.delete_many({'user_id': uid, 'stripe_subscription_id': 'sub_fake'})
        mdb.referrals.delete_many({'$or': [{'referee_id': uid}, {'referrer_id': uid}]})
        mdb.notification_preferences.delete_many({'user_id': uid})
