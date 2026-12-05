import { useEffect } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../AuthContext'
import { ProfileSection } from '../components/account/ProfileSection'
import { PasswordSection } from '../components/account/PasswordSection'
import { SubscriptionSection } from '../components/account/SubscriptionSection'
import { ShareSection } from '../components/account/ShareSection'
import { PreferencesSection } from '../components/account/PreferencesSection'
import { DangerSection } from '../components/account/DangerSection'
import { ProgressSection } from '../components/account/ProgressSection'

export default function MyAccount() {
  const { user, loading } = useAuth()
  useEffect(() => { document.title = 'Mon compte · Sijill' }, [])

  if (loading) return <div className="account-page" data-testid="account-loading" />
  if (!user) return <Navigate to="/connexion?next=/mon-compte" replace />

  return (
    <div className="account-page" data-testid="account-page">
      <div className="account-inner">
        <div className="account-eyebrow">Espace personnel</div>
        <h1 className="account-title">Mon compte</h1>
        <p className="account-intro">{user.email}</p>
        <SubscriptionSection />
        <ProgressSection />
        <ProfileSection />
        <PasswordSection />
        <ShareSection />
        <PreferencesSection />
        <DangerSection />
      </div>
    </div>
  )
}
