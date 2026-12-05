export function AccountCard({ title, testid, children }) {
  return (
    <section className="account-card" data-testid={testid}>
      <h2 className="account-card-title">{title}</h2>
      {children}
    </section>
  )
}

export function Feedback({ msg }) {
  if (!msg) return null
  return <div className={`account-feedback ${msg.ok ? 'ok' : 'err'}`} data-testid="account-feedback">{msg.text}</div>
}

export const fmtDate = (d) => (d ? new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }) : '—')
