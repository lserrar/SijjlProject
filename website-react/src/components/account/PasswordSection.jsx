import { useState } from 'react'
import { accountFetch } from '../../api'
import { AccountCard, Feedback } from './AccountCard'

export function PasswordSection() {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  async function save(e) {
    e.preventDefault()
    if (next !== confirm) { setMsg({ ok: false, text: 'Les deux mots de passe ne correspondent pas.' }); return }
    setBusy(true); setMsg(null)
    try {
      await accountFetch('/auth/change-password', 'POST', { current_password: current, new_password: next })
      setCurrent(''); setNext(''); setConfirm('')
      setMsg({ ok: true, text: 'Mot de passe modifié.' })
    } catch (err) { setMsg({ ok: false, text: err.message }) } finally { setBusy(false) }
  }

  return (
    <AccountCard title="Mot de passe" testid="account-password">
      <form className="account-form" onSubmit={save}>
        <label>Mot de passe actuel<input className="auth-input" type="password" value={current} onChange={e => setCurrent(e.target.value)} required autoComplete="current-password" data-testid="password-current" /></label>
        <div className="account-row">
          <label>Nouveau mot de passe<input className="auth-input" type="password" value={next} onChange={e => setNext(e.target.value)} required minLength={8} autoComplete="new-password" data-testid="password-new" /></label>
          <label>Confirmer<input className="auth-input" type="password" value={confirm} onChange={e => setConfirm(e.target.value)} required minLength={8} autoComplete="new-password" data-testid="password-confirm" /></label>
        </div>
        <Feedback msg={msg} />
        <button className="btn-accent" disabled={busy} data-testid="password-save">{busy ? 'Modification…' : 'Changer le mot de passe'}</button>
      </form>
    </AccountCard>
  )
}
