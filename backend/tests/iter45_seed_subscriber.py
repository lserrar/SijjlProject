# Iter45 helper: set a TEST user's subscription/trial state exactly like Stripe webhook / variants.
# Usage: python iter45_seed_subscriber.py <user_id> <mode>
#   mode: stripe | naive | iso_offset | iso_nooffset | trial_naive | expired_naive | cleanup
import asyncio, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, '/app/backend')
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
from motor.motor_asyncio import AsyncIOMotorClient
from utils.stripe_subscriptions import _on_subscription_upserted


async def main(uid, mode):
    db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
    now = datetime.now(timezone.utc)
    sub_id = f'sub_TEST_{uid}'
    if mode == 'cleanup':
        await db.subscriptions.delete_many({'stripe_subscription_id': sub_id})
        await db.users.delete_one({'user_id': uid})
        print('cleaned'); return
    await db.users.update_one({'user_id': uid}, {'$unset': {'subscription': '', 'trial': ''}})
    if mode == 'stripe':
        await _on_subscription_upserted(db, {
            'id': sub_id, 'customer': f'cus_TEST_{uid}', 'status': 'active',
            'metadata': {'user_id': uid, 'plan_id': 'founder_monthly', 'commitment_months': '12'},
            'items': {'data': [{'price': {'id': 'p', 'recurring': {'interval': 'month'}},
                                'current_period_start': int(now.timestamp()),
                                'current_period_end': int((now + timedelta(days=30)).timestamp())}]}})
    elif mode == 'naive':
        await db.users.update_one({'user_id': uid}, {'$set': {'subscription.expires_at': (now + timedelta(days=30)).replace(tzinfo=None), 'subscription.plan_id': 'x'}})
    elif mode == 'iso_offset':
        await db.users.update_one({'user_id': uid}, {'$set': {'subscription.expires_at': (now + timedelta(days=30)).isoformat(), 'subscription.plan_id': 'x'}})
    elif mode == 'iso_nooffset':
        await db.users.update_one({'user_id': uid}, {'$set': {'subscription.expires_at': (now + timedelta(days=30)).replace(tzinfo=None).isoformat(), 'subscription.plan_id': 'x'}})
    elif mode == 'trial_naive':
        await db.users.update_one({'user_id': uid}, {'$set': {'trial.expires_at': (now + timedelta(days=7)).replace(tzinfo=None)}})
    elif mode == 'expired_naive':
        await db.users.update_one({'user_id': uid}, {'$set': {'subscription.expires_at': (now - timedelta(days=3)).replace(tzinfo=None), 'subscription.plan_id': 'x'}})
    u = await db.users.find_one({'user_id': uid}, {'_id': 0, 'subscription': 1, 'trial': 1})
    print(mode, u)

asyncio.run(main(sys.argv[1], sys.argv[2]))
