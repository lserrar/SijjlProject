# SEO wave 2: og-default.png, cursus 7, SEO block mirrors React H1s, blog slugs + 301s, sitemap
import io
import re
import pytest
import requests

# Review request: website-react is only reachable on backend directly
BASE = "http://localhost:8001"
SITE = "https://sijillproject.com"
STOP = {'de', 'du', 'des', 'la', 'le', 'les', 'et', 'en', 'au', 'aux', 'un', 'une', 'son', 'sa', 'ses',
        'sur', 'par', 'pour', 'dans', 'avec', 'il', 'elle', 'ils', 'qui', 'que', 'ou', 'est', 'ce', 'se', 'ne',
        'l', 'd', 'a', 'à'}


def get(p, **kw):
    return requests.get(f"{BASE}{p}", timeout=30, allow_redirects=False, **kw)


def head(p):
    return requests.head(f"{BASE}{p}", timeout=30, allow_redirects=False)


def seo_block(h):
    m = re.search(r'<section id="sijill-seo".*?</section>', h, re.S)
    return m.group(0) if m else ""


def seo_h1(h):
    m = re.search(r'<h1>(.*?)</h1>', seo_block(h), re.S)
    return m.group(1) if m else None


@pytest.fixture(scope="module")
def articles():
    r = get("/api/blog")
    assert r.status_code == 200
    d = r.json()
    return d if isinstance(d, list) else (d.get("articles") or d.get("items") or [])


# og-default.png
class TestOgDefault:
    def test_get_png(self):
        from PIL import Image
        r = get("/api/site/og-default.png")
        assert r.status_code == 200
        assert r.headers["content-type"] == "image/png"
        im = Image.open(io.BytesIO(r.content))
        assert im.format == "PNG" and im.size == (1200, 630)

    def test_head_png(self):
        r = head("/api/site/og-default.png")
        assert r.status_code == 200
        assert r.headers["content-type"] == "image/png"


# Static pages: description / H1 / og:image
class TestStatic:
    def test_cursus(self):
        h = get("/api/site/cursus").text
        d = re.search(r'<meta name="description" content="([^"]*)"', h).group(1)
        assert "7 cursus" in d
        b = seo_block(h)
        assert seo_h1(h) == "Les grandes voies du savoir islamique"
        h2 = re.findall(r"<h2>(.*?)</h2>", b)
        assert len(h2) == 7
        assert [x[0] for x in h2] == list("ABCDEFG")

    def test_home(self):
        h = get("/api/site/").text
        assert seo_h1(h) == "Comprendre, transmettre, penser la pluralité des savoirs islamiques"
        assert f'<meta property="og:image" content="{SITE}/api/site/og-default.png"' in h
        assert h.count("<h1") == 1

    @pytest.mark.parametrize("path,h1", [
        ("catalogue", "Catalogue de lancement"),
        ("intervenants", "Nos intervenants"),
        ("blog", "Sijill Times"),
        ("tarification", "Choisissez votre formule"),
        ("mentions-legales", "Mentions légales"),
        ("politique-de-confidentialite", "Politique de confidentialité"),
        ("conditions-utilisation", "Conditions générales d&#x27;utilisation|Conditions générales d'utilisation"),
        ("a-propos", None),
    ])
    def test_h1(self, path, h1):
        r = get(f"/api/site/{path}")
        assert r.status_code == 200
        h = r.text
        assert h.count("<h1") == 1
        got = seo_h1(h)
        assert got
        if h1:
            assert got in h1.split("|")
        assert "og-default.png" in h

    def test_blog_index_links(self, articles):
        h = get("/api/site/blog").text
        links = re.findall(r'<a href="/blog/(sijill-times-[^"]+)"', h)
        assert len(links) >= 50
        assert "mondeen" not in seo_block(h)


# Blog slug redirects
class TestBlogSlugs:
    @pytest.mark.parametrize("n", range(1, 51))
    def test_mondeen_301(self, n):
        for r in (get(f"/api/site/blog/mondeen-{n}"), head(f"/api/site/blog/mondeen-{n}")):
            assert r.status_code == 301, (n, r.status_code)
            assert re.fullmatch(rf"/blog/sijill-times-{n}(-[a-z0-9-]+)?", r.headers["location"])

    def test_mondeen45(self):
        r = get("/api/site/blog/mondeen-45")
        assert r.headers["location"] == "/blog/sijill-times-45-amr-ibn-al-as-entre-en-egypte-avec-4000-hommes"

    def test_legacy_slug_301(self):
        r = get("/api/site/blog/sijill-times-45-amr-ibn-al-as-entre-en")
        assert r.status_code == 301
        assert r.headers["location"] == "/blog/sijill-times-45-amr-ibn-al-as-entre-en-egypte-avec-4000-hommes"

    def test_new_slug_200_jsonld(self):
        r = get("/api/site/blog/sijill-times-45-amr-ibn-al-as-entre-en-egypte-avec-4000-hommes")
        assert r.status_code == 200
        assert '"@type":"Article"' in r.text
        assert r.text.count("<h1") == 1
        assert f'<link rel="canonical" href="{SITE}/blog/sijill-times-45-amr-ibn-al-as-entre-en-egypte-avec-4000-hommes"' in r.text

    def test_slugs_quality(self, articles):
        slugs = [a.get("slug") for a in articles]
        assert all(slugs), "missing slug field in /api/blog"
        assert len(set(slugs)) == len(slugs), "duplicate slugs"
        bad = [s for s in slugs if s.split("-")[-1] in STOP]
        assert not bad, bad
        assert all(len(s) <= 80 for s in slugs)

    def test_all_slugs_200(self, articles):
        bad = []
        for a in articles:
            r = get(f"/api/site/blog/{a['slug']}")
            if r.status_code != 200:
                bad.append((a["slug"], r.status_code, r.headers.get("location")))
        assert not bad, bad

    def test_api_blog_by_slug_and_id(self, articles):
        a = articles[0]
        r1 = get(f"/api/blog/{a['slug']}")
        r2 = get(f"/api/blog/{a['id']}")
        assert r1.status_code == 200 and r2.status_code == 200
        j1, j2 = r1.json(), r2.json()
        j1 = j1.get("article", j1)
        j2 = j2.get("article", j2)
        assert j1.get("id") == j2.get("id") == a["id"]

    def test_api_blog_legacy(self):
        r = get("/api/blog/sijill-times-45-amr-ibn-al-as-entre-en")
        assert r.status_code == 200

    def test_sitemap(self):
        x = get("/api/site/sitemap.xml").text
        assert "mondeen" not in x
        assert len(re.findall(r"/blog/sijill-times-\d+", x)) >= 50


# 404 / private
class TestMisc:
    def test_404(self):
        r = get("/api/site/xyz")
        assert r.status_code == 404
        assert "og-default.png" in r.text
        assert 'content="noindex, nofollow"' in r.text

    def test_connexion(self):
        r = get("/api/site/connexion")
        assert r.status_code == 200
        assert 'id="sijill-seo"' not in r.text
