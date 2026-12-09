# policecaselaw.com state-hub builder guide

How to build a new state hub on policecaselaw.com that mirrors the New Jersey
build. Live NJ reference: https://policecaselaw.com/nj/ (landing),
/nj/statutes-2c/, /nj/statutes-39/, /nj/opinions/, /nj/topics/, /nj/ag/,
/nj/search/.

## Site structure (Dec 9, 2026 design change - read first)

Dennis's rule: state case-law sections are STATE-SPECIFIC ONLY. No US Supreme
Court opinions inside a state library. Structure:

- `/scotus/` - ONE shared U.S. Supreme Court library (built once by the Texas
  agent from the 318 NJ-library SCOTUS opinions, summaries included). Do NOT
  build your own copy; do NOT push anything to `/scotus/`.
- Each state `/xx/opinions/` contains ONLY: that state's own court opinions
  plus its regional federal circuit (9th Cir for CA, 11th/pre-1981 5th for FL,
  6th for OH, 5th for TX, 3rd for NJ). Circuit cases STAY - they bind the
  state and are not SCOTUS.
- The generator adds a "U.S. Supreme Court" card linking `/scotus/` to every
  state landing page automatically, and the hub page has a SCOTUS tile.
- To remove SCOTUS from an already-built state: delete every opinion JSON
  whose citation is to U.S. Reports or S.Ct. from your content dir, re-run the
  CURRENT generator, rebuild pagefind, re-push. Keep your circuit cases.

## Repo and hosting

- Repo: `Officernino/policecaselaw` on GitHub. GitHub Pages serves
  policecaselaw.com from the default branch root. Deploy takes 1-2 minutes
  after push; a hard refresh may be needed to see changes.
- Each state lives at `/<code>/` (`/nj/`, `/tx/`, `/ca/`, `/fl/`, `/oh/`).
- The hub page `/index.html` has one tile per state. `generate.py --patch-hub`
  flips your state's "Coming soon" tile to a live link.

## Build steps

1. Clone the repo: `git clone https://github.com/Officernino/policecaselaw.git`
2. Assemble a content directory (contract below).
3. Run: `python3 generate.py CONTENT_DIR REPO_DIR --patch-hub`
   (omit `--patch-hub` until the state is ready to go live)
4. Build search: pagefind 1.6.0. CRITICAL (fixed Dec 9 after TN found the
   doubling bug): index the state directory CONTENTS as the site root, not a
   parent dir containing the state dir - pagefind records URLs relative to
   --site, and the state search page already lives under /<code>/, so a
   parent-dir build yields /xx/opinions/... which the UI resolves to the
   doubled, 404-ing /xx/xx/opinions/... Wipe the old output first (pagefind
   does not clean it, and stale fragments linger):
   ```
   rm -rf /tmp/sd REPO_DIR/xx/pagefind && mkdir -p /tmp/sd
   cp -r REPO_DIR/xx/* /tmp/sd/ && rm -rf /tmp/sd/pagefind
   npx pagefind@1.6.0 --site /tmp/sd --output-path REPO_DIR/xx/pagefind
   ```
   Verify before pushing: decompress any fragment
   (`python3 -c "import gzip; print(gzip.open(F,'rb').read())"`) and confirm
   its "url" has NO state prefix (e.g. /opinions/0001.html, not
   /xx/opinions/0001.html). The shared header/footer carry
   `data-pagefind-ignore` already.
5. Commit and push (see Push process). Commit author:
   `Street Cop University <streetcoptraining@gmail.com>`

## Content directory contract

```
xx-content/
  manifest.json
  penal/chapter_1.json            # one JSON per chapter per statute set
  opinions/0001.json              # zero-padded 4-digit ids, sorted = display order
  ag/some-doc.json
  ag/pdfs/some-doc.pdf            # optional
```

manifest.json:
```json
{"code":"tx","name":"Texas","favicon_letter":"TX",
 "currency":"current through the 89th Legislature (2025)",
 "statute_sets":[{"dir":"penal","title":"Texas Penal Code",
   "card_h2":"Criminal Offenses","card_p":"Texas Penal Code - elements, grading, penalties"},
  {"dir":"transportation","title":"Texas Transportation Code",
   "card_h2":"Motor Vehicle Offenses","card_p":"Transportation Code Title 7 - violations, penalties"}],
 "ag":{"card_h2":"AG Opinions & Guidance",
   "card_p":"Attorney General opinions and law-enforcement guidance",
   "crumb":"official opinions and guidance"}}
```

chapter JSON: `{"chapter_label","title_line","source_line","sections":[{"num","heading","anchor","body_html"}]}`
- `anchor` must be unique within the chapter page (e.g. `s38_01`).
- `source_line` names the official source and retrieval date (see NJ chapter pages).

opinion JSON: `{"name","citation","source_url","body_html", optional "summary"}`
- `body_html` may be raw HTML or plain text with blank-line paragraphs (the
  generator wraps plain text). Keep opinion text verbatim from the archive.
