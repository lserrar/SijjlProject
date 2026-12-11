# Sijill Project — PRD

> Dernière mise à jour : **décembre 2026** — SEO Vague 2 + correctifs prod : og-default.png (PNG 1200×630), /cursus = 7 cursus, bloc #sijill-seo aligné sur les H1/H2 visibles React, slugs blog recoupés au mot entier (v15o, anciens slugs conservés dans `legacy_slugs` → 301), toutes les /blog/mondeen-N en 301 (GET+HEAD), API /api/blog/{id|slug|legacy}, balises SSR `data-seo-ssr` retirées par React au montage (pas de doublons), #sijill-seo retiré après hydratation. Tests : iteration_38.json 104/104.

## Paiement & emails (déc. 2026)
- SMTP SendPulse : login 535 « Authentication failed » → emails (reset mot de passe, bienvenue…) non envoyés. En attente du nouveau mot de passe SMTP (carte secrets + .env du VPS). L'échec est maintenant loggé en ERROR.
- Stripe : pages /payment/success (vérifie via GET /api/subscription/confirm, synchro directe Stripe sans attendre le webhook) et /payment/cancel ; origin_url = SITE_ORIGIN (prod "/" vs preview "/api/site") pour abonnements et cartes cadeaux ; Login respecte ?next=.
- Compatibilité API Stripe 2025-03-31+ : période lue sur items.data[0], id d'abonnement de facture via parent.subscription_details, fin de période = ligne de facture (pas invoice.period_end). Tests iteration_39.
- Attention : le preview utilise la clé Stripe LIVE (vrais paiements).

