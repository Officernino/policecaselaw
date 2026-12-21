#!/usr/bin/env python3
"""policecaselaw.com state-hub generator.

Builds one state's full hub (landing, statutes, case law, topics, AG, search)
from a normalized content directory, mirroring the NJ build's exact markup,
styling and labels. See BUILDER_GUIDE.md.

Usage:
    python3 generate.py CONTENT_DIR REPO_DIR [--patch-hub]

CONTENT_DIR layout:
    manifest.json                 state metadata (see below)
    <statute_dir>/chapter_*.json  {"chapter_label": "...", "title_line": "...",
                                   "source_line": "...",
                                   "sections": [{"num","heading","anchor","body_html"}]}
    opinions/NNNN.json            {"name","citation","source_url","body_html",
                                   optional "summary"}
    ag/<slug>.json                {"title","source_line","body_html",
                                   optional "pdf": "file.pdf"}
    ag/pdfs/<file.pdf>            optional PDFs referenced by ag docs

manifest.json:
    {"code": "tx", "name": "Texas", "favicon_letter": "TX",
     "currency": "current through ...",   # shown on landing + statute index
     "statute_sets": [{"dir": "penal", "title": "Texas Penal Code",
                       "card_h2": "Criminal Offenses",
                       "card_p": "Texas Penal Code - elements, grading, penalties"}],
     "ag": {"card_h2": "AG Opinions & Guidance",
            "card_p": "...", "crumb": "official opinions and guidance"}}

REPO_DIR is a local clone of Officernino/policecaselaw. Pages are written to
REPO_DIR/<code>/. --patch-hub also flips the state tile on the repo hub page.
"""
import json, os, re, sys, html, glob, shutil

