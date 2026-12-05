"""Marketing & lifecycle emails (course announcements, offers, subscription reminders)."""
import asyncio
import html
import logging
import uuid
from datetime import datetime, timezone

from utils.email_service import send_email, get_base_template

logger = logging.getLogger(__name__)
_RUNNING = set()  # keep references so campaign tasks are not garbage-collected

SITE_URL = 'https://sijillproject.com'
APP_URL = 'https://app.sijillproject.com'
PREF_DEFAULTS = {'new_courses': True, 'new_episodes': True, 'subscription_reminder': True, 'promotions': False}


def render_email(heading: str, body_html: str, cta_label: str = '', cta_url: str = '') -> str:
    button = (
        f'<p style="text-align:center;margin:32px 0;"><a href="{html.escape(cta_url)}" '
        f'style="background:#04D182;color:#0a0a0a;padding:14px 28px;border-radius:6px;text-decoration:none;'
        f'font-weight:600;display:inline-block;">{html.escape(cta_label)}</a></p>'
    ) if cta_label and cta_url else ''
    content = f"""
        <h2 style="margin:0 0 20px;color:#ffffff;font-size:22px;">{html.escape(heading)}</h2>
        <div style="color:#cccccc;font-size:15px;line-height:1.7;">{body_html}</div>
        {button}
        <p style="margin-top:32px;color:#777;font-size:12px;">
            Vous recevez cet email car vous êtes inscrit·e sur Sijill Project.
            <a href="{SITE_URL}/mon-compte" style="color:#04D182;">Gérer mes préférences d'emails</a>
        </p>"""
    return get_base_template(content, heading)


def text_to_html(text: str) -> str:
    paras = [p.strip() for p in (text or '').split('\n\n') if p.strip()]
    return ''.join(f'<p style="margin:0 0 14px;">{html.escape(p).replace(chr(10), "<br>")}</p>' for p in paras)


def course_email(course: dict, kind: str) -> tuple:
    title = course.get('title') or ''
    scholar = course.get('scholar_name') or ''
    summary = course.get('summary') or course.get('description') or ''
    if kind == 'new_course':
        subject, heading, intro = f"Nouveau cours : {title}", "Un nouveau cours est disponible", "Un nouveau cours vient de rejoindre le catalogue Sijill."
    else:
        subject, heading, intro = f"Nouveaux épisodes : {title}", "De nouveaux épisodes sont en ligne", "De nouveaux épisodes viennent d'être ajoutés à ce cours."
    body = (
        f'<p style="margin:0 0 14px;">{html.escape(intro)}</p>'
        f'<p style="margin:0 0 6px;font-size:18px;color:#fff;"><strong>{html.escape(title)}</strong></p>'
        + (f'<p style="margin:0 0 14px;color:#04D182;">{html.escape(scholar)}</p>' if scholar else '')
        + (f'<p style="margin:0 0 14px;">{html.escape(summary[:600])}</p>' if summary else '')
    )
    return subject, render_email(heading, body, 'Écouter le cours', f"{APP_URL}/course/{course['id']}")


async def recipients(db, pref_key: str) -> list:
    prefs = {p['user_id']: p async for p in db.notification_preferences.find({}, {'_id': 0})}
    out = []
    async for u in db.users.find({'email': {'$nin': [None, '']}}, {'_id': 0, 'user_id': 1, 'email': 1, 'name': 1}):
        if prefs.get(u['user_id'], {}).get(pref_key, PREF_DEFAULTS[pref_key]):
            out.append(u)
    return out


async def _run_campaign(db, campaign_id: str, users: list, subject: str, html_body: str):
    sent = failed = 0
    for i, u in enumerate(users, 1):
        res = await asyncio.to_thread(send_email, u['email'], u.get('name') or '', subject, html_body)
        if res.get('success'):
            sent += 1
        else:
            failed += 1
        if i % 20 == 0:
            await db.email_campaigns.update_one({'id': campaign_id}, {'$set': {'sent': sent, 'failed': failed}})
        await asyncio.sleep(0.3)
    await db.email_campaigns.update_one({'id': campaign_id}, {'$set': {
        'sent': sent, 'failed': failed, 'status': 'done', 'finished_at': datetime.now(timezone.utc).isoformat()}})
    logger.info(f"Campaign {campaign_id} done: {sent} sent, {failed} failed")


async def start_campaign(db, *, kind: str, pref_key: str, subject: str, html_body: str, meta: dict, created_by: str) -> dict:
    users = await recipients(db, pref_key)
    doc = {
        'id': str(uuid.uuid4()), 'kind': kind, 'subject': subject, 'pref_key': pref_key,
        'total': len(users), 'sent': 0, 'failed': 0, 'status': 'sending',
        'created_by': created_by, 'created_at': datetime.now(timezone.utc).isoformat(), **meta,
    }
    await db.email_campaigns.insert_one(dict(doc))
    task = asyncio.create_task(_run_campaign(db, doc['id'], users, subject, html_body))
    _RUNNING.add(task)
    task.add_done_callback(_RUNNING.discard)
    return doc


async def _user_wants(db, user_id: str, pref_key: str) -> bool:
    p = await db.notification_preferences.find_one({'user_id': user_id}, {'_id': 0}) or {}
    return p.get(pref_key, PREF_DEFAULTS[pref_key])


async def send_renewal_reminder(db, sub: dict, renew_at: datetime, amount: float) -> bool:
    """Returns True when nothing needs retrying (sent, or user opted out)."""
    user = await db.users.find_one({'user_id': sub.get('user_id')}, {'_id': 0, 'email': 1, 'name': 1})
    if not user or not await _user_wants(db, sub['user_id'], 'subscription_reminder'):
        return True
    body = text_to_html(
        f"Bonjour {user.get('name') or ''},\n\n"
        f"Votre abonnement annuel Sijill sera renouvelé automatiquement le {renew_at.strftime('%d/%m/%Y')} "
        f"pour un montant de {amount:.2f} €.\n\n"
        "Aucune action n'est nécessaire si vous souhaitez continuer. Vous pouvez gérer votre abonnement depuis votre espace."
    )
    html_body = render_email("Votre abonnement sera bientôt renouvelé", body, 'Mon compte', f"{SITE_URL}/mon-compte")
    res = await asyncio.to_thread(send_email, user['email'], user.get('name') or '', "Rappel : renouvellement de votre abonnement Sijill", html_body)
    return bool(res.get('success'))


async def send_payment_failed(db, sub: dict):
    user = await db.users.find_one({'user_id': sub.get('user_id')}, {'_id': 0, 'email': 1, 'name': 1})
    if not user:
        return
    body = text_to_html(
        f"Bonjour {user.get('name') or ''},\n\n"
        "Le dernier prélèvement de votre abonnement Sijill n'a pas pu être effectué.\n\n"
        "Mettez à jour votre carte bancaire depuis votre espace pour conserver votre accès aux cours. "
        "Stripe retentera automatiquement le paiement dans les prochains jours."
    )
    html_body = render_email("Échec du paiement de votre abonnement", body, 'Mettre à jour ma carte', f"{SITE_URL}/mon-compte")
    await asyncio.to_thread(send_email, user['email'], user.get('name') or '', "Action requise : paiement de votre abonnement Sijill", html_body)
