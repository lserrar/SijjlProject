# SendPulse SMTP Email Service for Sijill Project
# Uses SMTP protocol with TLS

import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict
import contextvars

# When set to a list, send_email() records (subject, html) instead of sending (admin previews).
CAPTURE = contextvars.ContextVar('email_capture', default=None)

logger = logging.getLogger(__name__)


def get_smtp_config():
    """Get SMTP configuration from environment (read dynamically)."""
    return {
        'host': os.environ.get('SMTP_HOST', 'smtp-pulse.com'),
        'port': int(os.environ.get('SMTP_PORT', '587')),
        'user': os.environ.get('SMTP_USER', ''),
        'password': os.environ.get('SMTP_PASSWORD', ''),
        'sender_email': os.environ.get('SMTP_SENDER_EMAIL', ''),
        'sender_name': os.environ.get('SMTP_SENDER_NAME', 'Sijill Project'),
    }


def is_email_configured() -> bool:
    """Check if SMTP credentials are configured."""
    config = get_smtp_config()
    return bool(config['user'] and config['password'] and config['sender_email'])


def send_email(
    to_email: str,
    to_name: str,
    subject: str,
    html_content: str,
    text_content: Optional[str] = None
) -> Dict:
    """
    Send an email via SMTP (SendPulse).
    
    Args:
        to_email: Recipient email address
        to_name: Recipient name
        subject: Email subject
        html_content: HTML body of the email
        text_content: Plain text fallback (optional)
    
    Returns:
        dict with 'success' and 'message' or 'error'
    """
    captured = CAPTURE.get()
    if captured is not None:
        captured.append((subject, html_content))
        return {'success': True, 'captured': True}
    if not is_email_configured():
        logger.warning("SMTP not configured - email not sent")
        return {'success': False, 'error': 'Email service not configured'}
    
    # Get config dynamically
    config = get_smtp_config()
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{config['sender_name']} <{config['sender_email']}>"
        msg['To'] = f"{to_name} <{to_email}>"
        
        # Add plain text and HTML parts
        if text_content:
            part1 = MIMEText(text_content, 'plain', 'utf-8')
            msg.attach(part1)
        
        part2 = MIMEText(html_content, 'html', 'utf-8')
        msg.attach(part2)
        
        # Connect and send
        with smtplib.SMTP(config['host'], config['port']) as server:
            server.starttls()
            server.login(config['user'], config['password'])
            server.send_message(msg)
        
        logger.info(f"Email sent successfully to {to_email}")
        return {'success': True, 'message': 'Email sent'}
        
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"SMTP authentication error: {e}")
        return {'success': False, 'error': 'Authentication failed'}
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error: {e}")
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Email exception: {e}")
        return {'success': False, 'error': str(e)}


# ─── Email Templates ────────────────────────────────────────────────────────

# ─── Charte email (site Sijill) ─────────────────────────────────────────────
# Tables + inline styles only; web fonts with Georgia fallbacks (Gmail ignores web fonts).

LOGO_URL = 'https://sijillproject.com/api/site/email/logo-sijill.png'
C_BG, C_BORDER, C_TEXT, C_MUTED, C_FAINT, C_GREEN = '#0A0A0A', '#222222', '#E8E4DC', '#8A8478', '#555049', '#04D182'
F_TITLE = "Cinzel,'Trajan Pro',Georgia,'Times New Roman',serif"
F_BODY = "'EB Garamond',Garamond,Georgia,'Times New Roman',serif"
DEFAULT_FOOTER_NOTE = "Cet email a été envoyé automatiquement. Merci de ne pas y répondre."


def em_title(text: str) -> str:
    return (f'<h1 style="margin:0 0 24px 0;font-family:{F_TITLE};font-weight:400;font-size:32px;line-height:1.25;'
            f'color:{C_TEXT};">{text.replace(" !", "&nbsp;!").replace(" ?", "&nbsp;?")}</h1>')


