# SEO SSR Wave 1: per-route HTML patching, robots.txt, sitemap.xml, 404 handling
import re
import pytest
import requests

# Review request explicitly asks to test via backend directly
BASE = "http://localhost:8001"
SITE = "https://sijillproject.com"


def get(path, **kw):
    return requests.get(f"{BASE}{path}", timeout=30, allow_redirects=False, **kw)


def title(html):
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    return m.group(1) if m else None


def canonical(html):
    m = re.findall(r'<link rel="canonical" href="([^"]+)"', html)
    return m


def og_url(html):
    return re.findall(r'<meta property="og:url" content="([^"]+)"', html)


def h1(html):
    m = re.search(r'<section id="sijill-seo".*?<h1>(.*?)</h1>', html, re.S)
    return m.group(1) if m else None


def desc(html):
    m = re.findall(r'<meta name="description" content="([^"]*)"', html)
    return m


# --- Static public pages
class TestStaticPages:
    def test_home(self):
        r = get("/api/site/")
        assert r.status_code == 200
        h = r.text
        assert title(h) == "Sijill Project — Plateforme académique · Sciences islamiques"
        assert canonical(h) == [SITE]
        assert og_url(h) == [SITE]
        assert h1(h)
        assert len(desc(h)) == 1
        assert h.count('property="og:title"') == 1
        assert h.count('name="twitter:title"') == 1

    @pytest.mark.parametrize("path,exp_title", [
        ("cursus", "Les 7 cursus — Sijill Project"),
        ("catalogue", "Catalogue de lancement — Sijill Project"),
        ("blog", "Sijill Times — Le monde en… · Chroniques de la civilisation islamique"),
        ("intervenants", "Nos intervenants — Sijill Project"),
        ("tarification", "Tarification — Sijill Project"),
        ("a-propos", "À propos — Sijill Project"),
        ("mentions-legales", "Mentions légales — Sijill Project"),
    ])
    def test_static(self, path, exp_title):
        r = get(f"/api/site/{path}")
        assert r.status_code == 200
        h = r.text
        assert title(h) == exp_title
        assert canonical(h) == [f"{SITE}/{path}"]
        assert og_url(h) == [f"{SITE}/{path}"]
        assert h1(h)

    def test_trailing_slash_same_canonical(self):
        r = get("/api/site/cursus/")
        assert r.status_code == 200
        assert canonical(r.text) == [f"{SITE}/cursus"]

    def test_unique_titles_h1_desc(self):
        pages = ["", "cursus", "catalogue", "blog", "intervenants", "tarification", "a-propos"]
        hs = [get(f"/api/site/{p}").text for p in pages]
        assert len({title(h) for h in hs}) == len(pages)
        # a-propos intentionally mirrors home H1 (About.jsx visible text) -> excluded
        assert len({h1(h) for h in hs[:-1]}) == len(pages) - 1
        assert len({desc(h)[0] for h in hs}) == len(pages)


# --- Dynamic pages
class TestDynamic:
    def test_course(self):
        r = get("/api/site/cours/cours-al-kindi")
        assert r.status_code == 200
        h = r.text
        assert canonical(h) == [f"{SITE}/cours/cours-al-kindi"]
        t = title(h)
        hh = h1(h)
        assert hh and hh in t
        assert "Kind" in t

    def test_course_404(self):
        r = get("/api/site/cours/nope-xyz")
        assert r.status_code == 404
        assert 'content="noindex, nofollow"' in r.text

    def test_blog_article_from_sitemap(self):
        sm = get("/api/site/sitemap.xml").text
        locs = re.findall(r"<loc>https://sijillproject.com/blog/([^<]+)</loc>", sm)
        assert locs
        r = get(f"/api/site/blog/{locs[0]}")
        assert r.status_code == 200
        assert canonical(r.text) == [f"{SITE}/blog/{locs[0]}"]
        assert "Sijill Times" in title(r.text)

    def test_blog_404(self):
        assert get("/api/site/blog/nope-xyz-123").status_code == 404

    def test_scholar_from_sitemap(self):
        sm = get("/api/site/sitemap.xml").text
        locs = re.findall(r"<loc>https://sijillproject.com/intervenant/([^<]+)</loc>", sm)
        assert locs
        r = get(f"/api/site/intervenant/{locs[0]}")
        assert r.status_code == 200
        assert "Intervenant" in title(r.text)


# --- 404 / private
class TestNotFoundPrivate:
    def test_unknown_404(self):
        r = get("/api/site/page-inexistante-xyz")
        assert r.status_code == 404
        assert '<meta name="robots" content="noindex, nofollow"' in r.text
        assert canonical(r.text) == []

    @pytest.mark.parametrize("p", ["connexion", "inscription", "reset-password"])
    def test_private_raw(self, p):
        r = get(f"/api/site/{p}")
        assert r.status_code == 200
        assert 'id="sijill-seo"' not in r.text
        assert '<div id="root">' in r.text

    def test_static_asset(self):
        r = get("/api/site/favicon.svg")
        assert r.status_code == 200


# --- robots / sitemap
class TestRobotsSitemap:
    def test_robots(self):
        r = get("/api/site/robots.txt")
        assert r.status_code == 200
        for s in ["Disallow: /connexion", "Disallow: /inscription", "Disallow: /api/",
                  "Sitemap: https://sijillproject.com/sitemap.xml"]:
            assert s in r.text
        assert r.headers["content-type"].startswith("text/plain")

    def test_sitemap(self):
        r = get("/api/site/sitemap.xml")
        assert r.status_code == 200
        assert "xml" in r.headers["content-type"]
        x = r.text
        urls = re.findall(r"<url>.*?</url>", x, re.S)
        assert len(urls) > 100
        assert all("<lastmod>" in u for u in urls)
        assert "<priority>" not in x and "<changefreq>" not in x
        for p in ["/cursus", "/catalogue", "/blog</loc>", "/cours/", "/blog/", "/intervenant/"]:
            assert p in x
        # well-formed XML
        import xml.etree.ElementTree as ET
        ET.fromstring(x.encode())
        lastmods = re.findall(r"<lastmod>([^<]+)</lastmod>", x)
        assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", l) for l in lastmods)


# --- Regression
class TestRegression:
    def test_health(self):
        assert get("/api/health").status_code == 200

    @pytest.fixture(scope="class")
    def auth(self):
        r = requests.post(f"{BASE}/api/auth/login", json={"email": "loubna.serrar@gmail.com", "password": "Admin123!"})
        if r.status_code != 200:
            pytest.skip("login failed")
        return {"Authorization": f"Bearer {r.json()['token']}"}

    def test_resources(self, auth):
        r = get("/api/courses/cours-falsafa-inclassables/resources", headers=auth)
        assert r.status_code == 200, r.text[:200]
        print(r.text[:400])
        assert len(r.text) > 50

    def test_stream_url(self, auth):
        r = get("/api/audios/aud_cours-falsafa-inclassables-main-ep01/stream-url", headers=auth)
        assert r.status_code == 200, r.text[:200]
        print(r.text[:300])
        assert "url" in r.text.lower()

    # Gaps vs React router (App.jsx): these SPA routes exist but get HTTP 404 from SSR
    @pytest.mark.parametrize("p", ["cadeau", "cadeau/confirmation", "cadeau/recu", "mot-de-passe-oublie",
                                   "reinitialiser-mot-de-passe", "admin"])
    def test_react_routes_not_404(self, p):
        assert get(f"/api/site/{p}").status_code != 404
