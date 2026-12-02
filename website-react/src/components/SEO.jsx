import { useEffect } from 'react'
import { Helmet } from 'react-helmet-async'

const SITE_URL = 'https://sijillproject.com'

export default function SEO({ title, description, path = '/', type = 'website', article = null, keywords = null }) {
  const fullTitle = title ? `${title} | Sijill Project` : 'Sijill Project — Plateforme académique · Sciences islamiques'
  const desc = description || 'Parcours académiques en sciences islamiques. Philosophie, théologie, droit, littérature et spiritualité.'
  const url = `${SITE_URL}${path}`
  const imageUrl = article?.image_url || `${SITE_URL}/api/og-image?title=${encodeURIComponent((article?.title || '').slice(0, 80))}`
  const kw = keywords || (article?.tags || []).join(', ')

  const jsonLd = article ? {
    '@context': 'https://schema.org',
    '@type': 'Article',
    'headline': article.title,
    'description': desc,
    'url': url,
    'image': imageUrl,
    'datePublished': article.published_at || article.synced_at,
    'author': { '@type': 'Organization', 'name': 'Sijill Project', 'url': SITE_URL },
    'publisher': { '@type': 'Organization', 'name': 'Sijill Project', 'url': SITE_URL },
    'keywords': (article.tags || []).join(', '),
    'inLanguage': 'fr',
    'mainEntityOfPage': { '@type': 'WebPage', '@id': url },
  } : null

  useEffect(() => {
    document.querySelectorAll('head [data-seo-ssr]').forEach(el => el.remove())
  }, [])

  return (
    <Helmet>
      <title>{fullTitle}</title>
      <meta name="description" content={desc} />
      <link rel="canonical" href={url} />
      {kw && <meta name="keywords" content={kw} />}

      <meta property="og:type" content={type} />
      <meta property="og:title" content={fullTitle} />
      <meta property="og:description" content={desc} />
      <meta property="og:url" content={url} />
      <meta property="og:site_name" content="Sijill Project" />
      <meta property="og:locale" content="fr_FR" />
      {article && <meta property="og:image" content={imageUrl} />}

      <meta name="twitter:card" content={article ? 'summary_large_image' : 'summary'} />
      <meta name="twitter:title" content={fullTitle} />
      <meta name="twitter:description" content={desc} />
      {article && <meta name="twitter:image" content={imageUrl} />}

      {type === 'article' && article && (
        <>
          <meta property="article:published_time" content={article.published_at} />
          <meta property="article:author" content={article.author || 'Sijill Project'} />
          {(article.tags || []).map((tag, i) => (
            <meta key={i} property="article:tag" content={tag} />
          ))}
        </>
      )}

      {jsonLd && (
        <script type="application/ld+json">{JSON.stringify(jsonLd)}</script>
      )}
    </Helmet>
  )
}
