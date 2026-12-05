import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../AuthContext'
import { accountFetch } from '../../api'
import { AccountCard, Feedback } from './AccountCard'

export function DangerSection() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [confirm, setConfirm] = useState('')
  const [open, setOpen] = useState(false)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  async function remove() {
    setBusy(true); setMsg(null)
    try {
      await accountFetch('/user/delete-account', 'DELETE')
      logout(); navigate('/')
    } catch (err) { setMsg({ ok: false, text: err.message }); setBusy(false) }
  }

  return (
    <AccountCard title="Supprimer mon compte" testid="account-danger">
      <p className="account-muted">La suppression est définitive : votre progression, vos favoris et votre historique seront effacés.</p>
      {!open ? (
        <button className="account-link-danger" onClick={() => setOpen(true)} data-testid="delete-account-open">Supprimer mon compte</button>
      ) : (
        <div className="account-confirm">
          <p>Tapez <strong>SUPPRIMER</strong> pour confirmer.</p>
          <input className="auth-input" value={confirm} onChange={e => setConfirm(e.target.value)} data-testid="delete-account-input" />
          <div className="account-actions">
            <button className="account-btn-danger" disabled={confirm !== 'SUPPRIMER' || busy} onClick={remove} data-testid="delete-account-confirm">Supprimer définitivement</button>
            <button className="btn-outline" onClick={() => { setOpen(false); setConfirm('') }} data-testid="delete-account-cancel">Annuler</button>
          </div>
        </div>
      )}
      <Feedback msg={msg} />
    </AccountCard>
  )
}
