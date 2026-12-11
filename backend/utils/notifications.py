"""Marketing & lifecycle emails (course announcements, offers, subscription reminders)."""
import asyncio
import html
import logging
import uuid
from datetime import datetime, timezone

from utils.email_service import (
    send_email, get_base_template, DEFAULT_FOOTER_NOTE, em_title, em_p, em_button, em_link, em_section,
    C_GREEN, C_MUTED, C_TEXT, F_TITLE, F_BODY,
)

logger = logging.getLogger(__name__)
_RUNNING = set()  # keep references so campaign tasks are not garbage-collected

SITE_URL = 'https://sijillproject.com'
APP_URL = 'https://app.sijillproject.com'
PREF_DEFAULTS = {'new_courses': True, 'new_episodes': True, 'subscription_reminder': True, 'promotions': False}


def render_email(heading: str, body_html: str, cta_label: str = '', cta_url: str = '') -> str:
    button = em_button(cta_url, html.escape(cta_label)) if cta_label and cta_url else ''
    footer = ("Vous recevez cet email car vous êtes inscrit·e sur Sijill Project. "
              + em_link(f"{SITE_URL}/mon-compte", "Gérer mes préférences d'emails")
              + "<br>" + DEFAULT_FOOTER_NOTE)
    return get_base_template(em_title(html.escape(heading)) + body_html + button, heading, footer_note=footer)


def text_to_html(text: str) -> str:
    paras = [p.strip() for p in (text or '').split('\n\n') if p.strip()]
    return ''.join(em_p(html.escape(p).replace(chr(10), "<br>")) for p in paras)


def course_email(course: dict, kind: str) -> tuple:
    title = course.get('title') or ''
    scholar = course.get('scholar_name') or ''
    summary = course.get('summary') or course.get('description') or ''
    if kind == 'new_course':
        subject, heading, intro = f"Nouveau cours : {title}", "Un nouveau cours est disponible", "Un nouveau cours vient de rejoindre le catalogue Sijill."
    else:
        subject, heading, intro = f"Nouveaux épisodes : {title}", "De nouveaux épisodes sont en ligne", "De nouveaux épisodes viennent d'être ajoutés à ce cours."
    body = em_p(html.escape(intro)) + em_section(
        f'<p style="margin:0 0 8px 0;font-family:{F_TITLE};font-size:22px;line-height:1.35;color:{C_TEXT};">{html.escape(title)}</p>'
        + (f'<p style="margin:0 0 14px 0;font-family:{F_BODY};font-size:18px;color:{C_GREEN};">{html.escape(scholar)}</p>' if scholar else '')
        + (f'<p style="margin:0 0 8px 0;font-family:{F_BODY};font-size:17px;line-height:1.6;color:{C_MUTED};">{html.escape(summary[:600])}</p>' if summary else '')
    )
    return subject, render_email(heading, body, 'Écouter le cours', f"{APP_URL}/course/{course['id']}")


def renewal_reminder_email(name: str, renew_at: datetime, amount: float) -> tuple:
    body = text_to_html(
        f"Bonjour {name},\n\n"
        f"Votre abonnement annuel Sijill sera renouvelé automatiquement le {renew_at.strftime('%d/%m/%Y')} "
        f"pour un montant de {amount:.2f} €.\n\n"
        "Aucune action n'est nécessaire si vous souhaitez continuer. Vous pouvez gérer votre abonnement depuis votre espace."
    )
    return ("Rappel : renouvellement de votre abonnement Sijill",
            render_email("Votre abonnement sera bientôt renouvelé", body, 'Mon compte', f"{SITE_URL}/mon-compte"))


def payment_failed_email(name: str) -> tuple:
    body = text_to_html(
        f"Bonjour {name},\n\n"
        "Le dernier prélèvement de votre abonnement Sijill n'a pas pu être effectué.\n\n"
        "Mettez à jour votre carte bancaire depuis votre espace pour conserver votre accès aux cours. "
        "Stripe retentera automatiquement le paiement dans les prochains jours."
    )
    return ("Action requise : paiement de votre abonnement Sijill",
            render_email("Échec du paiement de votre abonnement", body, 'Mettre à jour ma carte', f"{SITE_URL}/mon-compte"))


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
    subject, html_body = renewal_reminder_email(user.get('name') or '', renew_at, amount)
    res = await asyncio.to_thread(send_email, user['email'], user.get('name') or '', subject, html_body)
    return bool(res.get('success'))


async def send_payment_failed(db, sub: dict):
    user = await db.users.find_one({'user_id': sub.get('user_id')}, {'_id': 0, 'email': 1, 'name': 1})
    if not user:
        return
    subject, html_body = payment_failed_email(user.get('name') or '')
    await asyncio.to_thread(send_email, user['email'], user.get('name') or '', subject, html_body)


def build_samples(admin_name: str) -> list:
    """One rendering of every email type with sample data: [(key, label, subject, html)]."""
    from utils import email_service as es
    sample_course = {'id': 'cours-al-kindi', 'title': 'Al-Kindī — le premier philosophe des Arabes',
                     'scholar_name': 'Meryem Sebti',
                     'summary': "Vie, contexte et œuvre du « philosophe des Arabes », premier artisan de la falsafa à Bagdad."}
    out = []
    for kind, label in (('new_course', 'Annonce « Nouveau cours »'), ('new_episodes', 'Annonce « Nouveaux épisodes »')):
        subject, body = course_email(sample_course, kind)
        out.append((kind, label, subject, body))
    out.append(('promotion', 'Newsletter « Offres et actualités »', 'Les inscriptions sont ouvertes !',
                render_email('Bienvenue dans Sijill', text_to_html(
                    "Exemple de newsletter rédigée depuis le menu Emails.\n\nUne ligne vide crée un nouveau paragraphe."),
                    'Découvrir les formules', f'{SITE_URL}/tarification')))
    out.append(('renewal', 'Rappel de renouvellement', *renewal_reminder_email(admin_name, datetime.now(timezone.utc), 84.0)))
    out.append(('payment_failed', 'Échec de paiement', *payment_failed_email(admin_name)))
    calls = [
        ('welcome', 'Bienvenue', lambda: es.send_welcome_email('x', admin_name)),
        ('subscription', "Confirmation d'abonnement", lambda: es.send_subscription_confirmation('x', admin_name, 'Founder · mensuel', 7.0, '05/01/2027')),
        ('password_reset', 'Mot de passe oublié', lambda: es.send_password_reset_email('x', admin_name, f'{SITE_URL}/reset-password?token=exemple')),
        ('trial_soon', "Fin d'essai (bientôt)", lambda: es.send_trial_expiration_email('x', admin_name, 3)),
        ('trial_over', "Fin d'essai (terminé)", lambda: es.send_trial_expiration_email('x', admin_name, 0)),
        ('referral_signup', 'Parrainage — nouveau filleul', lambda: es.send_referral_signup_notification('x', admin_name, 'Ibn Rushd')),
        ('referral_reward', 'Parrainage — récompense', lambda: es.send_referral_conversion_notification('x', admin_name, 'Ibn Rushd', 1)),
        ('referee_welcome', 'Parrainage — bienvenue filleul', lambda: es.send_referee_welcome_notification('x', admin_name, 'Ibn Rushd', 1)),
    ]
    for key, label, fn in calls:
        captured = []
        token = es.CAPTURE.set(captured)
        try:
            fn()
        finally:
            es.CAPTURE.reset(token)
        out.append((key, label, captured[0][0], captured[0][1]))
    return out