CSS_LANDING = ':root{--bg:#0a1730; --card:#10224a; --card-hover:#16295a; --line:#2a3d66; --gold:#d4a02a; --gold-dim:#8a6a1e; --text:#f2f2f4; --muted:#9a9ba3}\n  *{margin:0;padding:0;box-sizing:border-box}\n  body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.5;-webkit-font-smoothing:antialiased}\n  .wrap{max-width:720px;margin:0 auto;padding:0 20px}\n  header{padding:56px 0 28px}\n  .kicker{color:var(--gold);font-size:11px;letter-spacing:.22em;text-transform:uppercase;font-weight:600}\n  h1{font-size:34px;font-weight:800;letter-spacing:-.02em;margin:10px 0 6px}\n  .sub{color:var(--muted);font-size:15px}\n  .current{display:inline-block;margin-top:14px;padding:4px 12px;border:1px solid var(--gold-dim);border-radius:999px;color:var(--gold);font-size:12px;font-weight:600}\n  section{padding:18px 0}\n  .search{display:flex;gap:10px;margin:8px 0 4px}\n  .search input{flex:1;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;color:var(--text);font-size:16px}\n  .search input:focus{outline:none;border-color:var(--gold-dim)}\n  .search button{background:var(--gold);color:#131313;border:none;border-radius:12px;padding:0 22px;font-weight:700;font-size:15px;cursor:pointer}\n  .cards{display:flex;flex-direction:column;gap:14px;margin-top:8px}\n  .card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;transition:background .15s;display:block;text-decoration:none;color:var(--text)}\n  .card:hover{background:var(--card-hover)}\n  .card h2{font-size:19px;font-weight:700}\n  .card p{color:var(--muted);font-size:14px;margin-top:4px}\n  .tags{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}\n  .pill{border:1px solid var(--gold-dim);color:var(--gold);border-radius:999px;padding:2px 12px;font-size:12px;font-weight:600}\n  .pill.gray{border-color:var(--line);color:var(--muted)}\n  .cta{background:var(--gold);color:#131313;text-align:center;font-weight:700;border-radius:14px;padding:16px;display:block;text-decoration:none;font-size:16px;margin-top:6px}\n  .cta:hover{filter:brightness(1.07)}\n  .note{color:var(--muted);font-size:12.5px;text-align:center;margin-top:14px}\n  .disclaimer{border-top:1px solid var(--line);margin-top:34px;padding:22px 0 10px;color:var(--muted);font-size:12.5px}\n  footer{padding:26px 0 44px;color:var(--muted);font-size:12.5px;text-align:center}\n  footer a{color:var(--muted)}\n  .status{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:13px;margin-top:10px}\n  .dot{width:8px;height:8px;border-radius:50%;background:var(--gold);display:inline-block}'
CSS_STANDARD = ':root{--bg:#0a1730;--card:#10224a;--line:#2a3d66;--gold:#d4a02a;--gold-dim:#8a6a1e;--text:#f2f2f4;--muted:#9a9ba3}\n*{margin:0;padding:0;box-sizing:border-box}\nbody{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.55;-webkit-font-smoothing:antialiased}\n.wrap{max-width:760px;margin:0 auto;padding:0 20px 60px}\na{color:var(--gold)}\nheader{padding:36px 0 18px;border-bottom:1px solid var(--line);margin-bottom:22px}\n.kicker{color:var(--gold);font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:600}\nh1{font-size:26px;font-weight:800;margin:8px 0 4px}\n.crumb{color:var(--muted);font-size:13px;margin-top:6px}\n.crumb a{color:var(--muted)}\nh2{font-size:19px;margin:26px 0 8px;color:var(--gold)}\n.sec{border-top:1px solid var(--line);padding:14px 0}\n.sec h2{margin:0 0 6px}\n.body p{margin:16px 0;font-size:15px;white-space:pre-wrap}\n.meta{color:var(--muted);font-size:13px;margin:4px 0}\nol.list{list-style:none}\nol.list li{padding:8px 0;border-bottom:1px solid var(--line);font-size:15px}\n.searchbox{margin:14px 0}\n.sum{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:10px;padding:14px 16px;margin:16px 0;font-size:15px}\n.sumlabel{color:var(--gold);font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weight:600;margin-bottom:8px}\n.disc{border-top:1px solid var(--line);margin-top:30px;padding-top:14px;color:var(--muted);font-size:12.5px}\n.home{display:inline-block;margin-bottom:14px;color:var(--muted);font-size:13px;text-decoration:none}\n.home:hover{color:var(--gold)}'
CSS_SEARCH = ':root{--bg:#0a1730;--card:#10224a;--line:#2a3d66;--gold:#d4a02a;--gold-dim:#8a6a1e;--text:#f2f2f4;--muted:#9a9ba3}\n*{margin:0;padding:0;box-sizing:border-box}\nbody{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.55}\n.wrap{max-width:760px;margin:0 auto;padding:0 20px 60px}\na{color:var(--gold)}\nheader{padding:36px 0 6px}\n.kicker{color:var(--gold);font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:600}\nh1{font-size:26px;font-weight:800;margin:8px 0 4px}\n.home{display:inline-block;margin:14px 0 4px;color:var(--muted);font-size:13px;text-decoration:none}\n.home:hover{color:var(--gold)}\n.disc{border-top:1px solid var(--line);margin-top:30px;padding-top:14px;color:var(--muted);font-size:12.5px}\n/* pagefind dark theme overrides */\n:root{--pagefind-ui-scale:1;--pagefind-ui-primary:#d4a02a;--pagefind-ui-text:#f2f2f4;--pagefind-ui-background:#10224a;--pagefind-ui-border:#2a3d66;--pagefind-ui-tag:#10224a;--pagefind-ui-border-width:1px;--pagefind-ui-border-radius:12px;--pagefind-ui-font:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}\n.pagefind-ui__result-excerpt mark{color:#d4a02a;background:transparent;font-weight:700}\n.pagefind-ui__result-link{color:#d4a02a}\n.pagefind-ui__message{color:#9a9ba3}\n.pagefind-ui__filter-name{color:#9a9ba3}'

SCBAR = ('<div class="scbar" data-pagefind-ignore style="display:flex;align-items:center;'
 'justify-content:space-between;gap:12px;background:#08122a;border-bottom:4px solid #f2b705;'
 'padding:10px 20px"><a href="/" style="display:inline-block;line-height:0"><img src="/assets/logo.png" '
 'alt="Street Cop Training" width="84" height="64" style="background:#fff;border-radius:10px;'
 'padding:5px 10px;height:64px;width:auto"></a><a class="joinuni" '
 'href="https://university.streetcoptraining.com/subscribe" style="background:#f2b705;color:#08122a;'
 'font-weight:800;text-decoration:none;border-radius:10px;padding:10px 20px;font-size:14px;'
 'text-transform:uppercase;letter-spacing:.04em">Join University</a></div>')