## Espace « Mon compte » (déc. 2026) — /mon-compte
- Sections : abonnement (formule, statut, échéance, engagement x/12, résiliation selon engagement, portail Stripe factures/carte), infos (prénom, nom, email — mot de passe requis pour changer d'email), mot de passe, parrainage (lien /inscription?ref=CODE) + carte cadeau, préférences d'emails, suppression du compte (bloquée si abonnement en cours).
- Endpoints : PUT /api/user/profile, POST /api/auth/change-password, POST /api/subscription/portal. Emails : recherche insensible à la casse (email_ci) au register/login/profil, stockés en minuscules.
- Prérequis prod : activer le portail client dans Stripe (Paramètres → Facturation → Portail client → Enregistrer). Tests iteration_40.

## Statuts de cours & emails (déc. 2026)
- Admin → Catalogue (tree) : statut Brouillon (is_active=False) / En préparation (coming_soon=True) / Finalisé ; `status_locked` empêche la migration v15e d'écraser le statut. Au passage en Finalisé, proposition d'annonce email ; bouton 📣 (nouveau cours / nouveaux épisodes).
- Admin → Emails : campagnes « Offres et actualités » (test vers soi, envoi, historique, audience). utils/notifications.py (envoi en tâche de fond, 0,3 s entre emails).
- Rappels automatiques : invoice.upcoming (annuel uniquement, si préférence) et invoice.payment_failed (toujours, 1 fois par facture).
- Préférences : new_courses, new_episodes, subscription_reminder, promotions (weekly_digest retiré du site).
- Mon compte : section « Ma progression » (GET /api/user/progress/summary). Header : « S'inscrire » vert remplace « Pré-inscription ». Tests iteration_42.

## Cohérence lancement (déc. 2026)
- Catalogue : « Lancement — 14 décembre 2026 », total = nb de cours distincts (= stat accueil, dynamique). drop_past_date_label masque les dates de disponibilité passées (/catalogue, /courses, /courses/{id}) ; v15p retire aussi « (mois 2026) » passés des descriptions.
- Orthographes canoniques (code + migration v15p à chaque démarrage) : Cédric Molino-Machetto, Yannis Mahil, Grégory Vandamme, Meyssa Ben Saâd, Ibn Khaldūn (bibliographies non modifiées). Tests iteration_43/44.

## Correctif abonnés (déc. 2026)
- Bug : après abonnement Stripe, /intervenants vide et « Cours introuvable » (HTTP 500 : comparaison datetime naïve Mongo vs aware). Corrigé via as_aware_dt() dans check_user_access, require_subscriber et toutes les comparaisons d'expiration. Tests iteration_45 + scan 245 routes GET sans 5xx (backend/tests/scan_subscriber_5xx.py).
- v15p désormais ONE-SHOT (runtime_flags.migration_v15p_applied) : l'admin reste seul maître des noms/textes.

## Admin maître des cours (déc. 2026)
- admin_update_fields : available_date / scholar_id / youtube_url / thumbnail / published_at effaçables (null ou "") sur cours, modules, épisodes. Choisir un professeur met aussi à jour scholar_name (« A · B »).
- Migrations de démarrage (v4 step 4, v9, v15e + obsolètes) ignorent les cours seed_locked/status_locked (= modifiés dans l'admin).
- Modale arborescence : cases « Afficher dans la page Catalogue » (is_launch_catalog) et « Intervenant à recruter » ; résumé/description effaçables. Tests iteration_46/47.

## Emails à la charte du site (déc. 2026)
- utils/email_service.py : helpers em_* (titre Cinzel, texte EB Garamond 18px, bouton vert carré, listes « — », sections à filets #222), get_base_template (fond #0A0A0A, carte 600px bordure #222, logo PNG https://sijillproject.com/api/site/email/logo-sijill.png copié dans website-react/public/email/, meta color-scheme dark, @media 620px). Textes inchangés.
- Admin → Emails → « Modèles d'emails » : aperçu des 13 modèles + « Envoyer un test de chaque modèle » (GET /api/admin/emails/templates, /templates/{key}, POST /templates/test-all ; capture via contextvar CAPTURE dans send_email). Tests iteration_48.

## Problème original
Plateforme e-learning d'études islamiques "Sijill Project" avec :
- **Site principal** : `sijillproject.com` (React/Vite)
- **Web App** : `app.sijillproject.com` (React Native Expo for Web)
- **Backend** : FastAPI + MongoDB
- **Hiérarchie de contenu** : Cursus → Cours → Modules → Audios

## Stratégie actuelle
- **Web-app-first** : Pause du développement natif mobile, focus sur la PWA
- **Reader App** : L'app mobile/web est en lecture seule (pas de paiement/inscription)
- **Déploiement** : Docker Compose sur VPS Hostinger avec Nginx + SSL Let's Encrypt

## Architecture technique

### Stack
- **Backend** : FastAPI (Python), MongoDB (Motor async), Cloudflare R2 (audio/images)
- **Frontend Website** : React/Vite
- **Frontend Web App** : Expo for Web (React Native)
- **Déploiement** : Docker multi-stage, Docker Compose, Nginx, Let's Encrypt

### Architecture Docker (mise à jour Fév 2026)
```
Dockerfile          → Backend + Website React (2 stages)
nginx/Dockerfile    → Webapp Expo (2 stages: build + nginx)
docker-compose.yml  → mongodb, backend, nginx (custom build), certbot
```

### Nginx routing
- `sijillproject.com` → proxy vers backend (site React via StaticFiles)
- `app.sijillproject.com` → fichiers servis directement par nginx (try_files)
- `/api/*` → proxy vers backend FastAPI

### Intégrations 3rd party
- Cloudflare R2 (stockage audio/images)
- Stripe (paiements sur le site web)
- Let's Encrypt (SSL)
- Docker/Docker Hub

## Ce qui fonctionne
- ✅ **SEO Vague 2 — JSON-LD avancé + slugs blog + og-image dynamique** (2 déc 2026) :
  - Migration `v15n` : 50 articles blog ont reçu un slug descriptif (`sijill-times-{N}-{premiers-mots-du-titre}`). Les routes legacy `mondeen-N` renvoient désormais un 301 permanent vers le nouveau slug.
  - JSON-LD par route : home → `Organization` + `WebSite` ; `/cursus` et `/catalogue` → `ItemList` ; `/cours/:id` → `Course` complet (name, description, provider, instructor, image, isAccessibleForFree) + `BreadcrumbList` ; `/blog/:slug` → `Article` (headline, description, datePublished, dateModified, author, publisher, image) + `BreadcrumbList`.
  - Endpoint `/api/og-image?title=...&subtitle=...` : PNG 1200×630, fond crème parchemin, bandes olive, wordmark Sijill, titre auto-wrappé avec taille adaptative (72px → 36px selon longueur), cache in-process limité à 200 entrées. Les URLs d'image sont URL-encodées.
  - `/sitemap.xml` utilise automatiquement les nouveaux slugs.
  - Testing_agent iter37 : 29/33 PASS sur Vague 1, Vague 2 vérifiée via curl (6/6 contrôles).

- ✅ **SEO Vague 1 — SSR léger par route** (2 déc 2026) :
  - `backend/server.py` : nouveau registre `PUBLIC_PAGE_SEO` (10 routes statiques) + `_apply_seo_patch()` qui réécrit `<title>`/`<meta description>`/`<link rel=canonical>`/OG/Twitter et injecte un `<section id="sijill-seo">` (H1 + H2 + narratif + vrais `<a href>` internes) juste avant `<div id="root">`, caché visuellement (`position:absolute;left:-10000px;`).
  - Routes dynamiques `/cours/:id`, `/blog/:slug`, `/intervenant/:id` (singulier — aligné avec React Router) utilisent les données Mongo.
  - 404 réel sur URLs inconnues avec `<meta name="robots" content="noindex, nofollow">`.
  - Sitemap dynamique : static pages + cours actifs + articles blog + intervenants, `<lastmod>` réel, sans `<priority>` ni `<changefreq>`.
  - `robots.txt` : `Disallow /connexion`, `/inscription`, `/api/` + `Sitemap: https://sijillproject.com/sitemap.xml`.
  - Routes privées (connexion, inscription, cadeau, cadeau/confirmation, cadeau/recu, mot-de-passe-oublie, reinitialiser-mot-de-passe, admin, ressource) retournent le SPA brut (200) sans bloc SEO.
  - Redirect 301 legacy `/blog/{id}` → `/blog/{slug}` avec cache in-process 5 min (actif si l'article a un `slug` distinct de `id`).
  - **Vérifications curl** : 7/7 critères user PASS. Testing_agent 29/33 (4 bordures sémantiques).
  - **Vague 2** (prochaine session) : JSON-LD avancé Course/Article/Organization/WebSite, génération slugs descriptifs pour les articles, endpoint `/api/og-image` auto-générant PNG 1200×630 avec Pillow.

- ✅ **Cours Ibn Khaldūn (Cédric Molino) synchronisé R2** (22 juin 2026) :
  - `cours-falsafa-inclassables` : v14 seed corrigé, `r2_prefix` désormais `cursus-a-falsafa/inclassables/ibn-khaldun-philosophie/` (au lieu de l'ancien dossier fantôme `07-inclassables/`).
  - Migration `v15l` étendue : écrit `file_key`, `r2_audio_key`, `r2_key` en parallèle + flip `is_placeholder=False`. Condition `$or` élargie pour ré-appliquer sur des docs déjà partiellement liés.
  - Endpoints `/audios/{id}/stream-url` et `/audios/{id}/stream` : fallback en cascade `file_key || r2_audio_key || r2_key` pour tolérer les 3 noms de champs historiques.
  - `list_course_resources` : appelle désormais `_extract_biblio_title()` aussi sur les biblios **DB-enregistrées** (cours + épisodes), pas seulement sur les biblios auto-détectées.
  - **Vérifié testing_agent iter36 → 9/9 tests PASS (100%)** : streaming 206 Partial Content `audio/mp4` sur les 2 épisodes, biblio dynamique « Bibliographie cours sur Ibn Khaldûn », régression al-kindi verte.

- ✅ **Titres dynamiques des bibliographies extraits du DOCX** (13 juin 2026) :
  - L'auteur des biblios utilise un template Word : L1 = "Bibliographie sélective" (eyebrow boilerplate), L2 = vrai titre en gras (ex. "Al-Fārābī — Vie, contexte et corpus", "Les grands philosophes"), L3+ = sous-titres / entrées.
  - `_extract_biblio_title()` (`backend/server.py` ~ligne 6906) parse le DOCX, ignore la ligne eyebrow, retourne L2. Caché par `(r2_key, last_modified)`.
  - Wired dans `_autodetect_meta()` (devenu `async`) — utilisé par les endpoints `/courses/{id}/resource-article`, `/courses/{id}/resource-access-url`, `/courses/{id}/resource-pdf`. Tous les call sites mis à jour avec `await`.
  - Wired dans `_autodetect_course_assets()` pour les biblios cours-folder ET module-folder. Fallback automatique au filename label (`_biblio_label`) si l'extraction échoue ou si le fichier est un PDF.
  - **Vérification cur-l** : `/api/courses/cours-al-kindi/resources` retourne désormais 5 biblios d'épisodes avec leurs vrais titres + 1 biblio module "Les grands philosophes" ; `/api/courses/cours-al-kindi/resource-article?r2_key=...bibliographie_alkindi_ep01.docx` → `title="Al-Kindī — Vie, contexte et œuvre"`.
  - Tests : 5/5 PASS dans `test_module_bibliographies.py` (clé R2 alignée sur le nom actuel `bibliographie-falsafa.docx`).

- ✅ **Préservation italique/gras Word + style bibliographie académique** (21 mai 2026) :
  - `_docx_to_text` (`backend/server.py` ~ligne 7342) inspecte désormais chaque `run` du paragraphe et encadre les portions en **gras** / *italique* avec des marqueurs Unicode rares (`\u2999B\u2999…\u2999/B\u2999` et `\u2999I\u2999…\u2999/I\u2999`). Les marqueurs adjacents (`</B><B>`) générés par Word lors d'un split de run sont automatiquement collapsés. Les titres (Heading 1/2/3) restent débarrassés des marqueurs car déjà stylés par leur propre typographie côté frontend/PDF.
  - **Frontend** (`CourseResourceArticle.jsx`) :
    - Nouveau composant `RichText` qui tokenise les marqueurs et émet `<strong>` / `<em>` (pas de `dangerouslySetInnerHTML`).
    - Nouveau composant `BiblioParagraph` : citations en **hanging indent** (style académique : ligne 1 alignée à gauche, lignes suivantes indentées de 28 px), et les paragraphes 100 % gras (titres de section "fakés" par l'auteur en gras au lieu de Heading 2) sont promus visuellement en sous-titres `<h3>` avec filet inférieur.
    - Nouvelles classes CSS `cra-biblio`, `cra-biblio-entry`, `cra-biblio-h3` dans `index.css`.
  - **PDF protégé** (`_build_protected_pdf`) : helpers `_rich()` et `_plain()` traduisent les marqueurs en tags ReportLab `<b>` / `<i>`. Style `s_biblio` avec `firstLineIndent=-18 / leftIndent=18` pour reproduire le hanging indent côté PDF.
  - Tests : ajout de `test_article_preserves_docx_bold_italic_markers` (5/5 tests passants).

- ✅ **Bibliographies au niveau module** (21 mai 2026) :
  - Auto-détection R2 : un fichier `bibliographie_*.docx` ou `bibliographie_*.pdf` posé dans le **dossier parent** du `r2_prefix` d'un cours (ex. `cursus-a-falsafa/02-falsafa/bibliographie_falsafa.docx` pour `cours-al-kindi` dont le préfixe est `cursus-a-falsafa/02-falsafa/al-kindi/`) apparaît automatiquement dans l'onglet Ressources de **tous les cours du module**, sans duplication.
  - Backend : helper `_autodetect_meta()` ajouté à `server.py` (lignes ~7037) — produit `{r2_key, mime, type:'bibliographie', label:'Bibliographie — Falsafa'}` pour les fichiers non enregistrés en DB. Les endpoints `/api/courses/{id}/resource-article` et `/api/courses/{id}/resource-access-url` utilisent ce helper → label propre et `type` correct au lieu du nom de fichier brut.
  - Garde-fou sécurité : seuls les fichiers parent-prefix qui matchent `bibliographie_*` sont acceptés ; tout autre fichier au même niveau (ex. scripts d'un cours frère) renvoie 404.
  - Frontend (`website-react/src/pages/CourseDetail.jsx` → `ResourceList`) : nouveau bloc "Ressources partagées du module" (data-testid `module-resources-group`) affiché avant les ressources du cours.
  - Tests : `backend/tests/test_module_bibliographies.py` — 4 tests passants (listing, article rendering, signed URL, sibling leak rejection).


  - **Module dédié** `backend/utils/stripe_subscriptions.py` (~520 lignes) : provisioning, checkout, webhook handlers, cancel policy.
  - **Auto-provisioning au boot** (`provision_catalog`) : crée idempotemment 2 Products Stripe (`sijill_founder`, `sijill_standard`) + 4 Prices via `lookup_key` (`sijill_founder_monthly_v1`, `sijill_founder_yearly_v1`, `sijill_standard_monthly_v1`, `sijill_standard_yearly_v1`). Plans cachés dans `db.plans` avec `stripe_price_id`. **Validé LIVE mode** : produits + prix créés dans le compte Stripe de production au premier boot, retrouvés (pas recréés) aux suivants.
  - **Nouveau endpoint** `POST /api/subscription/checkout` : `mode=subscription` + `client_reference_id` + `subscription_data.metadata` (user_id, plan_id, commitment_months=12). Crée/réutilise un `stripe.Customer` (cache dans `users.stripe_customer_id`). Renvoie URL `cs_live_*` valide.
  - **Webhook signé** `POST /api/stripe/webhook` : vérif signature via `stripe.Webhook.construct_event` + `STRIPE_WEBHOOK_SECRET`. Dispatch sur `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.created/updated/deleted`. Idempotent : `upsert` sur `stripe_subscription_id`, `$inc` du `paid_invoices_count` à chaque `invoice.paid`.
  - **Cancel strict** `POST /api/subscription/cancel` : refuse HTTP 400 (`commitment_not_met`) si `paid_invoices_count < commitment_months` ET plan mensuel. Plans annuels (paiement unique upfront) exemptés. Si OK → `stripe.Subscription.modify(cancel_at_period_end=True)`.
  - **Status endpoint** `GET /api/subscription/status` : retourne l'état complet (paid_invoices_count, commitment_min_end, current_period_end…) pour affichage UI.
  - **Frontend** `Tarification.jsx` : toggle Mensuel / Annuel (data-testid `billing-toggle-monthly` / `billing-toggle-yearly`). Prix dynamiques : Standard 12€/mois ou 120€/an, Fondateur 7€/mois ou 84€/an, engagement 12 mois affiché clairement. Appelle `/subscription/checkout` (Phase B) au lieu de `/checkout/create` (legacy).
  - **Architecture carte cadeau rendue générique** : `/api/gift-cards/purchase` cherche d'abord dans `GIFT_PLAN_PRICES` (back-compat), puis fallback sur `db.plans` → tout plan créé via admin ou migration devient automatiquement giftable sans toucher au code.
  - **Coexistence** : le legacy `/api/checkout/create` + `/api/webhook/stripe` (mode=payment one-shot via `emergentintegrations`) reste actif pour les cartes cadeaux ; le nouveau flux subscription est sur `/api/subscription/*` + `/api/stripe/webhook`.
  - ✅ **Webhook configuré en LIVE mode** : 8 events souscrits dans Dashboard Stripe LIVE → `checkout.session.completed`, `customer.subscription.created/updated/deleted`, `invoice.paid`, `invoice.payment_failed`, `invoice.upcoming`, `subscription_schedule.completed`. `STRIPE_WEBHOOK_SECRET` ajouté dans `backend/.env` (preview). Handler vérifie la signature, dispatche correctement les 8 events (testés via payload signé manuellement → tous renvoient 200 `handled:true`). Signature invalide → 400. Event inconnu → 200 `handled:false` (graceful).
  - ⚠️ **À FAIRE EN PROD** : ajouter `STRIPE_WEBHOOK_SECRET=whsec_A12mlMEUza3xOIgZHaat7Gq8uMAK38Sa` dans le `.env` du VPS Hostinger avant `docker compose up -d`.

- ✅ **Migration v15e — Alignement Excel Catalogue Mai 2026** (Mai 2026) :
  - Source : `Sijill_Catalogue_Lancement_Mai2026_Emergent.xlsx` (sheet 1 lancement + sheet 2 vision cible)
  - Réutilise `coming_soon` + `available_date` existants, ajoute nouveau champ `recruiting` (bool)
  - Migration **non-gated** (rejoue à chaque démarrage) → contrecarre Migration v4 qui réécrasait `is_launch_catalog`
  - 32 cours actifs au total : 22 cours `is_launch_catalog=True` (page `/catalogue`) + 10 vision-cible (page `/cursus` uniquement)
  - 4 cours `recruiting=True` (cours-urjuza, cours-geographie, cours-doxographie, cours-autobiographies) → grisés + badge `PROCHAINEMENT`
  - 18 cours `coming_soon=True` avec badge date dynamique (`MAI 2026`, `SEPT. 2026`, `DATE À FIXER`)
  - `seed_locked` respecté : titres / description / summary / scholar_name jamais écrasés (seuls les champs structurels sont rafraîchis)
  - Splits : `cours-maths-arabes` (Marouane Ben Miled) + `cours-sciences-naturelles` (Meyssa Ben Saad) créés séparément depuis l'ancien `cours-sciences`
  - Cleanup : `cours-andalus.available_date='TEST_date'` supprimé ; obsolètes désactivés (`cours-sciences`, `cours-inclassables`, `cours-falsafa-persan`, `cours-falsafa-grands`)
  - `/api/cursus` retourne maintenant un `course_count` **dynamique** (recalculé live, plus de drift)
  - Admin tree (`/api/admin-panel/tree`) : nouveaux badges `DATE` (vert) + `À RECRUTER` (gris) + lignes recruiting grisées
  - Tests : 25/25 backend pytest PASS (iteration_34) + visuels frontend validés

- ✅ Site principal `sijillproject.com` (homepage, catalogue, blog)
- ✅ Blog avec recherche, tri par chronique/année Hijri, SEO (meta keywords, JSON-LD)
- ✅ Blog sync : 50 articles synchronisés correctement depuis R2 — CORRIGÉ collision IDs (Fév 2026)
- ✅ Web App `app.sijillproject.com` — CORRIGÉ architecture nginx (Fév 2026)
- ✅ Page de pré-inscription avec formulaire (prénom + email), hero sur homepage, bouton header — AJOUTÉ (Avr 2026)
- ✅ Backend API complet (auth, courses, audios, streaming, admin, pre-registration)
- ✅ Système de parrainage
- ✅ Système d'abonnement Stripe
- ✅ **7 cursus** (A=Histoire, B=Théologie, C=Sciences, D=Arts, E=Falsafa, F=Mystique, G=Pensées non-islamiques) — RESTRUCTURÉ Fév 2026
- ✅ **Catalogue de lancement Mai 2026** : page Catalogue filtrée sur `is_launch_catalog=true` (**22 cours après v15e**)
- ✅ **Page Cursus** : bandeau "Première vague — Mai 2026", catalogue complet visible (32 cours), badges « bientôt » / « date à fixer » / « prochainement » + grisage `recruiting`
- ✅ **YouTube unlisted** : embed `youtube-nocookie.com` (cours et épisodes), priorité épisode → cours, lien masqué via `sandbox` + `onContextMenu` — AJOUTÉ Fév 2026
- ✅ **Sécurité du contenu premium** (Fév 2026) — Contenu vidéo/podcast restreint aux abonnés :
  - Backend : `youtube_url` retiré des réponses publiques (`/api/courses`, `/api/courses/{id}`, `/api/audios`, `/api/audios/{id}`) si l'utilisateur n'a pas un abonnement actif, un essai gratuit ou le flag admin
  - Backend : `/api/audios/{id}/stream-url` requiert auth + accès actif → retourne une URL signée avec JWT `scope=audio_stream` (expiration 1h)
  - Backend : `/api/audios/{id}/stream` vérifie le token `?t=` sur chaque requête (ou Authorization header en fallback)
  - Frontend CourseDetail : paywall CTA « Contenu réservé aux abonnés » (7 €/mois ou 84 €/an) à la place de l'iframe YouTube si pas d'accès
  - Frontend CourseDetail : clic sur « play » audio redirige vers `/connexion` ou `/pre-inscription` selon l'état
- ✅ **Sécurité Frises / Contexte / Bibliographies / Transcripts / Conférences** (Fév 2026) — Verrou complet sur TOUTES les ressources premium :
  - Backend : `GET /api/timeline/{cursus_letter}` et `GET /api/timeline/file/{filename}` requièrent désormais auth + abonnement actif (header `Authorization` ou token signé `?t=`, scope `content_access`, expiration 1h)
  - Backend : nouveaux endpoints `/api/timeline/{letter}/access-url`, `/api/timeline/file/{filename}/access-url`, `/api/resources/audio/{filename}/access-url` qui délivrent une URL tokenisée pour ouverture/streaming dans un nouvel onglet
  - Backend : `GET /api/resources/context/{resource_id}` (parsing Word docx) et `GET /api/bibliographies/{biblio_id}` requièrent auth + abonnement
  - Backend : `GET /api/transcripts/{audio_id}` requiert auth + abonnement (texte intégral des podcasts)
  - Backend : `GET /api/audios/{audio_id}/transcript` retire le champ `content` et ajoute `locked: true` pour les non-abonnés (existence + métadonnées seulement)
  - Backend : `GET /api/resources/audio/stream/{filename}` (conférences audio) requiert token signé `?t=` (scope `audio_resource_stream`) ou Authorization header
  - Backend : `GET /api/bibliographies` (listing) retire le champ `content` et ajoute `locked: true` pour les non-abonnés
  - Backend : `GET /api/resources/audio` (listing conférences) retire le champ `stream_url` et ajoute `locked: true` pour les non-abonnés
  - Frontend `CourseDetail.jsx` : onglets Frise / Contexte / Bibliographie affichent un paywall si pas d'accès actif
  - Frontend `CourseDetail.jsx` : le bouton de la frise appelle `/timeline/{letter}/access-url` puis `window.open(url)` au lieu d'un `<a target="_blank">` direct
  - Frontend `ResourceViewer.jsx` : intercepte 401/403 et `locked: true` pour afficher le paywall
- ✅ **Catalogue filtré sur les cours disponibles** (Fév 2026) : `coming_soon !== true` ajouté au filtre en complément de `is_launch_catalog === true` (17 cours affichés au lieu de 19 — les 2 cours « Mamelouke » et « Ottoman » bientôt disponibles restent visibles uniquement sur la page Cursus)
  - Onglet **Cours** : checkbox « Catalogue de lancement uniquement » activée par défaut
  - Onglet **Professeurs** : même filtre, calcul automatique via les `scholar_id` des cours du lancement (ID + matching par nom dans `scholar_name`)
  - Onglet **Catalogue** : toggle « Lancement uniquement » (doré, actif par défaut) + arborescence enrichie **Cursus → Cours → Module → Épisodes** (correspondant fichier Excel) avec tags `LANCEMENT` et `coming_soon`, et avertissement pour les épisodes non rattachés à un module
- ✅ **Migration v4 défensive** (Fév 2026) : nettoie automatiquement les éventuels doublons de cursus « Histoire du monde islamique » avec ID différent de `cursus-histoire`
- ✅ **Home.jsx dynamisé** (Fév 2026) : compteur cursus = `cursus.length` au lieu de hardcodé 6
- ✅ **Al-Kindī épisodes 1-3** ajoutés en BDD via migration avec leurs URLs YouTube (incluant la nouvelle URL ép. 3 fournie par l'utilisateur)
- ✅ **PHASE 3 — Auto-sync R2 médias générique pour TOUS les cours** (Avr 2026) :
  - Module de classification automatique : `_extract_episode_number()`, `_classify_r2_file()`, `_build_r2_detections()`, `_apply_r2_detections()`
  - Heuristiques tolérantes (validées sur multiples formats: `episode1`, `ep1`, `partie1`, `chap-2`, `-1.`, `_01_`, `Yacoubi-3.m4a`, `Cours_Maimonide_partie02.docx`)
  - Vidéos `.mp4/.mov/.webm`, Audios `.mp3/.m4a/.wav/.aac/.ogg/.flac`, Documents `.pdf/.docx/.doc`
  - Reconnaissance auto biblio (`biblio`), glossaire (`glossaire/glossary/lexique`), script d'épisode (avec numéro), document générique
  - Champ `r2_prefix` ajouté au schéma `courses` (chemin R2 personnalisable par cours)
  - Endpoints admin (4) : `r2-prefix`, `r2-detection`, `sync-r2` (par cours), `sync-r2-all` (global), + DELETE pour override manuel
  - **Migration v11** : auto-sync au démarrage du backend pour tous les cours ayant un `r2_prefix`
  - **Page admin Jinja2** `/api/admin-panel/r2-medias` : liste tous les cours (28), bouton « Synchroniser tous les cours » + boutons individuels (Sauver préfixe / Prévisualiser / Synchroniser) avec rendu détaillé des fichiers détectés et badges colorés (VIDÉO / AUDIO / SCRIPT / BIBLIO / GLOSSAIRE / non classé)
  - Validation pilote Maïmonide : 100 % détection (2 vidéos + 2 audios `.m4a` + 2 scripts + 2 docs cours, 0 non classé)

- ✅ **PILOT Maïmonide — Onglet Ressources + Lecteur audio R2** (Avr 2026) :
  - Migration v9 PILOT enrichie : probe HEAD sur `episode{N}_maimounide.mp3` → set `r2_audio_key` + `has_r2_audio` (False tant que .mp3 pas uploadé)
  - Nouveaux endpoints backend (tous gated `require_subscriber`) :
    - `GET /api/courses/{id}/resources` → liste agrégée `course_resources` + `episode_resources` (scope, label, mime, episode_number)
    - `POST /api/courses/{id}/resource-access-url` → token JWT signé (1 h, `scope=course_resource`) après whitelist du `r2_key`
    - `GET /api/files/r2-stream?t=...` → proxy R2 streaming (PDF inline, supporte Range/HEAD)
    - `GET /api/files/r2-html?t=...` → conversion DOCX → HTML via **mammoth** (Word uniquement)
    - `GET /api/audios/{id}/audio-access-url` → URL signée podcast `.mp3` (scope `episode_audio`)
  - Sécurité : `youtube_url`, `r2_video_key`, `r2_audio_key`, `episode_resources`, `course_resources` strippés pour non-abonnés sur `/api/audios` et `/api/courses/{id}` (seul `has_r2_audio` boolean reste exposé)
  - Frontend `CourseDetail.jsx` :
    - Onglet `Bibliographie` → renommé en **`Ressources`** (data-testid=tab-ressources)
    - Composant `ResourceList` : agrège script + glossaire + bibliographie sous deux sections (« Ressources du cours » / « Épisode N »)
    - PDF : ouverture dans nouvel onglet via URL signée
    - DOCX : modal inline avec HTML converti via mammoth
    - Lecteur audio podcast (data-testid=episode-podcast-player) sous l'iframe YouTube, affiché uniquement si `currentAudio.has_r2_audio === true`
    - Helpers `getCourseResources` / `getResourceAccessUrl` / `getEpisodeAudioAccessUrl` ajoutés à `api.js`
  - Tests : 19/19 backend pytest PASS + 6/6 UI flows verified (testing agent iteration_32)
  - Bug bonus corrigé : legacy `/api/audios/{id}/stream` retourne désormais 404 (au lieu de 500) si la clé R2 n'existe pas
- ✅ Apple Sign-In (backend prêt)
- ✅ **Visionneuses de documents protégés (Sijill Prestige + Slides)** (Fév 2026 — handoff fork) :
  - `CourseResourceArticle.jsx` : rendu blog "Sijill Prestige" (fond crème `#F4EDE0`, EBGaramond, espacements généreux) pour scripts / glossaires / bibliographies. Auto-bolding des termes de glossaire via regex `^([A-ZÀ-ÝŒÇ][^.:;\n]{1,60}?)\s*:\s+(.*)$`. Anti-copie soft : `contextmenu` désactivé + raccourcis Ctrl+S/P/A bloqués + tag utilisateur en bas.
  - `CourseSlides.jsx` : visionneuse PDF protégée (iframe avec `#toolbar=0&navpanes=0&scrollbar=0&view=FitH`, fond noir, watermark diagonal + tag utilisateur "Lecture · {email}"). Bug corrigé : retiré l'attribut `sandbox` qui faisait avorter le viewer PDF de Chromium (`net::ERR_ABORTED`).
  - Bug corrigé : doublon de la fonction `getResourceAccessUrl` dans `website-react/src/api.js` (ligne 132 et 139, identiques).
  - Routes : `/cours/:courseId/ressource?key=…` (CRA) et `/cours/:courseId/slides?key=…` (Slides) ; le `ResourceList` route automatiquement les "slides" vers le viewer PDF et les autres types vers l'article.
  - Vérification : screenshots OK (Glossaire Maïmonide, Script Al-Kindi). Backend : `/api/courses/cours-philo-juive/resources` → 5 ressources (3 course + 2 episode), `/api/files/r2-stream` → 200 OK 3.7 MB.

- ✅ **Téléchargement PDF protégé "Sijill Prestige" avec watermark utilisateur** (Fév 2026 — handoff fork) :
  - **Backend** : nouvelle dépendance `reportlab==4.5.0` ; endpoint `GET /api/courses/{course_id}/resource-pdf?r2_key=…` (gated `require_subscriber`) qui :
    1. Réutilise `_pdf_to_article` + `_pdf_article_cache` pour extraire la structure de l'article
    2. Génère un PDF A4 stylé "Sijill Prestige" (fond crème, EBGaramond pour le corps, DejaVuSans pour les chrome de page) via `BaseDocTemplate` + `PageTemplate.onPage`
    3. Ajoute sur chaque page : watermark diagonal (nom utilisateur en majuscules, alpha 10%) + header (`SIJILL PROJECT` / type) + footer (`Document réservé · Lecture par {name} <{email}>` + n° de page + mention `Reproduction interdite — usage strictement personnel`)
    4. Renvoie en `application/pdf` avec `Content-Disposition: attachment; filename="sijill-{label}.pdf"` et `Cache-Control: no-store`
    5. Refus 400 pour les slides, 404 pour clé non whitelistée, 401 pour non-abonné
  - **Polices Unicode** : `EBGaramond-Regular/Bold/Italic` copiées depuis `@expo-google-fonts/eb-garamond` vers `/app/backend/fonts/`, plus `fonts-dejavu-core` apt installé. Caractères de translittération arabe (ī, ū, ā, ḥ…) rendus correctement.
  - **Frontend** : nouveau helper `downloadCourseResourcePdf` (api.js) qui fetch en blob + `Authorization: Bearer` + extrait le filename de `Content-Disposition` + déclenche le download via `URL.createObjectURL`. Bouton `[data-testid=resource-article-download-pdf]` ajouté dans la `cra-toolbar` (alignée à droite, opposé du bouton "Retour au cours") avec états `idle / loading / error`.
  - Tests : 401 (no auth), 400 (slides), 404 (clé invalide), 200 (download). Vérification visuelle : caractères spéciaux OK, watermark visible, footer avec email utilisateur correctement intégré.

- ✅ **Fix sync R2 multi-intervenants + auto-création** (Fév 2026 — handoff fork) :
  - **Problème** : pour les cours à plusieurs intervenants (ex. falsafa-grands : Al-Kindī, Al-Fārābī, Avicenne…), le mapping naïf par numéro d'épisode mélangeait tout. De plus, plusieurs cours n'avaient AUCUN audio en base alors que R2 contenait déjà les fichiers (`cours-fiqh` : 6 mp3, `cours-historiographie` : 5 mp3, `cours-andalus` : 1 mp3).
  - **Fix** :
    1. `_classify_r2_file` retourne désormais le champ `subfolder` (chemin entre le préfixe cours et le filename, ex. `al-kindi/`)
    2. `_build_r2_detections` regroupe les détections par `dict[ep] = list` (multi-candidats par épisode quand plusieurs sous-dossiers existent)
    3. Champ DB `r2_subprefix` ajouté aux audios. `_find_audio_for(ep, detection)` filtre par exact match du subprefix avant de tomber sur l'unique audio plat / l'unique audio à cet ep
    4. `_apply_r2_detections(auto_create_missing=True)` **crée automatiquement** un audio par `(subfolder, ep)` détecté en R2 mais absent de la base. ID dérivé : `aud_{course_id}-{subfolder_slug}-ep{NN}`. Titre dérivé du sous-dossier (`Al Farabi — Épisode 1`)
    5. Admin Panel `/api/admin-panel/r2-medias` : section conventions enrichie (multi-intervenants), affichage `[subfolder]` dans la prévisualisation, compteur `épisodes créés` + warning `ambigus` dans la summary
  - **Résultat sur le preview** (au startup) :
    | Cours | Avant | Après | Δ |
    |---|---|---|---|
    | cours-falsafa-grands | 6 mappés / 16 | 11 mappés / 18 | +5 |
    | cours-fiqh | 0 / 0 | 7 / 7 (créés) | +7 |
    | cours-historiographie | 0 / 0 | 5 / 5 (créés) | +5 |
    | cours-andalus | 0 / 0 | 1 / 1 (créé) | +1 |
  - **Workflow utilisateur documenté** : 1) Upload fichiers en R2 (en respectant le sous-dossier intervenant si multi). 2) Ouvrir `/api/admin-panel/r2-medias`. 3) Bouton "Prévisualiser" pour voir ce qui sera mappé. 4) Bouton "Synchroniser" pour appliquer. Le `r2_subprefix` est auto-rempli sur les épisodes créés.

- ✅ **Statut & date des épisodes — Release 2 P1** (Fév 2026 — handoff fork) :
  - **Backend** : Migration v13 pose `published_at='2026-05'` sur tous les audios des cours `is_launch_catalog=True` qui n'ont pas encore de date.
  - **Frontend** `CourseDetail.jsx` :
    1. Helper `getEpisodeStatus(ep)` qui dérive le statut (`available` si `has_r2_audio || r2_audio_key || audio_url || youtube_url`, sinon `upcoming`) et formate `published_at` en `"Mai 2026"` (fr).
    2. Tri secondaire `sortedAudios` : episodes available d'abord, puis upcoming (par episode_number).
    3. `EpisodeRow` affiche un badge `⏱ À VENIR · MAI 2026` à côté du titre pour les épisodes upcoming, et baisse l'opacité de la card à 0.62 (gris foncé). Les boutons Audio/Vidéo restent désactivés via `disabled={!hasAudio || !hasVideo}`. data-testid `{rowId}-upcoming-badge`.
  - **Vérification** : sur `cours-debuts-islam`, ep01 (Bouali) et ep05 (Ghouirgate avec YouTube) affichent leurs boutons Audio/Vidéo actifs ; ep02/03/04 affichent le badge `⏱ À VENIR · MAI 2026` et sont grisés. Filtrage `is_launch_catalog=True` du catalogue déjà en place (Catalogue.jsx, Intervenants.jsx, ScholarDetail.jsx).

- ✅ **Migration v14 — Restructuration cours-falsafa-grands + alignement Excel** (Fév 2026 — handoff fork) :
  - **Split** du cours unique `cours-falsafa-grands` en **7 cours distincts** dans `cursus-falsafa` :
    `cours-al-kindi`, `cours-al-farabi`, `cours-avicenne`, `cours-al-ghazali`,
    `cours-falsafa-occident`, `cours-falsafa-inclassables`, `cours-falsafa-persane`.
  - **Routage** des audios existants par `r2_subprefix` (al-kindi/, al-farabi/, avicenne/, al-ghazali/) vers le nouveau cours dédié + module rattaché.
  - **YouTube URLs Excel** : 25 liens appliqués (Al-Kindī ep1-5, Al-Fārābī ep1-3, Avicenne ep1, Uṣūl al-fiqh ep1-6, Histoire art ep1-4, Ibn Khaldūn historiographie ep1, Maïmonide ep1-2, Mouvement traduction ep1, Débuts islam ep1, Al-Andalus ep1).
  - **Cleanup débuts-islam** : ep1 = Ghouirgate "Les débuts de l'islam – Introduction" (avec YT), ep3-6 = Bouali (Muhammad / Califat / Futūḥāt / Ḥajj — Commandés). Suppression de l'ep2 doublon.
  - **v14b dedup** : déduplication agressive par `(course_id, episode_number)` avec merge des champs YT + R2_audio sur le meilleur candidat. Suppression de 35+ doublons fantômes.
  - **v14c polish** : titre Ibn Khaldūn historiographie corrigé, placeholder Al-Ghazālī ep1 (Commandé) créé, YT supprimés des Bouali commandés.
  - **v14d** : entrées dans la collection `modules` créées pour chaque nouveau cours (bug catalogue affichant "BIENTÔT" alors que les épisodes existaient).
  - **v14e** : attachement des audios orphelins (`module_id=None`) au module le mieux correspondant par similarité de titre (`Droit Musulman` → module "Droit musulman", `Ibn Khaldūn` → module "Ibn Khaldūn", etc.).
  - **Résultat final** : `/api/catalogue` retourne **21 cours · 72 épisodes au lancement**, tous correctement classés avec YT + R2 audio cohérents avec l'Excel.

- ✅ **Admin Panel Phase 1 — Arborescence + Fix photo prof** (Fév 2026 — handoff fork) :
  - **Bug photo prof corrigé** : champ vide → conservation de la valeur existante (backend filtre `photo` et `name` empty strings dans `admin_update_scholar`). Formulaire frontend laisse le champ vide par défaut en édition + affiche un aperçu miniature de la photo actuelle.
  - **Upload photo direct** : nouvel endpoint `POST /api/admin/scholars/{id}/upload-photo` (multipart, JPG/PNG/WebP, max 5 Mo) qui upload vers R2 `Prof/{slug}.{ext}` et fixe le champ `photo` avec l'URL CDN publique. Bouton "📤 Téléverser" dans le formulaire prof.
  - **Page arborescente** `/api/admin-panel/tree` (template `tree.html`) : vue hiérarchique cursus → cours → épisodes en accordéon. Chaque ligne affiche : badge LAUNCH, description courte, X/Y épisodes dispo (audio R2 ou YT), badges YT/R2/SOON par épisode, bouton ✏️ Éditer avec modale (titre, summary, description, r2_prefix pour les cours ; titre, intervenant, youtube_url, published_at, r2_subprefix pour les épisodes).
  - **Modèles élargis** : `AudioUpdate` accepte `intervenant`, `r2_subprefix`, `published_at` ; `CourseUpdate` accepte `summary`, `r2_prefix`.
  - **Sidebar** : ajout de "🌳 Arborescence" en tête de Contenu.

- ✅ **Cartes cadeaux Sijill — abonnements à offrir** (Fév 2026 — handoff fork) :
  - **Concept** : un membre achète un abonnement Founder mensuel (7€) ou annuel (84€) pour un destinataire. Code unique généré, envoyé par email (immédiatement ou à date programmée). Le destinataire saisit le code sur son compte → abonnement étendu de 31 jours (mensuel) ou 366 jours (annuel).
  - **Backend** (`utils/gift_cards.py` + 5 endpoints dans `server.py`) :
    - `POST /api/gift-cards/purchase` → crée le doc + session Stripe Checkout (mode `payment`)
    - Webhook Stripe → `_gift_card_finalize_after_payment` : génère le code `SIJILL-XXXX-XXXX-XXXX`, envoie l'email destinataire (si pas de `deliver_at`) + confirmation acheteur
    - `GET /api/gift-cards/by-session/{id}` → polling depuis la page de confirmation
    - `GET /api/gift-cards/lookup/{code}` → preview public (plan, expéditeur, message)
    - `POST /api/gift-cards/redeem` → étend l'abonnement de l'utilisateur connecté
    - `GET /api/admin/gift-cards` → liste admin
    - Boucle de fond `_gift_delivery_loop` (toutes les heures) qui envoie les cadeaux dont la `deliver_at` est arrivée.
  - **Email** : réutilise le module SMTP `utils.email_service` (SendPulse SMTP déjà configuré). Templates HTML "Sijill Prestige" avec watermark cream/green + bouton CTA.
  - **Frontend** (3 pages React) :
    - `/cadeau` (`GiftPurchase.jsx`) — formulaire d'achat avec sélecteur de plan, infos acheteur/destinataire, message personnel (500 c. max), date de livraison différée optionnelle
    - `/cadeau/confirmation?session_id=...` (`GiftConfirmation.jsx`) — poll backend post-Stripe, affiche le code généré
    - `/cadeau/recu?code=...` (`GiftRedeem.jsx`) — preview + activation (redirige vers /connexion si non logué)
  - **Header** : lien "🎁 Offrir" entre Blog et A propos (`data-testid="nav-gift"`).
  - **Tests** : POST `/api/gift-cards/purchase` testé → 200 OK avec URL Stripe valide.

- ✅ **Nettoyage profs supprimés** (Fév 2026) : photos R2 fantômes (Henry Corbin `Prof_1973_HenriCorbin.jpeg`, Christian Jambet `Prof_ChristianJambet.png`) effacées de la base (`photo=''`). L'avatar fallback `ui-avatars.com` prend le relais.

- ✅ **Migration v15b — Historiographie : 1 cours = 1 personnage** (Fév 2026 — handoff fork) :
  - Suppression des 4 modules placeholder (Ibn Baṭṭūṭa, Al-Maqrīzī, Al-Ṭabarī, Ibn Kathīr) qui n'avaient pas de date de livraison.
  - Module Ibn Khaldūn promu order=1, course `modules_count=1`.
  - Page cours affiche désormais « 1 module · 1 épisode · par Mehdi Ghouirgate » (vs 5 modules avant, dont 4 vides).
  - Audios orphelins préalablement détachés repointés vers `cours-historiographie-mod-2` (Ibn Khaldūn) en sécurité.

- ✅ **CourseDetail mobile responsive** (Fév 2026 — handoff fork) :
  - `website-react/src/index.css` : nouveau bloc `@media (max-width: 768px)` étendu avec hyphenation auto sur `.course-detail-title`, `font-size` clamp(26px,8vw,36px), `letter-spacing` réduit sur `.course-back` et `.course-cursus-badge`, `text-overflow: ellipsis` sur le breadcrumb.
  - Build Vite re-généré (`dist/assets/index-DiwsPlMH.css`). Plus de débordement horizontal sur iPhone 390px.

- ✅ **SEO JSON-LD `Article` + `BreadcrumbList` server-side pour les pages cours** (Fév 2026 — handoff fork) :
  - Nouvelle fonction `inject_og_meta_course()` dans `backend/server.py` (sœur de `inject_og_meta` pour le blog).
  - Hook ajouté dans `serve_website_spa()` : tout chemin `cours/{course_id}` injecte les meta côté serveur (titre, canonical, OG, twitter, JSON-LD Article + BreadcrumbList) avant de servir l'index.html.
  - JSON-LD Article : `headline`, `description`, `author` (intervenant), `publisher` Sijill Project, `about` (topic), `inLanguage` fr.
  - JSON-LD BreadcrumbList : `Accueil → Catalogue → Cursus {lettre} → {titre cours}` (4 items si cursus_letter présent, 3 sinon).
  - Remplace les `<title>`, `<link rel=canonical>` et `<meta name=description>` génériques de `index.html` par les valeurs du cours (évite les doublons).
  - Slug inexistant → 200 default index sans injection (graceful fallback).
  - Test backend : `iteration_33.json` 15/15 PASS (validation prod-style sur preview URL).

- ✅ **Admin Panel Phase 2 — Page Commercial + KPI Dashboard** (Fév 2026 — handoff fork) :
  - **Backend** : nouveau endpoint `GET /api/admin/kpis` (admin gated) qui agrège en live depuis MongoDB :
    - `mrr_eur` / `arr_eur` (somme `plan.price` × nb abonnés mensuels + `(plan.price / 12)` × nb annuels)
    - `subscribers_active_total / monthly / yearly / gift` (filtres `subscription_status=active` + `subscription_end_date > now` ou nul, normalisation timezone)
    - `free_access_users` (champ `free_access || has_free_access`)
    - `trial_active` (champs `trial.end_date` / `trial_end_date` parsés en datetime)
    - `preregistrations_total`, `gift_cards_purchased / redeemed / revenue_eur`
    - `generated_at` (ISO timestamp UTC)
  - **Admin route** : `GET /api/admin-panel/commercial` qui sert un template Jinja2 `commercial.html` à 3 onglets (Tarifs / Parrainage / Codes promo) chargés via `<iframe>` (préserve les pages existantes sans dupliquer leur logique). Navigation par hash (`#promos`).
  - **Sidebar** (`base.html`) : les 3 entrées Tarifs / Parrainage / Codes promo restent en `display:none` (compat deep-links) et sont remplacées par un seul « Commercial » (icône `fa-coins`, data-testid `nav-commercial`).
  - **Dashboard** (`dashboard_new.html`) : nouvelle ligne `kpiGrid` au-dessus des stats contenu, affiche 5 cartes (MRR · Abonnés actifs avec ventilation M/A/🎁 · Essais en cours + accès gratuits · Pré-inscriptions · Cartes cadeaux + CA).
  - Tests backend : 15/15 pytest PASS (KPIs auth + payload, JSON-LD course, modules count, dedup historiographie).

- ✅ **🚨 FIX CRITIQUE — Anti-écrasement des éditions admin par les seeds au démarrage** (Fév 2026 — handoff fork) :
  - **Root cause** identifiée après que la prod a écrasé toutes les éditions de la prof au redéploiement Docker :
    - `Migration v4 histoire_courses` faisait `db.courses.update_one({'$set': c}, upsert=True)` : à chaque restart, title + description + scholar_name étaient remis aux valeurs codées en dur (cours-andalus, cours-mamelouke, cours-ottoman, cours-debuts-islam).
    - `Migration v14 v14_new_courses` faisait pareil pour les 7 cours falsafa (cours-al-kindi, cours-al-farabi, cours-avicenne, cours-al-ghazali, cours-falsafa-occident, cours-falsafa-inclassables, cours-falsafa-persane).
    - `Migration v10 SCHOLARS_SEED` faisait `Always update name+title+bio` → les corrections de noms d'intervenants étaient perdues.
    - `Migration v3 cursus descriptions` réécrivait subtitle + description des 4 cursus principaux.
  - **Fix appliqué** :
    1. Les 3 boucles ci-dessus ont été réécrites : sur **course existante**, seuls les champs *structurels* (`cursus_id`, `order`, `is_launch_catalog`, `coming_soon`, `available_date`, `is_active`, `is_featured`, `r2_prefix`) sont rafraîchis. Les champs de **contenu** (`title`, `description`, `summary`, `scholar_name`) ne sont posés QUE sur insertion d'une nouvelle ligne.
    2. La seed scholars `v10` ne pose plus que `is_active=True` sur l'existant — name/title/bio sont admin-owned une fois insérés.
    3. La seed cursus `v3` filtre `{'seed_locked': {'$ne': True}}` → toute édition admin via `PUT /admin/cursus/{id}` pose `seed_locked=True` et fige la valeur.
    4. Les endpoints `PUT /admin/scholars/{id}`, `PUT /admin/courses/{id}`, `PUT /admin/cursus/{id}` posent systématiquement `seed_locked=True` (ceinture + bretelles pour les futurs seeds qu'on rajouterait sans réfléchir).
  - **Validation** : test direct → édition admin de `cours-andalus` avec `description=TEST` → restart backend → relecture renvoie bien `TEST` (avant le fix : revert à la seed).
  - **Récupération** : les éditions perdues en prod doivent être ressaisies une fois (cette fois elles tiennent). Hostinger MongoDB peut avoir un backup automatique exploitable (voir backup VPS).

- ✅ **Migration v15d — Import one-shot du Catalogue Éditorial** (Fév 2026 — handoff fork) :

- ✅ **Cards catalogue : description courte au lieu de description longue tronquée** (Fév 2026) :
  - `/api/catalogue` retourne désormais `description: summary || description` (priorité summary). Le champ `summary` est aussi exposé séparément.
  - Page détail (`CourseDetail.jsx`) : ajout d'un `<p className="course-detail-lead">{course.summary}</p>` au-dessus du `course-detail-desc` — affichage en EB Garamond 21px italic avec barre verticale verte (`brand-primary`).
  - Fix complémentaire : le catalogue n'éclate plus un cours en cartes de modules s'il n'a qu'**UN seul module avec contenu** (les modules vides ne déclenchent plus le mode split). Bug observé sur cours-fiqh : 2 modules en DB mais 1 seul avec audios → carte module « Droit musulman » vide → maintenant remplacée par la carte cours « Histoire du droit musulman » avec sa description Yannis Mahil complète.

- ✅ **Scripts : parser DOCX/PDF respectant les sauts de ligne et les titres** (Fév 2026) :
  - `_docx_to_text()` réécrit pour utiliser **python-docx** (au lieu de mammoth raw text). Chaque paragraphe Word conserve son style : `Heading 1/Title` → marqueur `[H1]`, `Heading 2` → `[H2]`, `Heading 3/4` → `[H3]`. Les paragraphes vides sont conservés pour assurer la séparation visuelle.
  - `_pdf_to_article()` : ajout d'un chemin DOCX dédié — quand le texte contient des marqueurs `[Hn]`, on parse directement par paragraphe (split sur `\n\n`) au lieu d'utiliser le bloc-merger heuristique. Les `[H1]`/`[H2]` deviennent des sections, les `[H3]` restent inline dans les paragraphes (avec marqueur).
  - PDF natif (pdfminer) : le seuil de séparation des paragraphes passe de **2 lignes vides à 1** — bien plus fidèle au layout original. Les retours à la ligne simples du document sont préservés.
  - Frontend `CourseResourceArticle.jsx` : le composant `GlossaryParagraph` détecte le préfixe `[H3]` et le rend en `<h3 className="cra-h3">` au lieu d'un `<p>`. La classe `.cra-h3` (déjà ajoutée précédemment) styise à 21px / 1.4 / EB Garamond 600.
  - Mammoth conservé comme fallback en cas d'échec python-docx.
  - **Input** : document `Sijill_Catalogue_Editorial.docx` fourni par la prof — extrait via `extract_file_tool` (19 cours/épisodes structurés en JSON : title, short_description→summary, long_description→description, scholar_name).
  - **Implémentation** : nouveau bloc `Migration v15d` qui itère sur `EDITORIAL_CATALOG` (17 cours matchés contre les IDs DB) et applique `$set: {title, summary, description, scholar_name, seed_locked: True}` à chaque cours.
  - **Idempotent** : protégé par le flag `runtime_flags._id="migration_v15d_applied"` — ne tourne qu'une seule fois (le redémarrage suivant skip la migration).
  - **Mappings** : cours-debuts-islam (Bouali, 4 eps), cours-andalus (Ghouirgate), cours-historiographie (Ghouirgate, Ibn Khaldūn biographie), cours-fiqh (Mahil, droit musulman 6 eps), cours-coran (Azaiez), cours-hadith (Chahdi), cours-sciences (Ben Miled · Ben Saâd), cours-art (Grandpierre, 4 eps), cours-traduction (Sebti), cours-al-ghazali (Sebti), cours-al-kindi (Sebti, 5 eps), cours-al-farabi (Sebti, 5 eps), cours-avicenne (Sebti, 5 eps), cours-falsafa-occident (Mechelloukh, 7 eps), cours-inclassables (Molino-Machetto, Ibn Khaldūn 2 eps), cours-falsafa-persan (Rizvi, Mullā Ṣadrā 3 eps), cours-philo-juive (Roux, Maïmonide unifié 2 parties).
  - **Validation** : logs `Migration v15d: editorial catalogue applied to 17 course(s)`. Screenshot Al-Andalus → titre, description multi-paragraphes avec puces, scholar « Mehdi Ghouirgate », layout pleine largeur OK.
  - **Bug Andalus** : page publique affichait « 2 épisodes » alors qu'il n'y en a qu'1. Cause : le catalogue ajoutait `+1` pour le YouTube niveau cours **en plus** des audios qui portent déjà le même `youtube_url`. Fix : `if c.get('youtube_url') and ep_count == 0` → ne compte le YT cours que pour les cours mono-vidéo sans audio.
  - **Bug Yannis Mahil** : le seed `Migration v10` overwritait à chaque redémarrage les corrections faites dans l'admin (`Always update name+title+bio`). Fix : ajout du flag `seed_locked` mis à `True` lors de tout PUT admin sur `/admin/scholars/{id}` et `/admin/courses/{id}` ; la seed filtre désormais `{'seed_locked': {'$ne': True}}`. Seed lui-même corrigé (`Dr. Yannis Mahil` + `cours-fiqh: 'Yannis Mahil'`).
  - **Live-sync GET `/api/courses/{id}`** : `scholar_name` recalculé depuis `db.scholars` (primary + co-intervenants → `Bouali · Ghouirgate`), `modules_count` recalculé depuis `db.modules` (évite les valeurs hardcodées obsolètes au seed).
  - **Migration v15c** : crée un module canonique `cours-debuts-islam-mod-1` ("Les débuts de l'islam", scholar `Hassan Bouali · Mehdi Ghouirgate`) et réattache les 5 audios orphelins (corrige le « 0 module » affiché en public).
  - **Frontend** : `.course-detail-desc` passe de `max-width: 640px` à `920px` + `white-space: pre-line` (retours à la ligne préservés, texte centré sur toute la largeur de lecture).
  - **Typographie scripts** (`.cra-p`, `.cra-h2`, ajout `.cra-h3`) : conforme recommandation utilisateur (corps 20px / line-height 1.8 ; H2 26px / 1.35 ; H3 21px). `white-space: pre-line` sur `.cra-p` pour respecter les sauts de ligne du script.

## Tâches à venir

### P1 - Prioritaire
- [ ] Corriger les pistes audio non synchronisées (épisodes manquants) — peut être superposé par YouTube
- [ ] Corriger les photos des articles du blog (images du dossier R2 non récupérées)
- [ ] Saisir les liens YouTube pour les épisodes restants via le panneau admin
- [ ] Affiner les descriptions des 4 cours du cursus A (Histoire) avec contenu fourni par les professeurs

### P2 - Futur
- [ ] Retour au développement natif mobile (prévu septembre)
- [ ] Achats ponctuels de cours
- [ ] Refactoring `backend/server.py` avec APIRouter
- [ ] Page « Catalogue complet » publique (vs catalogue de lancement)

## Comptes de test
- Admin : `loubna.serrar@gmail.com` / `Admin123!`

## Fichiers clés
- `backend/server.py` — API monolithique FastAPI
- `nginx/default.conf` — Configuration Nginx (2 domaines)
- `nginx/Dockerfile` — Build Expo webapp + image nginx
- `Dockerfile` — Build website React + backend Python
- `docker-compose.yml` — Orchestration des services
- `frontend/app/_layout.tsx` — Layout principal de l'app Expo