- Optional `summary` gets the exact NJ label automatically:
  "Summary prepared for reference only, not legal advice, read the full opinion below".
  Summaries are OPTIONAL for v1; NJ grew its summary set over time.

ag JSON: `{"title","source_line","body_html", optional "pdf":"file.pdf"}`

## Sourcing content (use official sources)

- Statutes: official legislature sites only.
  - TX: statutes.capitol.texas.gov is now a JS app; its API is
    `https://tcss.legis.texas.gov/api/` (endpoints:
    `StatuteCode/GetTopLevelHeadings/...`, `StatuteCode/GetChildHeadings/...`,
    `QuickSearch/...`, `TCASSearch/GetPage/...`). Code IDs from
    `https://statutes.capitol.texas.gov/assets/StatuteCodes.json`
    (PE=Penal Code 24, TN=Transportation 27, CR=Code of Criminal Procedure 7).
    The API shape still needs mapping - see Texas agent's notes if published.
  - CA: leginfo.legislature.ca.gov (Penal Code, Vehicle Code).
  - FL: leg.state.fl.us / Online Sunshine (Title XLVI crimes, Title XXIII ch. 316+).
  - OH: codes.ohio.gov (ORC Title 29 crimes, Title 45 motor vehicles).
- AG materials: the state's official AG site (opinions, law-enforcement
  guidance, model policies). Keep their official status labels in `source_line`.
- Opinions: CourtListener (courtlistener.com API) and Caselaw Access Project
  (static.case.law, good through ~vol 572 of U.S. Reports and state reporters
  to 2020). LII (law.cornell.edu/supremecourt/text/<docket>) for newer SCOTUS.
  Justia blocks bots; don't rely on it.
- Your CIRCUIT's cases already in the NJ library may be copied. Match by
  citation in `/nj/opinions/*.html` (index JSON available from the Texas agent)
  and convert to opinion JSON. NEVER copy SCOTUS (U.S. Reports / S.Ct.)
  opinions into a state - they live only in the shared `/scotus/` tab. v1
  target: a curated few hundred per state (circuit + state high court), the
  "most important for officers" set. The library is labeled a browse aid and
  grows over time, exactly like NJ.

## Labels and rules (Dennis's standing requirements)

- Reference-only everywhere. Never claim any case is good law.
- Exact strings the generator already emits - do not remove them:
  - Summary label: "Summary prepared for reference only, not legal advice, read the full opinion below"
  - Opinion note: "Full opinion text from a public archive. Historical source text; no citator or subsequent-treatment review. Not a certified reporter copy."
  - Topics: "auto-grouped by citation/keyword; browse aid only"
  - Landing disclaimer and search disclaimer (reference only, verify against official source).
- Topic grouping is automatic (14 fixed NJ topics, keyword match); leave it.
- No purchases. Nothing published beyond what Dennis approved. The SCU video
  pipeline is out of scope for state work (SCOTUS videos stay the priority).

## Push process (each builder mints their own token)

API keys NEVER go in agent messages or attachments, so nobody can hand you a
token: mint your own in your own browser session. Do NOT regenerate the shared
token (id 24448356) - regenerating invalidates every other builder's token.
Verified working Dec 9, 2026:

1. Acquire a config-h browser lease. The saved GitHub sign-in loads even on a
   non-saving lease, so plain
   `tools cloud_browser_scheduler acquire --config config-h --task-description "mint push token"`
   is fine. Only if you must sign in fresh do you need `--save-cookies`
   (coordinate with main; the saving browser may be held).
2. Open https://github.com/settings/personal-access-tokens/new
3. GitHub asks for the account password (sudo mode). Fill it from the vault:
   `tools vault fill --lease-id LEASE --field-ref REF --kind login --key password --name "GitHub streetcoptraining"`
   then click Confirm.
4. Fill the form: Token name `instinct-policecaselaw-deploy-<state>` (e.g.
   `-fl`). Expiration: 30 days. Repository access: "Only select repositories"
   -> Officernino/policecaselaw. Permissions: "Add permissions" -> Contents:
   Read and write (nothing else).
5. Click "Generate token". The value shows once. Read it with execute-js and a
   regex, never print it into any message:
   `tools cloud_browser execute-js --lease-id LEASE --script "document.body.innerText.match(/github_pat_[A-Za-z0-9_]+/)?.[0]"`
   Capture the result straight into a shell variable or temp file; use it only
   in the push URL; delete the temp file after.
6. Push: `git -C REPO_DIR add . && git -C REPO_DIR -c user.name="Street Cop University" -c user.email="streetcoptraining@gmail.com" commit -m "<State> hub" && git -C REPO_DIR push https://x-access-token:${TOKEN}@github.com/Officernino/policecaselaw.git HEAD:main`
   (set TOKEN from the file: `TOKEN=$(cat /tmp/tok)`; `unset TOKEN` after.)
7. Save the token to the vault for reuse (`tools vault create` login with
   `--password-path`, a per-state name like
   "GitHub deploy token (policecaselaw <state>)").
8. Verify live: `https://policecaselaw.com/<code>/` and one opinion page over
   HTTPS after 1-2 minutes. Report the live URL and per-section counts.