SCFOOT = ('<div class="scfoot" data-pagefind-ignore style="background:#08122a;border-top:4px solid #f2b705;'
 'color:#fff;text-align:center;padding:18px 12px;font-size:14px;font-weight:700;letter-spacing:.06em;'
 'text-transform:uppercase;margin-top:30px">A Street Cop Training site</div>')

SUMMARY_LABEL = "Summary prepared for reference only, not legal advice, read the full opinion below"
OPINION_ARCHIVE_NOTE = ("Full opinion text from a public archive. Historical source text; "
 "no citator or subsequent-treatment review. Not a certified reporter copy.")
LANDING_DISCLAIMER = ("Reference only. Not legal advice. Statute text is provided for reference; "
 "it may be incomplete or outdated. Opinions are reproduced from public archives and have not been "
 "checked for subsequent treatment; AG documents carry their official status labels. Verify current law, effective dates and later treatment against "
 "authoritative sources before relying on any entry.")
SEARCH_DISCLAIMER = ("Reference only. Not legal advice. Results link to statute snapshots, full "
 "opinion texts from public archives, and official AG documents. Verify current law, effective dates and later treatment against authoritative "
 "sources before relying on any entry.")

TOPICS = [
    ("warrants", "Search Warrants", ["warrant", "search"]),
    ("terry", "Stops & Frisks (Terry)", ["terry", "frisk", "stop and frisk", "reasonable suspicion"]),
    ("auto", "Vehicle Stops & Automobile Exception", ["vehicle", "automobile", "traffic stop", "car ", "car.", "motorist", "automobile exception"]),
    ("consent", "Consent Searches", ["consent"]),
    ("dwi", "DWI & Refusals", ["dwi", "dui", "intoxicat", "drunk", "blood draw", "breath", "refusal"]),
    ("exigency", "Exigency & Emergency Aid", ["exigen", "emergency aid", "hot pursuit"]),
    ("plainview", "Plain View & Plain Feel", ["plain view", "plain feel", "plain sight"]),
    ("arrest", "Arrest & Probable Cause", ["arrest", "probable cause"]),
    ("drugs", "Drugs & K-9", ["narcotic", "drug", "marijuana", "controlled substance", "cocaine", "heroin", "canine", "k-9", "k9"]),
    ("weapons", "Weapons", ["weapon", "firearm", "gun", "pistol"]),
    ("resisting", "Resisting & Obstruction", ["resisting", "obstruct", "eluding", "fleeing"]),
    ("dv", "Domestic Violence", ["domestic violence", "domestic"]),
    ("identification", "Identification & Eyewitness", ["identification", "lineup", "show-up", "eyewitness", "identify"]),
    ("miranda", "Miranda & Interrogation", ["miranda", "interrogat", "confess", "custodial"]),
]

def esc(s): return html.escape(str(s), quote=False)

def page_head(title, css, extra=""):
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f'<title>{title}</title>\n<style>{css}</style>{extra}</head><body>')

def home_link(code, name):
    if code == "scotus":
        return '<a class="home" href="/scotus/" data-pagefind-ignore>&larr; U.S. Supreme Court Library</a>'
    return f'<a class="home" href="/{code}/" data-pagefind-ignore>&larr; State Law Guides: {esc(name)}</a>'

def classify(text):
    t = text.lower()
    return [slug for slug, _, kws in TOPICS if any(k in t for k in kws)]

