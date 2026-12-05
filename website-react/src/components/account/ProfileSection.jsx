import { useState } from 'react'
import { useAuth } from '../../AuthContext'
import { accountFetch } from '../../api'
import { AccountCard, Feedback } from './AccountCard'

export function ProfileSection() {
  const { user, setUser } = useAuth()
  const [parts] = useState(() => (user.name || '').split(' '))
  const [first, setFirst] = useState(user.first_name ?? parts[0] ?? '')
  const [last, setLast] = useState(user.last_name ?? parts.slice(1).join(' '))
  const [email, setEmail] = useState(user.email || '')
  const [pwd, setPwd] = useState('')
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  const emailChanged = email.trim().toLowerCase() !== (user.email || '').toLowerCase()

  async function save(e) {
    e.preventDefault()
    setBusy(true); setMsg(null)
    try {
      const updated = await accountFetch('/user/profile', 'PUT', {
        first_name: first, last_name: last, ...(emailChanged ? { email, current_password: pwd } : {}),
      })
      setUser(updated); setPwd('')
      setMsg({ ok: true, text: 'Informations enregistrées.' })
    } catch (err) { setMsg({ ok: false, text: err.message }) } finally { setBusy(false) }
  }

  return (
    <AccountCard title="Mes informations" testid="account-profile">
      <form className="account-form" onSubmit={save}>
        <div className="account-row">
          <label>Prénom<input className="auth-input" value={first} onChange={e => setFirst(e.target.value)} required data-testid="profile-first-name" /></label>
          <label>Nom<input className="auth-input" value={last} onChange={e => setLast(e.target.value)} data-testid="profile-last-name" /></label>
        </div>
        <label>Email<input className="auth-input" type="email" value={email} onChange={e => setEmail(e.target.value)} required data-testid="profile-email" /></label>
        {emailChanged && (
          <label>Mot de passe actuel (pour changer d'email)
            <input className="auth-input" type="password" value={pwd} onChange={e => setPwd(e.target.value)} required autoComplete="current-password" data-testid="profile-current-password" />
          </label>
        )}
        <Feedback msg={msg} />
        <button className="btn-accent" disabled={busy} data-testid="profile-save">{busy ? 'Enregistrement…' : 'Enregistrer'}</button>
      </form>
    </AccountCard>
  )
}
