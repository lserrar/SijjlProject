import { useEffect } from 'react'
import { Link } from 'react-router-dom'

export default function PaymentCancel() {
  useEffect(() => { document.title = 'Paiement annulé · Sijill' }, [])
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', padding: '120px 24px 60px' }}>
      <div style={{ maxWidth: 580, margin: '0 auto', textAlign: 'center' }} data-testid="payment-cancel">
        <div style={{ fontSize: 11, letterSpacing: 3, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Paiement annulé</div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 32, marginTop: 14 }}>Aucun montant n'a été prélevé</h1>
        <p style={{ fontSize: 16, color: 'var(--text-muted)', lineHeight: 1.6, marginTop: 12 }}>
          Vous pouvez reprendre votre abonnement quand vous le souhaitez.
        </p>
        <Link to="/tarification" className="btn-accent" style={{ display: 'inline-block', marginTop: 28 }} data-testid="payment-cancel-back">Revoir les formules</Link>
      </div>
    </div>
  )
}
