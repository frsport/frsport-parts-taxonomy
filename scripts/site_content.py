"""Shared page frame, homepage, and reading layout for the static taxonomy."""

from collections import Counter
from html import escape


REPO = "https://github.com/frsport/frsport-parts-taxonomy"
GUIDES = {
    "about": "About the project",
    "guide": "How to use it",
    "suppliers": "Supplier crosswalks",
    "faq": "FAQ",
    "releases": "Release notes",
    "license": "License & attribution",
    "contribute": "Contribute",
}


# Official FR SPORT marks from the frsport.com header / Shopify Files.
# Header wordmark: cdn/shop/files/frsport_rect_logo.svg?v=1766029801
# Square mark used as the frsport.com favicon and og:image: thumbnailSq2_229647c7-5ad8-43cc-8e1c-bf6aec3725fd.png?v=1625176618
def wordmark():
    return ('<img class="fr-logo" src="/assets/frsport_rect_logo.svg" width="198" height="27" '
            'alt="FR SPORT">')


def icon(name):
    """Decorative symbols. Each control has a text label."""
    paths = {
        "arrow": 'M4 12h16m-7-7 7 7-7 7',
        "external": 'M5 19 19 5M6 5h13v13',
        "download": 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
        "search": 'M17 17l5 5M19 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z',
        "branch": 'M6 8v8m0-8a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5Zm0 13a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5ZM18 8a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5ZM18 8v1a4 4 0 0 1-4 4h-4a4 4 0 0 0-4 4',
        "chevron": 'M9 5l7 7-7 7',
        "data": 'M3 6c0-5 18-5 18 0S3 11 3 6Zm0 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
    }
    return (f'<svg class="icon icon-{name}" width="20" height="20" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true"><path d="{paths[name]}"/></svg>')


def site_header(active="", skip_target="main-content", browse_url="/explorer/"):
    def link(url, label, key):
        current = ' aria-current="page"' if active == key else ""
        return f'<a href="{url}"{current}>{escape(label)}</a>'

    return f"""<a class="skip-to-main" href="#{escape(skip_target)}">Skip to content</a>
<header class="fr-header"><div class="shell">
<a class="fr-brand" href="/">{wordmark()}<span class="brand-title">Taxonomy</span></a>
<nav aria-label="Main navigation">
{link(browse_url, 'Explore', 'explorer')}{link('/vehicles/', 'Vehicles', 'vehicles')}{link('/brands/', 'Brands', 'brands')}
{link('/guide/', 'Guide', 'guide')}{link('/contribute/', 'Contribute', 'contribute')}
</nav>
<div class="fr-actions">
<a class="repo-link" href="{REPO}" aria-label="GitHub repository"><img src="/assets/github.svg" alt="" width="20" height="20"><span>GitHub</span></a>
<a class="get-data" href="/releases/#downloads">{icon("download")}<span>Get data</span></a>
</div></div></header>"""


def site_footer(version):
    return f"""<footer class="fr-footer"><div class="shell footer-grid">
<div><a href="/about/">FR SPORT Parts Taxonomy</a> <span aria-hidden="true">/</span>
<a href="/releases/">Release {escape(version)}</a></div>
<nav aria-label="Footer navigation">
<a href="/about/">About</a><a href="/faq/">FAQ</a><a href="/license/">License &amp; attribution</a><a href="{REPO}">GitHub {icon("external")}</a>
</nav></div></footer>"""


def layout(title, body, desc, *, version, active="", main_class="w", browse_url="/explorer/"):
    home_style = '<link rel="stylesheet" href="/assets/home.css">' if main_class == "home-page" else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc or title)}">
<link rel="preload" href="/assets/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/assets/content.css">{home_style}
<link rel="icon" href="/assets/thumbnailSq2.png" type="image/png" sizes="200x200">
<link rel="apple-touch-icon" href="/assets/thumbnailSq2.png">
<meta property="og:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<meta property="og:image:width" content="200"><meta property="og:image:height" content="200">
<meta name="twitter:card" content="summary"><meta name="twitter:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
</head><body>
{site_header(active, browse_url=browse_url)}
<main id="main-content" tabindex="-1" class="{main_class}">{body}</main>
{site_footer(version)}
</body></html>"""

def release_context(metadata, terms, categories, data_dir=None):
    active_terms = [term for term in terms if not term.get("merged_into")]
    levels = Counter(c["level"] for c in categories if not c.get("merged_into"))
    extra = {"vehicles": 0, "brands": 0, "attributes": 0}
    if data_dir is not None:
        from pathlib import Path
        import json
        dd = Path(data_dir)
        for key, fname, arr in (("vehicles", "vehicles.json", "vehicles"),
                                ("brands", "brands.json", "brands"),
                                ("attributes", "attributes.json", "attributes")):
            p = dd / fname
            if p.is_file():
                rows = json.loads(p.read_text(encoding="utf-8")).get(arr, [])
                extra[key] = sum(1 for r in rows if not r.get("merged_into"))
    return {
        "release": metadata["version"],
        "terms": len(active_terms),
        "categories": levels[1],
        "subcategories": levels[2],
        "synonyms": sum(len(t["synonyms"]) for t in active_terms),
        "shopify": sum(bool(t.get("shopify")) for t in active_terms),
        "google": sum(bool(t.get("google")) for t in active_terms),
        "data_license": metadata["license"],
        "guide_term": next(iter(active_terms), None),
        "upstream_version": metadata.get("shopify_taxonomy_version", ""),
        "google_version": metadata.get("google_taxonomy_version", ""),
        **extra,
    }


def homepage(context, terms, categories):
    active = [term for term in terms if not term.get("merged_into")]
    totals = Counter((term.get("category") or term["family"])["id"] for term in active)
    families = [c for c in categories if not c.get("merged_into") and c["level"] == 1]

    def category_link(category):
        cid = escape(category["id"])
        count = totals[category["id"]]
        noun = "term" if count == 1 else "terms"
        return (f'<li><a href="/c/{cid}/">'
                f'<svg class="part-icon" width="44" height="44" aria-hidden="true">'
                f'<use href="/assets/categories.svg#{cid}"/></svg>'
                f'<span><strong>{escape(category["name"])}</strong><small>{count:,} {noun}</small></span>'
                f'{icon("chevron")}</a></li>')

    # Link the illustration to its permanent record, including a future rename or merge.
    turbo = next((t for t in terms if t["id"] == "FRS-T-0019"), None)
    if turbo and turbo.get("merged_into"):
        turbo = next(t for t in active if t["id"] == turbo["merged_into"])
    figure = ""
    if turbo:
        tid = escape(turbo["id"])
        figure = f"""<a class="part-figure" href="/t/{tid}/">
          <img src="/assets/turbocharger.webp" alt="" width="1536" height="1024" fetchpriority="high">
          <svg class="leader" viewBox="0 0 600 400" aria-hidden="true">
            <path d="M342 260l49 67h42" fill="none" stroke="currentColor" stroke-width="1.3"/>
            <circle cx="342" cy="260" r="4.5" fill="currentColor" stroke="white" stroke-width="2"/>
          </svg>
          <span class="figure-label"><small>{tid}</small><strong>{escape(turbo["name"])} {icon("arrow")}</strong></span>
        </a>"""

    return f"""
