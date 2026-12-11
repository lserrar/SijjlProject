# Compare visible text of each email template: previous git version (c92309ee^) vs current.
import sys, types, importlib.util, re, difflib, subprocess
from html.parser import HTMLParser
from datetime import datetime, timezone

sys.path.insert(0, '/app/backend')


class T(HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, tag, a):
        if tag in ('style', 'title', 'head'): self.skip += 1
        if tag == 'img':
            self.out.append('[IMG alt=%s]' % dict(a).get('alt'))
    def handle_endtag(self, tag):
        if tag in ('style', 'title', 'head'): self.skip -= 1
    def handle_data(self, d):
        if not self.skip and d.strip(): self.out.append(d.strip())


def text(h):
    p = T(); p.feed(h)
    return re.sub(r'\s+', ' ', ' '.join(p.out)).replace('\xa0', ' ')


def load_old():
    src_es = subprocess.check_output(['git', '-C', '/app', 'show', 'c92309ee^:backend/utils/email_service.py']).decode()
    src_nt = subprocess.check_output(['git', '-C', '/app', 'show', 'c92309ee^:backend/utils/notifications.py']).decode()
    es = types.ModuleType('old_es'); exec(src_es, es.__dict__)
    cap = []
    es.send_email = lambda *a, **k: cap.append((a[2], a[3])) or {'success': True}
    pkg = types.ModuleType('utils'); pkg.email_service = es
    sys.modules['utils'] = pkg; sys.modules['utils.email_service'] = es
    nt = types.ModuleType('old_nt'); exec(src_nt, nt.__dict__)
    del sys.modules['utils']; del sys.modules['utils.email_service']
    return es, nt, cap


def old_samples(name):
    es, nt, cap = load_old()
    course = {'id': 'cours-al-kindi', 'title': 'Al-Kindī — le premier philosophe des Arabes', 'scholar_name': 'Meryem Sebti',
              'summary': "Vie, contexte et œuvre du « philosophe des Arabes », premier artisan de la falsafa à Bagdad."}
    out = {}
    for k in ('new_course', 'new_episodes'):
        out[k] = nt.course_email(course, k)[1]
    out['promotion'] = nt.render_email('Bienvenue dans Sijill', nt.text_to_html(
        "Exemple de newsletter rédigée depuis le menu Emails.\n\nUne ligne vide crée un nouveau paragraphe."),
        'Découvrir les formules', 'https://sijillproject.com/tarification')
    now = datetime.now(timezone.utc)
    out['renewal'] = nt.render_email("Votre abonnement sera bientôt renouvelé", nt.text_to_html(
        f"Bonjour {name},\n\nVotre abonnement annuel Sijill sera renouvelé automatiquement le {now.strftime('%d/%m/%Y')} "
        f"pour un montant de {84.0:.2f} €.\n\nAucune action n'est nécessaire si vous souhaitez continuer. Vous pouvez gérer votre abonnement depuis votre espace."),
        'Mon compte', 'https://sijillproject.com/mon-compte')
    out['payment_failed'] = nt.render_email("Échec du paiement de votre abonnement", nt.text_to_html(
        f"Bonjour {name},\n\nLe dernier prélèvement de votre abonnement Sijill n'a pas pu être effectué.\n\n"
        "Mettez à jour votre carte bancaire depuis votre espace pour conserver votre accès aux cours. "
        "Stripe retentera automatiquement le paiement dans les prochains jours."), 'Mettre à jour ma carte', 'https://sijillproject.com/mon-compte')
    calls = [('welcome', lambda: es.send_welcome_email('x', name)),
             ('subscription', lambda: es.send_subscription_confirmation('x', name, 'Founder · mensuel', 7.0, '05/01/2027')),
             ('password_reset', lambda: es.send_password_reset_email('x', name, 'https://sijillproject.com/reset-password?token=exemple')),
             ('trial_soon', lambda: es.send_trial_expiration_email('x', name, 3)),
             ('trial_over', lambda: es.send_trial_expiration_email('x', name, 0)),
             ('referral_signup', lambda: es.send_referral_signup_notification('x', name, 'Ibn Rushd')),
             ('referral_reward', lambda: es.send_referral_conversion_notification('x', name, 'Ibn Rushd', 1)),
             ('referee_welcome', lambda: es.send_referee_welcome_notification('x', name, 'Ibn Rushd', 1))]
    for k, fn in calls:
        cap.clear(); fn(); out[k] = (cap[0][0], cap[0][1])
    return out


if __name__ == '__main__':
    name = 'Loubna'
    old = old_samples(name)
    from utils import notifications
    new = {k: (sub, h) for k, _, sub, h in notifications.build_samples(name)}
    for k, (sub, h) in new.items():
        o = old[k]
        osub, oh = (o if isinstance(o, tuple) else (sub, o))
        ot, nt_ = text(oh), text(h)
        print(f"\n===== {k} | subject same: {osub == sub} | new size {len(h.encode())} B")
        if ot == nt_:
            print("  TEXT IDENTICAL")
            continue
        ow, nw = ot.split(' '), nt_.split(' ')
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ow, nw).get_opcodes():
            if tag != 'equal':
                print(f"  {tag}: OLD[{' '.join(ow[i1:i2])}] -> NEW[{' '.join(nw[j1:j2])}]")
