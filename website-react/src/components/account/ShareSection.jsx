import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { accountFetch, SITE_ORIGIN } from '../../api'
import { AccountCard } from './AccountCard'

export function ShareSection() {
  const [ref, setRef] = useState(null)
  const [copied, setCopied] = useState(false)
  useEffect(() => { accountFetch('/user/referral').then(setRef).catch(() => setRef(null)) }, [])

  const link = ref?.referral_code ? `${SITE_ORIGIN}/inscription?ref=${ref.referral_code}` : ''
  async function copy() {
    await navigator.clipboard.writeText(link)
    setCopied(true); setTimeout(() => setCopied(false), 2000)
  }

  return (
    <AccountCard title="Parrainer ou offrir" testid="account-share">
      <div className="account-share-grid">
        <div>
          <h3 className="account-sub">Parrainer un proche</h3>
          <p className="account-muted">Votre filleul reçoit un mois offert à l'inscription, et vous gagnez un mois offert quand il s'abonne.</p>
          {ref?.referral_code && (
            <>
              <div className="account-code" data-testid="referral-code">{ref.referral_code}</div>
              <button className="btn-outline" onClick={copy} data-testid="referral-copy">{copied ? 'Lien copié ✓' : 'Copier mon lien de parrainage'}</button>
              <p className="account-muted account-small" data-testid="referral-stats">{ref.stats?.total_referrals || 0} filleul(s) · {ref.free_months_earned || 0} mois gagné(s)</p>
            </>
          )}
        </div>
        <div>
          <h3 className="account-sub">Offrir un abonnement</h3>
          <p className="account-muted">Offrez une carte cadeau Sijill : le destinataire l'active avec son code.</p>
          <Link to="/cadeau" className="btn-outline" data-testid="gift-offer">Offrir une carte cadeau</Link>
        </div>
      </div>
    </AccountCard>
  )
}
