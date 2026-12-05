const API_BASE = window.location.origin + '/api';

// Public site root (prod build uses base "/", preview uses "/api/site") — used for Stripe return URLs.
export const SITE_ORIGIN = window.location.origin + (import.meta.env.VITE_BASE_PATH || '/api/site').replace(/\/$/, '');

export async function confirmSubscription(sessionId) {
  return apiFetch(`/subscription/confirm?session_id=${encodeURIComponent(sessionId)}`);
}

export async function apiFetch(path, options = {}) {
  const token = localStorage.getItem('sijill_token');
  const headers = { ...options.headers };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (options.body && typeof options.body === 'string') {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

function formatApiErrorDetail(detail) {
  if (detail == null) return 'Une erreur est survenue. Réessayez.';
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(e => (e && typeof e.msg === 'string' ? e.msg : JSON.stringify(e))).join(' ');
  if (typeof detail.message === 'string') return detail.message;
  if (typeof detail.msg === 'string') return detail.msg;
  return String(detail);
}

// Like apiFetch but surfaces the backend's French error message.
export async function accountFetch(path, method = 'GET', body) {
  const token = localStorage.getItem('sijill_token');
  const headers = { Authorization: `Bearer ${token}` };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const res = await fetch(`${API_BASE}${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(formatApiErrorDetail(data.detail));
  return data;
}

export async function getCursus() {
  return apiFetch('/cursus');
}

export async function getCourses(cursusId) {
  return apiFetch(`/courses?cursus_id=${cursusId}`);
}

export async function getAllCourses() {
  return apiFetch('/courses');
}

export async function getCatalogue() {
  return apiFetch('/catalogue');
}

export async function getCourseDetail(courseId) {
  return apiFetch(`/courses/${courseId}`);
}

export async function getModules(courseId) {
  return apiFetch(`/modules?course_id=${courseId}`);
}

export async function getCoursePlaylist(courseId) {
  return apiFetch(`/courses/${courseId}/playlist`);
}

export async function getAudios(courseId) {
  return apiFetch(`/audios?course_id=${courseId}`);
}

export async function getAudioDetail(audioId) {
  return apiFetch(`/audios/${audioId}`);
}

export async function getAudioStreamUrl(audioId) {
  return apiFetch(`/audios/${audioId}/stream-url`);
}

export async function getAudioTranscript(audioId) {
  return apiFetch(`/audios/${audioId}/transcript`);
}

export async function getContextResources(cursusId) {
  return apiFetch(`/resources/context/cursus/${cursusId}`);
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || 'Identifiants incorrects');
  }
  return res.json();
}

export async function register(name, email, password, referral_code) {
  const res = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password, ...(referral_code ? { referral_code } : {}) }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "Erreur lors de l'inscription");
  }
  return res.json();
}

export async function forgotPassword(email) {
  const res = await fetch(`${API_BASE}/auth/forgot-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "Erreur lors de l'envoi de l'email");
  }
  return res.json();
}

export async function validateResetToken(token) {
  const res = await fetch(`${API_BASE}/auth/reset-password/validate?token=${encodeURIComponent(token)}`);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || 'Lien invalide ou expiré');
  }
  return res.json();
}

export async function resetPassword(token, new_password) {
  const res = await fetch(`${API_BASE}/auth/reset-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token, new_password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || 'Erreur lors de la réinitialisation');
  }
  return res.json();
}

export async function getBibliographies(courseId) {
  return apiFetch(`/bibliographies${courseId ? `?course_id=${courseId}` : ''}`);
}

export async function getCourseResources(courseId) {
  return apiFetch(`/courses/${courseId}/resources`);
}

export async function getResourceAccessUrl(courseId, r2_key) {
  return apiFetch(`/courses/${courseId}/resource-access-url`, {
    method: 'POST',
    body: JSON.stringify({ r2_key }),
  });
}

export async function getEpisodeAudioAccessUrl(audioId) {
  return apiFetch(`/audios/${audioId}/audio-access-url`);
}

export async function getCourseResourceArticle(courseId, r2_key) {
  return apiFetch(`/courses/${courseId}/resource-article?r2_key=${encodeURIComponent(r2_key)}`);
}

export async function downloadCourseResourcePdf(courseId, r2_key) {
  const token = localStorage.getItem('sijill_token');
  const res = await fetch(
    `${API_BASE}/courses/${courseId}/resource-pdf?r2_key=${encodeURIComponent(r2_key)}`,
    { headers: token ? { Authorization: `Bearer ${token}` } : {} }
  );
  if (!res.ok) throw new Error(`pdf_${res.status}`);
  const cd = res.headers.get('content-disposition') || '';
  const m = cd.match(/filename="?([^"]+)"?/i);
  const filename = (m && m[1]) || 'document.pdf';
  const blob = await res.blob();
  return { blob, filename };
}

export async function getTimelineHtml(cursusLetter) {
  const res = await fetch(`${API_BASE}/timeline/${cursusLetter}`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('sijill_token') || ''}` },
  });
  return res.text();
}

export async function getResourceContent(resourceId) {
  return apiFetch(`/resources/context/${resourceId}`);
}

export async function getMe() {
  return apiFetch('/auth/me');
}

export async function preregister(prenom, email) {
  const res = await fetch(`${API_BASE}/preregistration`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prenom, email }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "Erreur lors de la pré-inscription");
  }
  return res.json();
}

export async function getPreregistrationCount() {
  return apiFetch('/preregistration/count');
}

export async function getAdminPreregistrations() {
  return apiFetch('/admin/preregistrations');
}

export async function getAdminStats() {
  return apiFetch('/admin/stats');
}

// ────────── GIFT CARDS ──────────
export async function purchaseGiftCard(payload) {
  return apiFetch('/gift-cards/purchase', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function finalizeGiftCardBySession(session_id) {
  return apiFetch(`/gift-cards/by-session/${encodeURIComponent(session_id)}`);
}

export async function lookupGiftCard(code) {
  return apiFetch(`/gift-cards/lookup/${encodeURIComponent(code)}`);
}

export async function redeemGiftCard(code) {
  return apiFetch('/gift-cards/redeem', {
    method: 'POST',
    body: JSON.stringify({ code }),
  });
}

