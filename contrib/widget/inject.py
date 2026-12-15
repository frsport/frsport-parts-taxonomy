#!/usr/bin/env python3
"""Post-build hook: add the suggestion widget to the built static site (./site). Idempotent. No network.
Run after `python3 scripts/build_site.py` (build_site.py calls it automatically when this file exists).
- copies contrib/widget/suggest.js to site/suggest.js
- creates site/suggest/index.html and loads its email form assets only there
- adds <script src="/suggest.js" defer> before </body> in every site/**/*.html
Touches nothing outside site/."""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SITE = ROOT / 'site'
TAG = '<script src="/suggest.js" defer></script>'
if not SITE.is_dir():
    sys.exit('site/ missing: run scripts/build_site.py first')
shutil.copy(pathlib.Path(__file__).with_name('suggest.js'), SITE / 'suggest.js')
(SITE / 'assets').mkdir(exist_ok=True)
for name in ('suggest.css', 'suggest-form.js'):
    shutil.copy(pathlib.Path(__file__).with_name(name), SITE / 'assets' / name)

MAIN = """<div class="suggest-page shell">
  <div class="suggest-intro">
    <a href="/" class="back">← Taxonomy home</a>
    <h1>Suggest a change</h1>
    <p>Verify your email to suggest a name, add a part, or correct a record. No GitHub account needed.</p>
  </div>
  <div class="suggest-layout">
    <section id="frs-suggest" aria-label="Email contribution">
      <p id="suggest-target" hidden></p>
      <ol class="suggest-steps" hidden><li>Email</li><li>Verify</li><li>Suggest</li></ol>
      <p id="suggest-loading" hidden>Loading the email form…</p>
      <noscript>Enable JavaScript to contribute by email, or use the GitHub links below.</noscript>
      <form id="email-form" method="post" hidden>
        <h2 tabindex="-1">Start with your email</h2>
        <p>We’ll send a six-digit code. We store your verified email privately.</p>
        <label for="suggest-email">Email address</label>
        <input id="suggest-email" name="email" type="email" autocomplete="email" maxlength="254" required>
        <div id="suggest-check"></div>
        <div class="suggest-actions">
          <button type="submit">Email me a code</button>
          <button type="button" class="plain" id="use-code" hidden>Use the code I have</button>
        </div>
        <p class="session-note">This browser stays signed in for 30 days. Sign out on shared devices.</p>
      </form>
      <form id="code-form" method="post" hidden>
        <h2 tabindex="-1">Check your inbox</h2>
        <p>Enter the code we sent to <strong id="code-recipient"></strong>. It expires in 10 minutes.</p>
        <label for="suggest-code">Six-digit code</label>
        <input id="suggest-code" name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required>
        <div class="suggest-actions">
          <button type="submit">Verify email</button>
          <button type="button" class="plain" id="change-email">Change email or resend</button>
        </div>
      </form>
      <form id="proposal-form" method="post" hidden>
        <h2 tabindex="-1">Your suggestion</h2>
        <p class="signed-in">Verified <span id="verified-account"></span>
          <button type="button" class="plain" id="sign-out">Sign out</button>
        </p>
        <label for="suggest-type">What would you like to change?</label>
        <select id="suggest-type" name="type">
          <option value="new_term">Add a part type</option>
          <option value="synonym">Add another name</option>
          <option value="rename">Correct a name</option>
          <option value="move">Change a category</option>
          <option value="mapping_fix">Correct a Shopify or Google mapping</option>
          <option value="vehicle">Add or correct a vehicle</option>
          <option value="brand">Add or correct a brand</option>
          <option value="attribute">Change a product attribute</option>
          <option value="part_vehicle_link">Correct a part and vehicle link</option>
          <option value="combined">Add a part, vehicle, and link</option>
          <option value="missing_term">Add a part with a product example</option>
          <option value="other">Something else</option>
        </select>
        <label for="suggest-id">Record ID <span id="id-requirement">(optional)</span></label>
        <input id="suggest-id" name="term_id" placeholder="FRS-T-0019" maxlength="20" autocomplete="off" spellcheck="false">
        <div id="missing-fields" hidden>
          <label for="suggest-name">Proposed part name</label>
          <input id="suggest-name" name="proposed_name" maxlength="80">
          <p>Include a public product title or SKU to help identify the part.</p>
          <label for="product-title">Product title</label>
          <input id="product-title" name="product_title" maxlength="200">
          <label for="product-sku">Product SKU</label>
          <input id="product-sku" name="product_sku" maxlength="80">
        </div>
        <label for="suggest-text">Describe the change</label>
        <textarea id="suggest-text" name="proposal" rows="4" minlength="10" maxlength="2000" aria-describedby="suggest-privacy" required></textarea>
        <label for="suggest-link">Public example link <span>(optional)</span></label>
        <input id="suggest-link" name="evidence_url" type="url" placeholder="https://" maxlength="500">
        <input name="website" type="text" class="suggest-trap" tabindex="-1" aria-hidden="true" autocomplete="off">
        <p id="suggest-privacy">Your suggestion and link may appear publicly on GitHub. Leave out personal information and licensed catalog data.
          You contribute data under <a href="/license/">CC BY 4.0</a>.</p>
        <button type="submit">Send suggestion</button>
      </form>
      <div id="suggest-sent" hidden>
        <h2 tabindex="-1">Thanks for contributing!</h2>
        <p>We received your suggestion. A maintainer will review it before any change goes live.</p>
        <p id="suggest-reference"></p>
        <a id="suggest-issue" hidden>View the issue on GitHub</a>
        <div class="suggest-actions"><button type="button" id="another-suggestion">Suggest another change</button>
          <button type="button" id="finish" class="plain">Sign out</button></div>
      </div>
      <p id="suggest-status" role="status" aria-live="polite"></p>
      <button id="suggest-retry" type="button" class="plain" hidden>Try again</button>
    </section>
    <aside aria-label="Contribution help">
      <h2>What helps reviewers</h2>
      <p><a href="/search/">Look up the part</a> and include its ID if you know it.</p>
      <p>Explain what you would change in your own words. A public example helps.</p>
      <a href="/contribute/">Read the contributor guide</a>
      <h2>Prefer GitHub?</h2>
      <ul>
        <li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new?template=new-term.md">Suggest a missing part</a></li>
        <li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new?template=synonym-or-rename.md">Add a synonym or correct a name</a></li>
        <li><a href="https://github.com/frsport/frsport-parts-taxonomy/issues/new">Report another issue</a></li>
      </ul>
    </aside>
  </div>
</div>"""
base = SITE / 'about' / 'index.html'
if base.exists():
    h = base.read_text()
    h = re.sub(r'<title>.*?</title>', '<title>Suggest a change | FR SPORT Parts Taxonomy</title>', h, count=1, flags=re.S)
    h, n = re.subn(r'<main\b[^>]*>.*?</main>', lambda m: '<main id="main-content" tabindex="-1" class="reading-page suggestion">' + MAIN + '</main>', h, count=1, flags=re.S)
    if n == 0:
        h = None
else:
    h = None
if h is None:
    h = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Suggest a change | FR SPORT Parts Taxonomy</title><link rel="stylesheet" href="/style.css"></head><body>'
         '<main class="reading-page suggestion">' + MAIN + '</main></body></html>')
h = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="Suggest a change to the FR SPORT Parts Taxonomy.">', h, count=1)
h = h.replace('<head>', '<head><meta name="robots" content="noindex">', 1)
h = h.replace('</head>', '<link rel="stylesheet" href="/assets/suggest.css"><script src="/assets/suggest-form.js" defer></script></head>', 1)
h = h.replace(' aria-current="page"', '')
(SITE / 'suggest').mkdir(exist_ok=True)
(SITE / 'suggest' / 'index.html').write_text(h)

n = 0
for p in SITE.rglob('*.html'):
    s = p.read_text()
    if TAG in s or '</body>' not in s:
        continue
    p.write_text(s.replace('</body>', TAG + '</body>', 1))
    n += 1
print(f'contrib: suggest widget added to {n} pages')