def build(content_dir, repo_dir, patch_hub=False):
    man = json.load(open(os.path.join(content_dir, "manifest.json")))
    code, name = man["code"], man["name"]
    out = os.path.join(repo_dir, code)
    os.makedirs(out, exist_ok=True)

    # ---------- opinions ----------
    ops = []
    opin_dir = os.path.join(content_dir, "opinions")
    if os.path.isdir(opin_dir):
        for fn in sorted(glob.glob(os.path.join(opin_dir, "*.json"))):
            d = json.load(open(fn))
            d["_id"] = os.path.splitext(os.path.basename(fn))[0]
            ops.append(d)
    op_topics = {}
    for d in ops:
        hay = d["name"] + " " + d.get("citation", "") + " " + re.sub("<.*?>", " ", d.get("body_html", ""))[:6000] + " " + d.get("summary", "")
        op_topics[d["_id"]] = classify(hay)

    odir = os.path.join(out, "opinions")
    os.makedirs(odir, exist_ok=True)
    for d in ops:
        tops = op_topics[d["_id"]]
        parts = [page_head(f'{esc(d["name"])} | {code.upper()} Case Law Reference', CSS_STANDARD), SCBAR,
                 '<div class="wrap">', home_link(code, name),
                 f'<header data-pagefind-ignore><h1>{esc(d["name"])}</h1><div class="crumb">'
                 f'<a href="/{code}/opinions/">Case Law Library</a> &middot; {esc(d.get("citation",""))}</div></header>\n'
                 f'<h2>{esc(d["name"])}</h2>\n<div class="meta">{esc(d.get("citation",""))}</div>']
        if d.get("summary"):
            parts.append(f'<div class="sum"><div class="sumlabel">{SUMMARY_LABEL}</div>{esc(d["summary"])}</div>')
        if tops:
            links = ", ".join(f'<a href="/{code}/topics/{s}.html">{esc(dict((s2,t2) for s2,t2,_ in TOPICS)[s])}</a>' for s in tops)
            parts.append(f'<div class="meta" data-pagefind-ignore>Filed under: {links} (auto-grouped by citation/keyword; browse aid only)</div>')
        if d.get("source_url"):
            parts.append(f'<div class="meta">Source: <a href="{d["source_url"]}">{d["source_url"]}</a></div>')
        parts.append(f'<div class="meta" data-pagefind-ignore>{OPINION_ARCHIVE_NOTE}</div>')
        body = d.get("body_html", "")
        if not body.strip().startswith("<"):
            body = "".join(f"<p>{esc(p)}</p>\n" for p in body.split("\n\n") if p.strip())
        parts.append(f'<div class="body">{body}</div>')
        parts.append('</div>' + SCFOOT + '</body>\n</html>\n')
        open(os.path.join(odir, d["_id"] + ".html"), "w").write("\n".join(parts))

    items = "".join(f'<li><a href="/{code}/opinions/{d["_id"]}.html">{esc(d["name"])}</a> '
                    f'<span class="meta">{esc(d.get("citation",""))}</span></li>\n' for d in ops)
    open(os.path.join(odir, "index.html"), "w").write(
        page_head(f'Case Law Library | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
        '<div class="wrap">' + home_link(code, name) +
        f'<header data-pagefind-ignore><h1>Case Law Library</h1><div class="crumb">{len(ops)} full-text opinions '
        f'&middot; public archives &middot; no current-law review</div></header>\n'
        f'<ol class="list">{items}</ol>\n</div>' + SCFOOT + '</body>\n</html>\n')

    # ---------- topics ----------
    tdir = os.path.join(out, "topics")
    os.makedirs(tdir, exist_ok=True)
    used = 0
    topic_rows = []
    for slug, ttitle, _ in TOPICS:
        members = [d for d in ops if slug in op_topics[d["_id"]]]
        if not members:
            continue
        used += len(members)
        items = "".join(f'<li><a href="/{code}/opinions/{d["_id"]}.html">{esc(d["name"])}</a> '
                        f'<span class="meta">{esc(d.get("citation",""))}</span></li>\n' for d in members)
        open(os.path.join(tdir, slug + ".html"), "w").write(
            page_head(f'{esc(ttitle)} | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
            '<div class="wrap">' + home_link(code, name) +
            f'<header data-pagefind-ignore><h1>{esc(ttitle)}</h1><div class="crumb">{len(members)} opinions '
            f'&middot; auto-grouped by citation/keyword; browse aid only, not a complete or reviewed set</div></header>\n'
            f'<ol class="list">{items}</ol>\n</div>' + SCFOOT + '</body>\n</html>\n')
        topic_rows.append((slug, ttitle, len(members)))
    titems = "".join(f'<li><a href="/{code}/topics/{s}.html">{esc(t2)}</a> <span class="meta">{n} opinions</span></li>\n'
                     for s, t2, n in sorted(topic_rows, key=lambda r: -r[2]))
    open(os.path.join(tdir, "index.html"), "w").write(
        page_head(f'Browse Cases by Topic | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
        '<div class="wrap">' + home_link(code, name) +
        f'<header data-pagefind-ignore><h1>Browse Cases by Topic</h1><div class="crumb">{len(topic_rows)} topics '
        f'&middot; auto-grouped by citation/keyword; browse aid only. Everything remains in the full '
        f'<a href="/{code}/opinions/">Case Law Library</a>.</div></header>\n'
        f'<ol class="list">{titems}</ol>\n</div>' + SCFOOT + '</body>\n</html>\n')

    # ---------- statutes ----------
    stat_counts = []
    for sset in man.get("statute_sets", []):
        sdir_in = os.path.join(content_dir, sset["dir"])
        sdir = os.path.join(out, sset["dir"])
        os.makedirs(sdir, exist_ok=True)
        all_secs = []
        for fn in sorted(glob.glob(os.path.join(sdir_in, "chapter_*.json"))):
            ch = json.load(open(fn))
            chfile = os.path.basename(fn).replace(".json", ".html")
            body = [f'<h2>{esc(ch["title_line"])}</h2>',
                    f'<p>{ch["source_line"]}<br></p>']
            for s in ch["sections"]:
                all_secs.append((chfile, s))
                b = s["body_html"]
                if not b.strip().startswith("<"):
                    b = "".join(f"<p>{esc(p)}<br></p>\n" for p in b.split("\n\n") if p.strip())
                body.append(f'<h2 id="{s["anchor"]}">{esc(s["num"])} {esc(s.get("heading",""))}</h2>\n{b}')
            open(os.path.join(sdir, chfile), "w").write(
                page_head(f'{esc(sset["title"])} - {esc(ch["chapter_label"])} | {code.upper()} Case Law Reference', CSS_STANDARD) +
                SCBAR + '<div class="wrap">' + home_link(code, name) +
                f'<header data-pagefind-ignore><h1>{esc(sset["title"])} - {esc(ch["chapter_label"])}</h1>'
                f'<div class="crumb"><a href="/{code}/{sset["dir"]}/">All {esc(sset["title"])} sections</a> '
                f'&middot; {esc(ch["chapter_label"])}</div></header>\n'
                f'<div class="body">{"".join(body)}</div>\n</div>' + SCFOOT + '</body>\n</html>\n')
        items = "".join(f'<li><a href="/{code}/{sset["dir"]}/{chf}#{s["anchor"]}">{esc(s["num"])}</a> '
                        f'<span class="meta">{esc(s.get("heading",""))}</span></li>\n' for chf, s in all_secs)
        open(os.path.join(sdir, "index.html"), "w").write(
            page_head(f'{esc(sset["title"])} | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
            '<div class="wrap">' + home_link(code, name) +
            f'<header data-pagefind-ignore><h1>{esc(sset["title"])}</h1><div class="crumb">{len(all_secs)} sections '
            f'&middot; Statute snapshot, {esc(man.get("currency",""))}</div></header>\n'
            f'<ol class="list">{items}</ol>\n</div>' + SCFOOT + '</body>\n</html>\n')
        stat_counts.append((sset, len(all_secs)))

    # ---------- AG ----------
    ag_dir = os.path.join(content_dir, "ag")
    ag_docs = []
    if os.path.isdir(ag_dir):
        for fn in sorted(glob.glob(os.path.join(ag_dir, "*.json"))):
            d = json.load(open(fn))
            d["_slug"] = os.path.splitext(os.path.basename(fn))[0]
            ag_docs.append(d)
        adir = os.path.join(out, "ag")
        os.makedirs(adir, exist_ok=True)
        pdf_src = os.path.join(ag_dir, "pdfs")
        if os.path.isdir(pdf_src):
            shutil.copytree(pdf_src, os.path.join(adir, "pdfs"), dirs_exist_ok=True)
        for d in ag_docs:
            meta = d.get("source_line", "")
            if d.get("pdf"):
                meta += f' PDF: <a href="/{code}/ag/pdfs/{d["pdf"]}">{esc(d["pdf"])}</a>'
            b = d.get("body_html", "")
            if not b.strip().startswith("<"):
                b = "".join(f"<p>{esc(p)}</p>\n" for p in b.split("\n\n") if p.strip())
            open(os.path.join(adir, d["_slug"] + ".html"), "w").write(
                page_head(f'{esc(d["title"])} | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
                '<div class="wrap">' + home_link(code, name) +
                f'<header data-pagefind-ignore><h1>{esc(d["title"])}</h1><div class="crumb">'
                f'<a href="/{code}/ag/">{esc(man["ag"]["card_h2"])}</a></div></header>\n'
                f'<div class="meta">{meta}</div>\n<div class="body">{b}</div>\n</div>' + SCFOOT + '</body>\n</html>\n')
        items = "".join(f'<li><a href="/{code}/ag/{d["_slug"]}.html">{esc(d["title"])}</a>' +
                        (f' <span class="meta"><a href="/{code}/ag/pdfs/{d["pdf"]}">PDF</a></span>' if d.get("pdf") else "") +
                        '</li>\n' for d in ag_docs)
        open(os.path.join(adir, "index.html"), "w").write(
            page_head(f'{esc(man["ag"]["card_h2"])} | {code.upper()} Case Law Reference', CSS_STANDARD) + SCBAR +
            '<div class="wrap">' + home_link(code, name) +
            f'<header data-pagefind-ignore><h1>{esc(man["ag"]["card_h2"])}</h1><div class="crumb">{len(ag_docs)} documents '
            f'&middot; {esc(man["ag"].get("crumb",""))} &middot; official status labels preserved</div></header>\n'
            f'<ol class="list">{items}</ol>\n</div>' + SCFOOT + '</body>\n</html>\n')

    # ---------- search ----------
    sdir2 = os.path.join(out, "search")
    os.makedirs(sdir2, exist_ok=True)
    open(os.path.join(sdir2, "index.html"), "w").write(
        f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f'<title>Search | {code.upper()} Case Law Reference</title>\n'
        f'<link href="/{code}/pagefind/pagefind-ui.css" rel="stylesheet">\n'
        f'<style>{CSS_SEARCH}</style>\n</head>\n<body>' + SCBAR +
        f'\n<div class="wrap">\n<a class="home" href="/{code}/">&larr; State Law Guides: {esc(name)}</a>\n'
        f'<header><h1>Search the library</h1></header>\n<div id="search"></div>\n'
        f'<div class="disc">{SEARCH_DISCLAIMER}</div>\n</div>\n'
        f'<script src="/{code}/pagefind/pagefind-ui.js"></script>\n<script>\n'
        "window.addEventListener('DOMContentLoaded', () => {\n"
        '  const ui = new PagefindUI({ element: "#search", showSubResults: true, showImages: false });\n'
        "  const q = new URLSearchParams(location.search).get('q');\n"
        "  if (q) ui.triggerSearch(q);\n});\n</script>\n" + SCFOOT + '</body>\n</html>\n')

    # ---------- landing ----------
    cards = []
    for sset, n in stat_counts:
        cards.append(f'<a class="card" href="/{code}/{sset["dir"]}/">\n'
                     f'<h2>{esc(sset["card_h2"])}</h2>\n<p>{esc(sset["card_p"])}</p>\n'
                     f'<div class="tags"><span class="pill">{n} statutes</span><span class="pill gray">Statute snapshot</span></div>\n</a>')
    if ops:
        op_card_p = man.get("opinions_card_p") or f'{esc(name)} and federal opinions, full text from public archives'
        cards.append(f'<a class="card" href="/{code}/opinions/">\n<h2>Case Law Library</h2>\n'
                     f'<p>{op_card_p}</p>\n'
                     f'<div class="tags"><span class="pill">{len(ops)} opinions</span><span class="pill gray">Full text</span></div>\n</a>')
    if code != "scotus":
        cards.append('<a class="card" href="/scotus/">\n<h2>U.S. Supreme Court</h2>\n'
                     '<p>Selected Supreme Court rulings, including historic decisions, with full text and plain-English summaries. Verify current law and later treatment.</p>\n'
                     '<div class="tags"><span class="pill">Shared library</span><span class="pill gray">Full text + summaries</span></div>\n</a>')
    if topic_rows:
        cards.append(f'<a class="card" href="/{code}/topics/">\n<h2>Browse Cases by Topic</h2>\n'
                     f'<p>Miranda, Terry stops, search warrants, DWI, consent searches and more</p>\n'
                     f'<div class="tags"><span class="pill">{len(topic_rows)} topics</span><span class="pill gray">Auto-grouped</span></div>\n</a>')
    if ag_docs:
        cards.append(f'<a class="card" href="/{code}/ag/">\n<h2>{esc(man["ag"]["card_h2"])}</h2>\n'
                     f'<p>{esc(man["ag"]["card_p"])}</p>\n'
                     f'<div class="tags"><span class="pill">{len(ag_docs)} documents</span><span class="pill gray">Official</span></div>\n</a>')
    fav = ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 32\'%3E'
           f'%3Crect width=\'32\' height=\'32\' rx=\'6\' fill=\'%230d0e12\'/%3E%3Ctext x=\'16\' y=\'22\' font-family=\'Georgia,serif\' '
           f'font-size=\'14\' fill=\'%23d4a02a\' text-anchor=\'middle\'%3E{man.get("favicon_letter", code.upper())}%3C/text%3E%3C/svg%3E">')
    open(os.path.join(out, "index.html"), "w").write(
        '<!DOCTYPE html><html lang="en">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        + (f'<title>U.S. Supreme Court Case Law Library</title>\n'
           '<meta name="description" content="Landmark U.S. Supreme Court rulings for law enforcement, full text with plain-English summaries.">\n'
           '<meta property="og:title" content="U.S. Supreme Court Case Law Library">\n'
           if code == "scotus" else
           f'<title>State Law Guides: {esc(name)} Edition</title>\n'
           f'<meta name="description" content="{esc(name)} statutes, case law and AG materials for law enforcement. {esc(man.get("currency",""))}">\n'
           f'<meta property="og:title" content="State Law Guides: {esc(name)} Edition">\n')
        + f'<meta property="og:description" content="{esc(name)} criminal and motor vehicle law, case law and AG materials. Built for the street.">\n'
        '<meta property="og:type" content="website">\n<meta name="theme-color" content="#0a1730">\n'
        + fav + '\n<style>' + CSS_LANDING + '</style>\n</head>\n<body>' + SCBAR + '\n<div class="wrap">\n'
        + ('  <header>\n    <h1>U.S. Supreme Court</h1>\n'
           '    <div class="sub">Case Law Library - the landmark rulings every officer works under</div>\n  </header>\n'
           if code == "scotus" else
           '  <header>\n    <h1>State Law Guides</h1>\n'
           f'    <div class="sub">{esc(name)} Edition</div>\n'
           f'    <div class="current">Statutes {esc(man.get("currency",""))}</div>\n  </header>\n')
        + f'  <section>\n    <form class="search" action="/{code}/search/" method="get">\n'
        '      <input type="search" name="q" placeholder="Search statutes, opinions, directives..." aria-label="Search">\n'
        '      <button type="submit">Search</button>\n    </form>\n  </section>\n'
        f'  <section>\n    <div class="cards">\n      ' + "\n      ".join(cards) + '\n    </div>\n  </section>\n'
        '  <section>\n    <div class="status"><span class="dot"></span> Reference library live. Plain-English offense cards in review.</div>\n  </section>\n'
        f'  <div class="disclaimer">\n    {LANDING_DISCLAIMER}\n  </div>\n'
        '  <footer>\n    &copy; 2026\n  </footer>\n</div>\n' + SCFOOT + '</body>\n</html>\n')

    # ---------- hub patch ----------
    if patch_hub:
        hub = os.path.join(repo_dir, "index.html")
        t = open(hub).read()
        pat = re.compile(r'<div class="st soon" data-n="' + re.escape(name.lower()) + r'">.*?</div>')
        new_tile = f'<a class="st live" href="/{code}/" data-n="{name.lower()}"><span class="nm">{esc(name)}</span><span class="pill">Live</span></a>'
        t2, nrep = pat.subn(new_tile, t)
        if nrep:
            open(hub, "w").write(t2)
            print(f"hub tile patched for {name}")
        else:
            print(f"WARNING: no 'coming soon' tile found for {name}; patch the hub manually")

    print(f"{name}: {len(ops)} opinions, {len(topic_rows)} topics, "
          f"{sum(n for _, n in stat_counts)} statute sections, {len(ag_docs)} AG docs")

if __name__ == "__main__":
    cdir, rdir = sys.argv[1], sys.argv[2]
    build(cdir, rdir, patch_hub="--patch-hub" in sys.argv)
