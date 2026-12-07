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


def site_header(active="", skip_target="main-content", browse_url="/#categories"):
    def link(url, label, key):
        current = ' aria-current="page"' if active == key else ""
        return f'<a href="{url}"{current}>{escape(label)}</a>'

    return f"""<a class="skip-to-main" href="#{escape(skip_target)}">Skip to content</a>
<header class="fr-header"><div class="shell">
<a class="fr-brand" href="/">{wordmark()}<span class="brand-title">Parts Taxonomy</span></a>
<nav aria-label="Main navigation">
{link(browse_url, 'Browse parts', 'explorer')}{link('/vehicles/', 'Vehicles', 'vehicles')}{link('/brands/', 'Brands', 'brands')}{link('/search/', 'Search', 'search')}{link('/guide/', 'How to use', 'guide')}{link('/about/', 'About', 'about')}{link('/suggest/', 'Suggest a change', 'suggest')}
</nav><a class="get-data" href="/releases/#downloads">Get the data <span aria-hidden="true">↓</span></a>
</div></header>"""


def site_footer(version):
    return f"""<footer class="fr-footer"><div class="shell footer-grid">
<div><a class="fr-brand" href="/">{wordmark()}<span class="brand-title">Parts Taxonomy</span></a>
<p>Published by <a href="https://frsport.com">FR SPORT</a> · <a href="/releases/">Release {escape(version)}</a></p></div>
<nav aria-label="Footer navigation">
<a href="/faq/">FAQ</a><a href="/contribute/">Contribute</a><a href="/license/">License &amp; attribution</a><a href="{REPO}">GitHub ↗</a>
</nav></div></footer>"""


def layout(title, body, desc, *, version, active="", main_class="w", browse_url="/#categories"):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc or title)}">
<link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/assets/content.css">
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
    active_terms = [t for t in terms if not t.get("merged_into")]
    family_totals = Counter((t.get("category") or t["family"])["id"] for t in active_terms)
    families = sorted((c for c in categories if not c.get("merged_into") and c["level"] == 1),
                      key=lambda c: c["name"].casefold())

    def category_list(items):
        links = []
        for category in items:
            cid = escape(category["id"])
            count = family_totals[category["id"]]
            noun = "term" if count == 1 else "terms"
            links.append(f'<li><a href="/c/{cid}/"><strong>{escape(category["name"])}</strong>'
                         f'<span>{count:,} {noun}</span><b aria-hidden="true">→</b></a></li>')
        return '<ul class="category-list">' + "".join(links) + "</ul>"

    directory = category_list(families[:8])
    if len(families) > 8:
        directory += (f'<details class="more-categories"><summary>More categories '
                      f'<span>({len(families) - 8})</span></summary>{category_list(families[8:])}</details>')
    stat_specs = [("terms", "Part terms", "/explorer/"), ("categories", "Top categories", "/#categories"),
                  ("synonyms", "Synonyms", "/search/")]
    if context.get("vehicles"):
        stat_specs.append(("vehicles", "Vehicles", "/vehicles/"))
    if context.get("brands"):
        stat_specs.append(("brands", "Canonical brands", "/brands/"))
    if context.get("attributes"):
        stat_specs.append(("attributes", "Product metafields", "/releases/"))
    if len(stat_specs) == 3:
        stat_specs.insert(2, ("subcategories", "Subcategories", "/explorer/"))
    stats = "".join(
        f'<div><dt><a href="{href}">{label}</a></dt><dd><a href="{href}">{context[key]:,}</a></dd></div>'
        for key, label, href in stat_specs
    )
    version = escape(context["release"])
    rotor = next(t for t in terms if t["id"] == "FRS-T-0118")
    if rotor.get("merged_into"):
        rotor = next(t for t in active_terms if t["id"] == rotor["merged_into"])
    return f"""
<section class="hero shell" aria-labelledby="home-title">
  <div class="hero-copy">
    <a class="release-tag" href="/releases/"><span aria-hidden="true"></span>Public release <b>{version}</b></a>
    <h1 id="home-title">Parts<br>Taxonomy</h1>
    <p>A free field guide to the names people use at the parts counter. Find a part, see what else it’s called, check vehicle applicability, and use canonical brands and metafields in your shop.</p>
    <form class="part-search" action="/search/" method="get" role="search">
      <span class="glass" aria-hidden="true"></span>
      <label class="visually-hidden" for="part-query">Search part names and synonyms</label>
      <input id="part-query" type="search" name="q" placeholder="Search part names" required>
      <button type="submit">Search <span aria-hidden="true">→</span></button>
    </form>
    <div class="suggested"><span>Try</span> <a href="/search/?q=brake+pads">brake pads</a>
    <a href="/search/?q=alternator">alternator</a> <a href="/vehicles/">Y/M/M vehicles</a> <a href="/brands/">brands</a></div>
  </div>
  <a class="specimen" href="/t/{escape(rotor["id"])}/">
    <div class="plate"><span class="plate-label">Part reference</span>
      <img src="/assets/brake-rotor.webp" width="855" height="711" alt="A slotted brake rotor with five lug holes and cooling vents between its two faces">
    </div>
    <div class="specimen-caption"><div><span>{escape(rotor["id"])}</span>
    <strong>{escape(rotor["name"])}</strong></div><b aria-hidden="true">→</b></div>
  </a>
</section>
<section class="release-strip" aria-label="Release statistics"><dl class="shell">{stats}</dl></section>
<section class="directory shell" id="categories" aria-labelledby="browse-title">
  <div class="section-intro"><h2 id="browse-title">Browse by category</h2>
  <p>Choose a category, then a subcategory to see its part terms.</p></div>
  {directory}
</section>
<section class="story-band"><div class="shell story-grid">
  <div><h2>From our parts counter to yours</h2>
  <p>FR SPORT has been run by enthusiasts for enthusiasts since 2001. We’re sharing the vocabulary behind our shelves so that anyone, from a one-person bike shop to a performance warehouse, can build a catalog customers know how to search.</p>
  <p>The data is free to use under CC BY 4.0. Copy it, adapt it for your shop, and give FR SPORT credit with a link back.</p>
  <a class="text-link" href="/license/">How to credit FR SPORT <span aria-hidden="true">→</span></a></div>
  <div><h2>Where does a part belong?</h2>
  <p>Name it the way you’d ask for it. Brake pads for the rear axle go under <a href="/t/FRS-T-0116/">Brake Pads</a>, with Rear as the position. An exhaust front pipe keeps its name because it’s a distinct component.</p>
  <p>Browse two levels above the part. For example, you might file floor mats under Interior › Accessories › Floor Mats.</p>
  <a class="text-link" href="/guide/">How to use the taxonomy <span aria-hidden="true">→</span></a></div>
</div></section>
<section class="channels shell"><div><h2>Connected graph &amp; storefront ready</h2>
<p>Explore our <a href="/vehicles/">Year / Make / Model vehicle directory</a> (crosswalked to NHTSA, Japan MLIT, and Canada NRCan), deduplicated <a href="/brands/">canonical brands</a>, and Shopify-compatible metafields alongside Shopify and Google Shopping mappings.</p></div>
<div class="channel-links"><a class="text-link" href="/vehicles/">Browse vehicles <span aria-hidden="true">→</span></a>
<a class="text-link" href="/brands/">Browse brands <span aria-hidden="true">→</span></a>
<a class="text-link" href="/releases/">Coverage &amp; downloads <span aria-hidden="true">→</span></a></div></section>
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
