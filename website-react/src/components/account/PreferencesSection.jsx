import { useEffect, useState } from 'react'
import { accountFetch } from '../../api'
import { AccountCard, Feedback } from './AccountCard'

const PREFS = [
  ['new_courses', 'Nouveaux cours'],
  ['new_episodes', 'Nouveaux épisodes'],
  ['weekly_digest', 'Récapitulatif hebdomadaire'],
  ['subscription_reminder', 'Rappels liés à mon abonnement'],
  ['promotions', 'Offres et actualités Sijill'],
]

export function PreferencesSection() {
  const [prefs, setPrefs] = useState(null)
  const [msg, setMsg] = useState(null)
  useEffect(() => { accountFetch('/user/notifications/preferences').then(setPrefs).catch(() => setPrefs(null)) }, [])

  async function toggle(key) {
    const next = { ...prefs, [key]: !prefs[key] }
    setPrefs(next); setMsg(null)
    try { await accountFetch('/user/notifications/preferences', 'PUT', next); setMsg({ ok: true, text: 'Préférences enregistrées.' }) }
    catch (err) { setPrefs(prefs); setMsg({ ok: false, text: err.message }) }
  }

  return (
    <AccountCard title="Préférences d'emails" testid="account-preferences">
      {!prefs ? <p className="account-muted">Chargement…</p> : (
        <ul className="account-prefs">
          {PREFS.map(([key, label]) => (
            <li key={key}>
              <label className="account-toggle">
                <input type="checkbox" checked={!!prefs[key]} onChange={() => toggle(key)} data-testid={`pref-${key}`} />
                <span>{label}</span>
              </label>
            </li>
          ))}
        </ul>
      )}
      <Feedback msg={msg} />
    </AccountCard>
  )
}