def em_eyebrow(text: str) -> str:
    return (f'<table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 14px 0;"><tr>'
            f'<td valign="middle" style="width:36px;"><div style="width:36px;height:1px;background-color:{C_GREEN};font-size:0;line-height:0;">&nbsp;</div></td>'
            f'<td style="padding-left:12px;font-family:{F_TITLE};font-size:11px;letter-spacing:5px;text-transform:uppercase;'
            f'color:{C_GREEN};white-space:nowrap;">{text}</td></tr></table>')


def em_p(html: str, muted: bool = False, size: int = 18, align: str = 'left', margin: str = '0 0 18px 0') -> str:
    return (f'<p style="margin:{margin};font-family:{F_BODY};font-size:{size}px;line-height:1.6;'
            f'color:{C_MUTED if muted else C_TEXT};text-align:{align};">{html}</p>')


def em_strong(text: str, green: bool = False) -> str:
    return f'<strong style="font-weight:500;color:{C_GREEN if green else C_TEXT};">{text}</strong>'


def em_link(href: str, text: str) -> str:
    return f'<a href="{href}" style="color:{C_GREEN};text-decoration:underline;">{text}</a>'


def em_button(href: str, label: str, secondary: bool = False, align: str = 'left') -> str:
    bg, fg, border = ('transparent', C_TEXT, '1px solid #3a3a3a') if secondary else (C_GREEN, C_BG, f'1px solid {C_GREEN}')
    return (f'<table role="presentation" cellspacing="0" cellpadding="0" border="0" align="{align}" style="margin:30px 0 8px 0;"><tr>'
            f'<td style="background-color:{bg};border:{border};">'
            f'<a href="{href}" style="display:inline-block;padding:15px 30px;font-family:{F_TITLE};font-weight:600;font-size:12px;'
            f'letter-spacing:3px;text-transform:uppercase;color:{fg};text-decoration:none;">{label}</a>'
            f'</td></tr></table><div style="clear:both;line-height:0;font-size:0;">&nbsp;</div>')


def em_list(items: list) -> str:
    rows = ''.join(
        f'<tr><td valign="top" style="width:30px;padding:0 0 10px 0;font-family:{F_BODY};font-size:18px;line-height:1.6;color:{C_GREEN};">—</td>'
        f'<td style="padding:0 0 10px 0;font-family:{F_BODY};font-size:18px;line-height:1.6;color:{C_TEXT};">{it}</td></tr>'
        for it in items)
    return f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 8px 0;">{rows}</table>'


def em_section(inner: str) -> str:
    """Block separated by thin rules (replaces the old tinted boxes)."""
    return (f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:28px 0;">'
            f'<tr><td style="border-top:1px solid {C_BORDER};border-bottom:1px solid {C_BORDER};padding:26px 0 18px 0;">{inner}</td></tr></table>')


def em_highlight(eyebrow: str, value: str, caption: str, note: str = '') -> str:
    return em_section(
        em_eyebrow(eyebrow)
        + f'<p style="margin:0;font-family:{F_TITLE};font-size:48px;line-height:1.1;color:{C_GREEN};">{value}</p>'
        + em_p(caption, margin='6px 0 8px 0')
        + (em_p(note, muted=True, size=15, margin='0 0 8px 0') if note else ''))


