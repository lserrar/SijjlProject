import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { accountFetch, SITE_ORIGIN } from '../../api'
import { AccountCard, Feedback, fmtDate } from './AccountCard'

const PLAN_LABELS = {
  founder_monthly: 'Founder · mensuel (7 €/mois)', founder_yearly: 'Founder · annuel (84 €/an)',
  standard_monthly: 'Standard · mensuel', standard_yearly: 'Standard · annuel',
}
const STATUS_LABELS = { active: 'Actif', trialing: 'Essai', past_due: 'Paiement en retard', canceled: 'Résilié', incomplete: 'Paiement incomplet', unpaid: 'Impayé' }

export function SubscriptionSection() {
  const [sub, setSub] = useState(undefined)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  const [confirmCancel, setConfirmCancel] = useState(false)

  const load = () => accountFetch('/subscription/status').then(r => setSub(r.has_subscription ? r.subscription : null)).catch(() => setSub(null))
  useEffect(() => { load() }, [])

  async function openPortal() {
    setBusy(true); setMsg(null)
    try { window.location.href = (await accountFetch('/subscription/portal', 'POST', { return_url: `${SITE_ORIGIN}/mon-compte` })).url }
    catch (err) { setMsg({ ok: false, text: err.message }); setBusy(false) }
  }

  async function cancel() {
    setBusy(true); setMsg(null)
    try {
      await accountFetch('/subscription/cancel', 'POST')
      setMsg({ ok: true, text: "Résiliation enregistrée : votre accès reste ouvert jusqu'à la fin de la période en cours." })
      setConfirmCancel(false); await load()
    } catch (err) { setMsg({ ok: false, text: err.message }) } finally { setBusy(false) }
  }

  if (sub === undefined) return <AccountCard title="Mon abonnement" testid="account-subscription"><p className="account-muted">Chargement…</p></AccountCard>

  const isLive = sub && ['active', 'trialing', 'past_due'].includes(sub.status)
  if (!isLive) {
    return (
      <AccountCard title="Mon abonnement" testid="account-subscription">
        <p className="account-muted" data-testid="subscription-none">{sub ? `Abonnement ${STATUS_LABELS[sub.status] || sub.status}.` : "Vous n'avez pas encore d'abonnement."} Accédez à l'intégralité du catalogue : cours audio, bibliographies, glossaires et frises.</p>
        <Link to="/tarification" className="btn-accent" data-testid="subscription-subscribe">S'abonner</Link>
        {sub && <button className="btn-outline account-ml" onClick={openPortal} disabled={busy} data-testid="subscription-invoices">Mes factures</button>}
        <Feedback msg={msg} />
      </AccountCard>
    )
  }

  const yearly = sub.yearly_upfront || sub.interval === 'year'
  const paid = sub.paid_invoices_count || 0
  const required = sub.commitment_months || 12
  const commitmentMet = yearly || paid >= required

  return (
    <AccountCard title="Mon abonnement" testid="account-subscription">
      <dl className="account-dl">
        <dt>Formule</dt><dd data-testid="subscription-plan">{PLAN_LABELS[sub.plan_id] || sub.plan_id}</dd>
        <dt>Statut</dt><dd data-testid="subscription-status">{STATUS_LABELS[sub.status] || sub.status}{sub.cancel_at_period_end ? ' · résiliation programmée' : ''}</dd>
        <dt>{sub.cancel_at_period_end ? 'Accès jusqu\'au' : 'Prochaine échéance'}</dt><dd data-testid="subscription-period-end">{fmtDate(sub.current_period_end)}</dd>
        {!yearly && <><dt>Engagement</dt><dd data-testid="subscription-commitment">{Math.min(paid, required)} / {required} mois payés{sub.commitment_min_end ? ` · jusqu'au ${fmtDate(sub.commitment_min_end)}` : ''}</dd></>}
      </dl>
      <div className="account-actions">
        <button className="btn-outline" onClick={openPortal} disabled={busy} data-testid="subscription-invoices">Factures et carte bancaire</button>
        {!sub.cancel_at_period_end && commitmentMet && !confirmCancel && (
          <button className="account-link-danger" onClick={() => setConfirmCancel(true)} data-testid="subscription-cancel">Résilier</button>
        )}
      </div>
      {!sub.cancel_at_period_end && !commitmentMet && (
        <p className="account-muted" data-testid="subscription-cancel-locked">La résiliation sera possible une fois les {required} mois d'engagement réglés.</p>
      )}
      {confirmCancel && (
        <div className="account-confirm" data-testid="subscription-cancel-confirm">
          <p>Confirmer la résiliation ? Votre accès restera ouvert jusqu'au {fmtDate(sub.current_period_end)}.</p>
          <div className="account-actions">
            <button className="account-btn-danger" onClick={cancel} disabled={busy} data-testid="subscription-cancel-yes">Oui, résilier</button>
            <button className="btn-outline" onClick={() => setConfirmCancel(false)} data-testid="subscription-cancel-no">Annuler</button>
          </div>
        </div>
      )}
      <Feedback msg={msg} />
    </AccountCard>
  )
}