<section class="hero" aria-labelledby="home-title">
  <div class="shell hero-inner">
    <div class="hero-copy">
      <div class="project-meta"><a href="{REPO}">{icon("branch")} Open source</a>
        <a href="/license/">{escape(context["data_license"])}</a></div>
      <h1 id="home-title">Vehicle parts taxonomy</h1>
      <p>Explore <strong>{context['terms']:,} part types</strong> with synonyms and permanent IDs.
      Use the data in your project or <a href="/contribute/">help improve it</a>.</p>
      <form class="part-search" action="/search/" method="get" role="search">
        {icon("search")}
        <label class="visually-hidden" for="part-query">Search by part name, synonym, or ID</label>
        <input id="part-query" type="search" name="q" placeholder="Name, synonym, or ID"
          autocomplete="off" spellcheck="false" enterkeyhint="search" required>
        <kbd hidden aria-hidden="true">/</kbd>
        <button type="submit">Search</button>
        <div class="suggestions" hidden>
          <ul id="part-matches" role="listbox" aria-label="Matching parts and categories"></ul>
          <div class="search-note" role="status"></div>
        </div>
      </form>
      <div class="examples"><span>Try</span>
        <a href="/search/?q=brake+pads">Brake pads</a>
        <a href="/search/?q=coilovers">Coilovers</a>
        <a href="/search/?q=CAI">CAI</a>
      </div>
      <noscript><p>Search needs JavaScript. <a href="#categories">Browse all categories</a> instead.</p></noscript>
    </div>
    {figure}
  </div>
</section>
<section class="directory shell" id="categories" aria-labelledby="browse-title">
  <div class="section-intro">
    <h2 id="browse-title">Browse by category</h2>
    <a class="text-link" href="/explorer/">Open explorer {icon("arrow")}</a>
  </div>
  <ul class="category-list">{"".join(map(category_link, families))}</ul>
  <div class="other-directories">
    <span>Also explore</span>
    <a href="/vehicles/">{context["vehicles"]:,} vehicles {icon("arrow")}</a>
    <a href="/brands/">{context["brands"]:,} brands {icon("arrow")}</a>
  </div>
</section>
<div class="project-band"><div class="shell project-grid">
  <section aria-labelledby="use-title">
    {icon("data")}<h2 id="use-title">Use the data</h2>
    <p>Download names, category paths, and Shopify and Google mappings as JSON.
    <a href="/license/">Credit FR SPORT</a> when you share the data.</p>
    <div><a class="text-link" href="/releases/#downloads">Download JSON {icon("download")}</a>
    <a class="text-link" href="/guide/">Read the guide {icon("arrow")}</a></div>
  </section>
  <section aria-labelledby="contribute-title">
    {icon("branch")}<h2 id="contribute-title">Improve the taxonomy</h2>
    <p>Know another name for a part? Open a GitHub issue to suggest a term or correct a category. No code required.</p>
    <div><a class="text-link" href="/contribute/">Suggest a change {icon("arrow")}</a>
    <a class="text-link" href="{REPO}/blob/main/CONTRIBUTING.md">Contributor guide {icon("external")}</a></div>
  </section>
</div></div>
<script type="module" src="/assets/home-search.js"></script>
"""


def reading_page(slug, title, description, article):
    links = []
    for section, label in GUIDES.items():
        current = ' aria-current="page"' if slug == section else ""
        links.append(f'<a href="/{section}/"{current}>{escape(label)}</a>')
    return f"""
<div class="reading shell">
  <div class="reading-heading"><a class="back" href="/">← Taxonomy home</a>
  <h1>{escape(title)}</h1><p>{escape(description)}</p></div>
  <article class="prose" aria-label="{escape(title)}">{article}</article>
  <aside class="guide-rail"><nav aria-label="Project guides"><h2>Project guides</h2>{"".join(links)}</nav></aside>
</div>"""
