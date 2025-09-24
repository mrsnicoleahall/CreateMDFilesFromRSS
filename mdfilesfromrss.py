python3 - <<'PY'
import os, re, sys, textwrap, subprocess, tempfile, datetime
from pathlib import Path

# ====== SETTINGS (edit if you want) ======
FEED_URL = "fullfeedurl"   # WordPress feed (note trailing slash)
OUTDIR   = Path.home() / "FOLDER" / "subfolder" / "posts"
CATEGORY = "Technology"
TIMEOUT  = 60
# ========================================

OUTDIR.mkdir(parents=True, exist_ok=True)

# 1) Fetch the feed with a browser UA to avoid WAF 403
xml_path = Path(tempfile.gettempdir()) / "feed_strings_once.xml"
curl = ["curl","-sS","--max-time",str(TIMEOUT),"-A","Mozilla/5.0","-L",FEED_URL,"-o",str(xml_path)]
res = subprocess.run(curl)
if res.returncode != 0 or not xml_path.exists() or xml_path.stat().st_size == 0:
    sys.exit("Failed to download feed XML.")

# 2) Ensure dependencies
try:
    import feedparser
except ImportError:
    subprocess.run([sys.executable,"-m","pip","install","--quiet","feedparser"], check=True)
    import feedparser

# 3) Helpers
def slugify(s:str)->str:
    s = s.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_-]+", "-", s)
    s = re.sub(r"^-+|-+$", "", s)
    return s or "post"

def clean_excerpt(html:str)->str:
    txt = re.sub(r"<[^>]+>", " ", html or "")
    txt = re.sub(r"\s+", " ", txt).strip()
    # escape quotes for YAML string
    txt = txt.replace('"', r'\"')
    return (txt[:197] + "…") if len(txt) > 198 else txt

def first_content(e):
    if "content" in e and e.content:
        return (e.content[0].value or "")
    return e.get("summary", "") or e.get("description","") or ""

def pubdate(e):
    for k in ("published_parsed","updated_parsed"):
        t = e.get(k)
        if t:
            return datetime.date(*t[:3]).isoformat()
    return datetime.date.today().isoformat()

# 4) Parse and write files
xml_text = xml_path.read_text(encoding="utf-8", errors="ignore")
d = feedparser.parse(xml_text)

count = 0
for e in d.entries:
    title = e.get("title", "Untitled").strip()
    safe_title = title.replace('"', r'\"')

    body  = first_content(e).strip()
    excerpt = clean_excerpt(body or e.get("summary",""))
    date_iso = pubdate(e)
    slug = slugify(title)
    link = e.get("link","").strip()

    front_matter = textwrap.dedent(f"""\
    ---
    title: "{safe_title}"
    slug: "{slug}"
    excerpt: "{excerpt}"
    category: "{CATEGORY}"
    date: "{date_iso}"
    image: ""
    imageDescription: "{safe_title}"
    ---
    """)

    md = f"{front_matter}\n{body}\n"
    # include source link at end (delete these 2 lines if you don't want it)
    if link:
        md += f"\n*Original: {link}*\n"

    fname = f"{date_iso}-{slug}.md"
    (OUTDIR / fname).write_text(md, encoding="utf-8")
    count += 1

print(f"Done. Wrote {count} Markdown files to: {OUTDIR}")
PY