def em_rows(rows: list) -> str:
    cells = ''.join(
        f'<tr><td style="padding:12px 0;font-family:{F_TITLE};font-size:11px;letter-spacing:2px;text-transform:uppercase;color:{C_MUTED};'
        f'{"border-top:1px solid " + C_BORDER + ";" if i else ""}">{k}</td>'
        f'<td align="right" style="padding:12px 0;font-family:{F_BODY};font-size:18px;color:{C_GREEN if accent else C_TEXT};'
        f'{"border-top:1px solid " + C_BORDER + ";" if i else ""}">{v}</td></tr>'
        for i, (k, v, accent) in enumerate(rows))
    return em_section(f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">{cells}</table>')


def get_base_template(content: str, title: str = "Sijill Project", footer_note: str = None) -> str:
    """Wrap content in the Sijill email layout (dark, Cinzel/Garamond, logo header)."""
    note = footer_note if footer_note is not None else DEFAULT_FOOTER_NOTE
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="dark">
<meta name="supported-color-schemes" content="dark">
<title>{title}</title>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=EB+Garamond:ital,wght@0,400;0,500;1,400&display=swap" rel="stylesheet">
<style>
:root {{ color-scheme: dark; supported-color-schemes: dark; }}
body {{ margin:0; padding:0; background-color:{C_BG}; }}
@media only screen and (max-width:620px) {{
  .em-card {{ width:100% !important; }}
  .em-pad {{ padding-left:22px !important; padding-right:22px !important; }}
  .em-logo {{ width:200px !important; height:auto !important; }}
  .em-outer {{ padding:0 !important; }}
}}
</style>
</head>
<body style="margin:0;padding:0;background-color:{C_BG};">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:{C_BG};">
<tr><td align="center" class="em-outer" style="padding:32px 12px;">
<table role="presentation" class="em-card" width="600" cellspacing="0" cellpadding="0" border="0" style="width:600px;max-width:600px;background-color:{C_BG};border:1px solid {C_BORDER};">
<tr><td class="em-pad" align="left" style="padding:30px 36px 26px 36px;border-bottom:1px solid {C_BORDER};">
<a href="https://sijillproject.com" style="text-decoration:none;"><img src="{LOGO_URL}" class="em-logo" width="230" alt="SIJILL PROJECT." style="display:block;width:230px;height:auto;border:0;outline:none;color:{C_TEXT};font-family:{F_TITLE};font-size:20px;letter-spacing:4px;"></a>
</td></tr>
<tr><td class="em-pad" style="padding:40px 36px 32px 36px;font-family:{F_BODY};font-size:18px;line-height:1.6;color:{C_TEXT};">
{content}
</td></tr>
<tr><td class="em-pad" align="center" style="padding:26px 36px 22px 36px;border-top:1px solid {C_BORDER};">
<p style="margin:0;font-family:{F_BODY};font-size:14px;line-height:1.6;color:{C_MUTED};text-align:center;">{note}</p>
</td></tr>
<tr><td class="em-pad" align="center" style="padding:18px 36px 22px 36px;border-top:1px solid {C_BORDER};">
<p style="margin:0;font-family:{F_TITLE};font-size:10px;letter-spacing:2px;color:{C_FAINT};text-align:center;">© 2026 Sijill Project. Tous droits réservés.</p>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


# ─── Welcome Email ──────────────────────────────────────────────────────────

def send_welcome_email(
    user_email: str,
    user_name: str
) -> Dict:
    """Send welcome email to new user."""
    subject = "🌟 Bienvenue sur Sijill Project !"

    content = (
        em_title("Bienvenue sur Sijill !")
        + em_p(f"Bonjour {em_strong(user_name)},")
        + em_p(f"Merci de rejoindre {em_strong('Sijill Project', green=True)}, votre plateforme académique dédiée aux sciences islamiques.")
        + em_section(
            em_p(em_strong("Découvrez nos cursus :"), margin='0 0 14px 0')
            + em_list([
                f"{em_strong('Falsafa')} - La grande tradition philosophique",
                f"{em_strong('Kalām')} - Théologie et droit islamique",
                f"{em_strong('Sciences islamiques')} - Coran, hadith, historiographie",
                f"{em_strong('Arts & Littérature')} - Poésie, musique, géographie",
                f"{em_strong('Spiritualités')} - Soufisme, ismaélisme, dialogues",
            ]))
        + em_button("https://sijillproject.com", "Découvrir les cours")
    )

    html = get_base_template(content, "Bienvenue - Sijill Project")
    text = f"Bienvenue {user_name} sur Sijill Project ! Découvrez nos cours sur les sciences islamiques."

    return send_email(user_email, user_name, subject, html, text)


# ─── Referral Notification Emails ───────────────────────────────────────────

def send_referral_signup_notification(
    referrer_email: str,
    referrer_name: str,
    referee_name: str
) -> Dict:
    """Notify referrer when someone signs up with their referral code."""
    subject = "🎉 Nouveau filleul inscrit avec votre code !"

    content = (
        em_title("Bonne nouvelle !")
        + em_p(f"Bonjour {em_strong(referrer_name)},")
        + em_p(f"{em_strong(referee_name, green=True)} vient de s'inscrire sur Sijill grâce à votre code de parrainage !")
        + em_section(
            em_p(em_strong("Prochaine étape :"), margin='0 0 10px 0')
            + em_p(f"Dès que {referee_name} souscrira à un abonnement, vous recevrez automatiquement {em_strong('1 mois gratuit', green=True)} en récompense !"))
        + em_p("Continuez à partager votre code pour gagner encore plus de mois gratuits.", muted=True, size=16)
    )

    html = get_base_template(content, "Nouveau filleul - Sijill")
    text = f"Bonjour {referrer_name}, {referee_name} vient de s'inscrire avec votre code de parrainage !"

    return send_email(referrer_email, referrer_name, subject, html, text)


def send_referral_conversion_notification(
    referrer_email: str,
    referrer_name: str,
    referee_name: str,
    free_months: int = 1
) -> Dict:
    """Notify referrer when their referral converts (subscribes)."""
    subject = f"🎁 Félicitations ! Vous avez gagné {free_months} mois gratuit{'s' if free_months > 1 else ''} !"

    content = (
        em_title("Félicitations !")
        + em_p(f"Bonjour {em_strong(referrer_name)},")
        + em_p(f"Votre filleul {em_strong(referee_name, green=True)} vient de souscrire à un abonnement Sijill !")
        + em_highlight("Votre récompense", str(free_months), f"mois gratuit{'s' if free_months > 1 else ''}")
        + em_p("Ce mois gratuit a été automatiquement ajouté à votre abonnement.", muted=True, size=16)
    )

    html = get_base_template(content, "Récompense parrainage - Sijill")
    text = f"Félicitations {referrer_name} ! {referee_name} a souscrit et vous gagnez {free_months} mois gratuit !"

    return send_email(referrer_email, referrer_name, subject, html, text)


def send_referee_welcome_notification(
    referee_email: str,
    referee_name: str,
    referrer_name: str,
    free_months: int = 1
) -> Dict:
    """Welcome email to new user who signed up with referral code."""
    subject = "🌟 Bienvenue sur Sijill - Votre bonus de parrainage vous attend !"

    content = (
        em_title("Bienvenue sur Sijill !")
        + em_p(f"Bonjour {em_strong(referee_name)},")
        + em_p(f"Merci de rejoindre Sijill grâce à {em_strong(referrer_name, green=True)} !")
        + em_highlight("Votre bonus parrainage", str(free_months), f"mois gratuit{'s' if free_months > 1 else ''}",
                       f"offert{'s' if free_months > 1 else ''} lors de votre premier abonnement")
        + em_button("https://sijillproject.com", "Découvrir les cours")
    )

    html = get_base_template(content, "Bienvenue - Sijill")
    text = f"Bienvenue {referee_name} sur Sijill ! Grâce à {referrer_name}, vous bénéficiez de {free_months} mois gratuit."

    return send_email(referee_email, referee_name, subject, html, text)


# ─── Subscription Emails ────────────────────────────────────────────────────

def send_subscription_confirmation(
    user_email: str,
    user_name: str,
    plan_name: str,
    amount: float,
    end_date: str
) -> Dict:
    """Send subscription confirmation email."""
    subject = "✅ Votre abonnement Sijill est activé"

    content = (
        em_title("Abonnement activé !")
        + em_p(f"Bonjour {em_strong(user_name)},")
        + em_p(f"Votre abonnement {em_strong(plan_name, green=True)} est maintenant actif.")
        + em_rows([("Plan", plan_name, False), ("Montant", f"{amount:.2f} €", True), ("Valide jusqu'au", end_date, False)])
        + em_p("Vous avez maintenant accès à l'ensemble du catalogue Sijill. Bon apprentissage !", muted=True, size=16)
    )

    html = get_base_template(content, "Abonnement confirmé - Sijill")
    text = f"Bonjour {user_name}, votre abonnement {plan_name} est activé jusqu'au {end_date}."

    return send_email(user_email, user_name, subject, html, text)


def send_password_reset_email(
    user_email: str,
    user_name: str,
    reset_link: str
) -> Dict:
    """Send password reset email."""
    subject = "🔐 Réinitialisation de votre mot de passe Sijill"

    content = (
        em_title("Réinitialisation du mot de passe")
        + em_p(f"Bonjour {em_strong(user_name)},")
        + em_p("Vous avez demandé la réinitialisation de votre mot de passe. Cliquez sur le bouton ci-dessous :")
        + em_button(reset_link, "Réinitialiser mon mot de passe")
        + em_p("Ce lien expire dans 1 heure.", muted=True, size=15, margin='24px 0 8px 0')
        + em_p("Si vous n'avez pas demandé cette réinitialisation, ignorez cet email.", muted=True, size=15, margin='0')
    )

    html = get_base_template(content, "Mot de passe - Sijill")
    text = f"Bonjour {user_name}, réinitialisez votre mot de passe ici : {reset_link}"

    return send_email(user_email, user_name, subject, html, text)


# ─── Trial Expiration Email ─────────────────────────────────────────────────

def send_trial_expiration_email(
    user_email: str,
    user_name: str,
    days_remaining: int = 0
) -> Dict:
    """Send email when trial is about to expire or has expired."""

    brand = em_strong('Sijill Project', green=True)
    if days_remaining > 0:
        subject = f"⏰ Votre essai gratuit Sijill expire dans {days_remaining} jour{'s' if days_remaining > 1 else ''}"
        title = f"Plus que {days_remaining} jour{'s' if days_remaining > 1 else ''} !"
        message = f"Votre essai gratuit de {brand} arrive à son terme dans {days_remaining} jour{'s' if days_remaining > 1 else ''}."
    else:
        subject = "📚 Votre essai gratuit Sijill est terminé - Continuez votre apprentissage"
        title = "Votre essai est terminé"
        message = f"Votre période d'essai gratuit de {brand} est maintenant terminée."

    price = lambda amount, per: (
        f'<p style="margin:0;font-family:{F_TITLE};font-size:26px;color:{C_GREEN};">{amount}</p>'
        f'<p style="margin:4px 0 0 0;font-family:{F_BODY};font-size:15px;color:{C_MUTED};">{per}</p>')
    yearly_note = '/an <span style="color:' + C_GREEN + ';">(-25%)</span>'
    content = (
        em_title(title)
        + em_p(f"Bonjour {em_strong(user_name)},")
        + em_p(message)
        + em_section(
            em_p(em_strong("Continuez à explorer nos contenus :"), margin='0 0 14px 0')
            + em_list(["Plus de 100 heures de cours audio", "5 cursus complets (Falsafa, Kalām, Sciences islamiques...)",
                       "Des professeurs experts reconnus", "Nouveaux contenus ajoutés régulièrement"]))
        + em_eyebrow("Nos offres")
        + f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:6px 0 0 0;"><tr>'
          f'<td width="50%" style="padding:10px 0;">{price("9,99€", "/mois")}</td>'
          f'<td width="50%" style="padding:10px 0 10px 24px;border-left:1px solid {C_BORDER};">{price("89,99€", yearly_note)}</td>'
          f'</tr></table>'
        + em_button("https://sijillproject.com/pages/abonnement.html", "S'abonner maintenant")
        + em_p(f"Des questions ? Contactez-nous à {em_link('mailto:contact@sijillproject.com', 'contact@sijillproject.com')}",
               muted=True, size=15, margin='26px 0 0 0')
    )

    html = get_base_template(content, "Essai gratuit - Sijill")
    text = f"Bonjour {user_name}, votre essai gratuit Sijill se termine. Abonnez-vous sur sijillproject.com/pages/abonnement.html"

    return send_email(user_email, user_name, subject, html, text)
