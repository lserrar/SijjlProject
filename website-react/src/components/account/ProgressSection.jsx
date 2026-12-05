import { useEffect, useState } from 'react'
import { accountFetch } from '../../api'
import { AccountCard, fmtDate } from './AccountCard'

const APP_URL = 'https://app.sijillproject.com'

export function ProgressSection() {
  const [data, setData] = useState(null)
  useEffect(() => { accountFetch('/user/progress/summary').then(setData).catch(() => setData({ courses: [], recent: [] })) }, [])

  return (
    <AccountCard title="Ma progression" testid="account-progress">
      {!data ? <p className="account-muted">Chargement…</p> : !data.courses.length && !data.recent.length ? (
        <>
          <p className="account-muted" data-testid="progress-empty">Vous n'avez pas encore commencé de cours. Votre progression apparaîtra ici dès votre première écoute dans l'application.</p>
          <a href={APP_URL} className="btn-outline" target="_blank" rel="noopener noreferrer" data-testid="progress-open-app">Ouvrir l'App</a>
        </>
      ) : (
        <>
          {data.courses.length > 0 && <h3 className="account-sub">Cours en cours</h3>}
          <ul className="account-progress-list">
            {data.courses.map(c => {
              const pct = c.total ? Math.round((c.completed / c.total) * 100) : 0
              return (
                <li key={c.course_id} data-testid={`progress-course-${c.course_id}`}>
                  <div className="account-progress-head">
                    <div>
                      <div className="account-progress-title">{c.title}</div>
                      <div className="account-muted account-small">{c.scholar_name} · {c.completed}/{c.total || '?'} épisodes terminés · {fmtDate(c.last_activity)}</div>
                    </div>
                    <a href={`${APP_URL}/course/${c.course_id}`} className="btn-outline" target="_blank" rel="noopener noreferrer" data-testid={`progress-resume-${c.course_id}`}>Reprendre</a>
                  </div>
                  <div className="account-bar"><span style={{ width: `${pct}%` }} /></div>
                </li>
              )
            })}
          </ul>
          {data.recent.length > 0 && (
            <>
              <h3 className="account-sub" style={{ marginTop: 24 }}>Derniers épisodes écoutés</h3>
              <ul className="account-recent" data-testid="progress-recent">
                {data.recent.map(r => (
                  <li key={r.audio_id}>
                    <span>{r.episode_number ? `${String(r.episode_number).padStart(2, '0')} · ` : ''}{r.title}</span>
                    <span className="account-muted account-small">{r.course_title} · {r.completed ? 'terminé' : `${Math.round(r.progress * 100)} %`}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </AccountCard>
  )
}
