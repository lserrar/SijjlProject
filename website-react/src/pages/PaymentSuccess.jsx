import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { confirmSubscription } from '../api'

const APP_URL = 'https://app.sijillproject.com'
const PLAN_LABELS = {
  founder_monthly: 'Founder · mensuel', founder_yearly: 'Founder · annuel',
  standard_monthly: 'Standard · mensuel', standard_yearly: 'Standard · annuel',
}

export default function PaymentSuccess() {
  const [params] = useSearchParams()
  const sessionId = params.get('session_id')
  const [state, setState] = useState({ status: 'loading', data: null, error: null })

  useEffect(() => {
    document.title = 'Abonnement confirmé · Sijill'
    if (!sessionId) { setState({ status: 'error', error: 'Session de paiement manquante.' }); return }
    let mounted = true
    let attempts = 0
    async function poll() {
      try {
        const res = await confirmSubscription(sessionId)
        if (!mounted) return
        if (res?.active) setState({ status: 'active', data: res })
        else if (res?.session_status === 'open' || res?.session_status === 'expired') setState({ status: 'error', error: "Ce paiement n'a pas été finalisé. Aucun montant n'a été prélevé." })
        else if (attempts++ < 15) setTimeout(poll, 2000)
        else setState({ status: 'error', error: "Le paiement est en cours de validation par Stripe. Patientez quelques minutes puis rechargez la page." })
      } catch (e) {
        if (!mounted) return
        setState({ status: 'error', error: e?.message?.includes('401') ? 'Reconnectez-vous pour vérifier votre abonnement.' : "Impossible de vérifier l'abonnement pour le moment." })
      }
    }
    poll()
    return () => { mounted = false }
  }, [sessionId])

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', padding: '120px 24px 60px' }}>
      <div style={{ maxWidth: 580, margin: '0 auto', textAlign: 'center' }} data-testid="payment-success">
        {state.status === 'loading' && (
          <>
            <div style={{ fontSize: 11, letterSpacing: 3, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Vérification du paiement</div>
            <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 32, marginTop: 14 }} data-testid="payment-success-loading">Un instant…</h1>
          </>
        )}
        {state.status === 'active' && (
          <>
            <div style={{ width: 64, height: 64, margin: '0 auto', background: 'var(--brand-secondary)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 32, color: '#0d0c0a', marginBottom: 22 }}>✓</div>
            <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 32 }} data-testid="payment-success-title">Bienvenue dans Sijill !</h1>
            <p style={{ fontSize: 16, color: 'var(--text-muted)', lineHeight: 1.6, marginTop: 12 }} data-testid="payment-success-plan">
              Votre abonnement <strong style={{ color: 'var(--text)' }}>{PLAN_LABELS[state.data.plan_id] || state.data.plan_id}</strong> est actif.
              {state.data.current_period_end && <> Prochaine échéance : <strong style={{ color: 'var(--text)' }}>{new Date(state.data.current_period_end).toLocaleDateString('fr-FR')}</strong>.</>}
            </p>
            <p style={{ fontSize: 15, color: 'var(--text-muted)', marginTop: 24 }}>Où voulez-vous continuer ?</p>
            <div style={{ display: 'flex', gap: 14, justifyContent: 'center', flexWrap: 'wrap', marginTop: 14 }}>
              <a href={APP_URL} className="btn-accent" data-testid="payment-success-open-app">Écouter dans l'application</a>
              <Link to="/mon-compte" className="btn-outline" data-testid="payment-success-account">Rester sur le site</Link>
            </div>
            <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 16 }}>Les cours audio s'écoutent dans l'application ; votre compte, vos factures et le catalogue restent accessibles sur le site.</p>
            <div><Link to="/catalogue" style={{ display: 'inline-block', marginTop: 18, color: 'var(--brand-secondary)', fontSize: 11, letterSpacing: 2.5, textTransform: 'uppercase' }} data-testid="payment-success-catalogue">Voir le catalogue</Link></div>
          </>
        )}
        {state.status === 'error' && (
          <>
            <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 28 }} data-testid="payment-success-pending">Confirmation en attente</h1>
            <p style={{ color: 'var(--text-muted)', marginTop: 10 }}>{state.error}</p>
            <Link to="/tarification" style={{ display: 'inline-block', marginTop: 20, color: 'var(--brand-secondary)' }}>← Retour aux formules</Link>
          </>
        )}
      </div>
    </div>
  )
}
