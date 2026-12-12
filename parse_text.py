#!/usr/bin/env python3
"""Index HKeL snapshot ZIPs in SQLite using Python 3.9+ (standard library).

    python3 -B parse_text.py                        # both manifests, all eight ZIPs
    python3 -B parse_text.py --package hkel_c_instruments_en.zip
    python3 -B parse_text.py --force                # reprocess selected ZIPs

All input/output paths are relative to this file, not the shell's working directory.
No downloads. Each package is validated against its manifest and committed atomically.
XML and images stay in the ZIP. Read the original via ZipFile(source / package).read(member).
The search text is a whitespace-normalised rendering, not a certified reproduction.
Offsets in the nodes and refs tables count Unicode characters, zero-based, end-exclusive.
For a stable citation use lang, cap, version and temporal_id or xml_id. Internal doc_id
depends on ingestion order, and seq is unique within each document.

    SELECT lang, cap, temporal_id, text FROM provisions
    WHERE cap='542' AND temporal_id='s7_1';
    SELECT lang, cap, temporal_id, href, label, note_kind FROM citations
    WHERE cap='542' AND temporal_id='s7_1';
    SELECT lang, cap, version, text FROM chapters
    WHERE kind IN ('O','S') AND status_code='1' AND sections=0;
"""
import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE, DATA = ROOT / "source", ROOT / "data"
LANGS = ("en", "zh-Hant")
TITLES = {"en": "ChapterTitleEnglish", "zh-Hant": "ChapterTitleTraditionalChinese"}
STRUCT = set("""
main longTitle shortTitle docTitle preamble recital enactingFormula commencementNote
chapter part division subdivision crossHeading section article subsection paragraph
subparagraph proviso schedule appendix annex item level quotedStructure resolution
""".split())
BLOCKS = STRUCT | set("""
heading content leadIn text continued editorialNote statutoryNote note referenceNote
table tr p center br def amendingFormula
""".split())
APPENDICES = {"schedule", "annex", "appendix"}
NOTES = {"sourceNote", "editorialNote", "statutoryNote", "referenceNote", "note"}
SPACE = re.compile(r"\s+")
TARGET = re.compile(r"^/?hk/(?:cap(\d+[A-Za-z]*|[Aa]\d+)|([Aa]\d+))(?=[/!?#]|$)", re.I)

SCHEMA = """
CREATE TABLE IF NOT EXISTS packages(
 package TEXT PRIMARY KEY, lang TEXT, url TEXT, file_date TEXT, manifest_date TEXT,
 zip_sha256 TEXT, manifest_sha256 TEXT, xml_count INTEGER, asset_count INTEGER);
CREATE TABLE IF NOT EXISTS chapters(
 id INTEGER PRIMARY KEY, lang TEXT, cap TEXT, kind TEXT, principal TEXT, title TEXT,
 status TEXT, status_code TEXT, pencil_marked INTEGER, version TEXT, web TEXT,
 xml_root TEXT, xml_status TEXT, xml_date TEXT, xml_number TEXT,
 package TEXT REFERENCES packages(package) ON DELETE CASCADE, member TEXT, sha256 TEXT,
 sections INTEGER, body_sections INTEGER, schedule_sections INTEGER, schedules INTEGER,
 numbered_body_sections INTEGER, images INTEGER, formulas INTEGER, node_count INTEGER,
 ref_count INTEGER, href_count INTEGER, characters INTEGER, text TEXT NOT NULL,
 UNIQUE(lang,cap), UNIQUE(package,member));
CREATE TABLE IF NOT EXISTS nodes(
 doc_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE, seq INTEGER, parent_seq INTEGER,
 tag TEXT, xml_id TEXT, temporal_id TEXT, name TEXT, number TEXT, heading TEXT,
 status TEXT, reason TEXT, start_period TEXT, end_period TEXT, schedule_seq INTEGER,
 quoted INTEGER, start_char INTEGER, end_char INTEGER,
 PRIMARY KEY(doc_id,seq)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS by_temporal ON nodes(doc_id,temporal_id);
CREATE TABLE IF NOT EXISTS refs(
 doc_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE, seq INTEGER, node_seq INTEGER,
 note_kind TEXT, href TEXT, target_cap TEXT, label TEXT, start_char INTEGER, end_char INTEGER,
 PRIMARY KEY(doc_id,seq)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS by_target ON refs(target_cap) WHERE target_cap IS NOT NULL;
CREATE VIEW IF NOT EXISTS provisions AS
 SELECT c.lang,c.cap,c.kind,c.status AS chapter_status,c.version,c.web,n.*,
        substr(c.text,n.start_char+1,n.end_char-n.start_char) AS text
 FROM nodes n JOIN chapters c ON n.doc_id=c.id;
CREATE VIEW IF NOT EXISTS citations AS
 SELECT c.lang,c.cap,c.kind,c.status AS chapter_status,c.version,n.temporal_id,n.tag,r.*
 FROM refs r JOIN chapters c ON c.id=r.doc_id JOIN nodes n ON n.doc_id=r.doc_id AND n.seq=r.node_seq;
"""

def digest(path):
    out = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            out.update(chunk)
    return out.hexdigest()


def manifests():
    specs = {}
    for lang in LANGS:
        path = SOURCE / f"hkel_list_c_all_{lang}.json"
        info = json.loads(path.read_text(encoding="utf-8-sig"))
        if info["lang"] != lang or info["pointOfTime"] != "c":
            raise ValueError(f"Unexpected manifest type in {path}")
        h = digest(path)
        for item in info["DataSet"]:
            entry = item["DataResource"]
            key = entry["url"].split("/")[-1]
            specs[key] = (lang, info["UpdatedDateTime"], h, entry, {})
        for chapter in info["Chapter"]:
            if len(chapter["Version"]) != 1:
                raise ValueError(f"Expected a single current version of {chapter['CapNo']}")
            version = chapter["Version"][0]
            key = version["DataResourceUrl"].split("/")[-1]
            parts = [version["FileLocation"], version["FileName"]]
            if chapter["LegislationType"] == "I":
                parts = [s.removeprefix("cap_") for s in parts]
            member = "/".join(parts)
            expected = specs[key][-1]
            if member in expected:
                raise ValueError(f"Repeated manifest path {member}")
            expected[member] = chapter
    return specs


def simple_text(element):
    return " ".join("".join(element.itertext()).split()) if element is not None else None


def parse(raw, chapter, lang, package, member):
    root = ET.fromstring(raw)
    # Locators are the original XML id and temporalId. Remove namespaces from
    # *element* names only, retaining the original attributes on the nodes.
    names = {}
    for el in root.iter():
        if el.tag not in names:
            names[el.tag] = el.tag.rsplit("}", 1)[-1]
        el.tag = names[el.tag]
    main = root.find("main")
    if main is None:
        raise ValueError(f"Missing main in {member}")
    nodes, refs, pieces = [], [], []
    counts = Counter()
    at = 0

    def emit(value):
        nonlocal at
        if value:
            pieces.append(value)
            at += len(value)

    def boundary():
        if pieces and not pieces[-1].endswith("\n"):
            emit("\n")

    def walk(el, owner=None, schedule=None, quoted=False, note=None):
        tag, attr = el.tag, el.attrib
        if tag in BLOCKS:
            boundary()
        elif tag in {"td", "th"}:
            emit("\t")
        elif tag == "sourceNote":
            emit(" ")
        start = at
        if tag in NOTES:
            note = tag
        if tag in {"quotedStructure", "quotedText"}:
            quoted = True
        node = None
        if tag in STRUCT or "temporalId" in attr or "status" in attr or "id" in attr:
            seq = len(nodes) + 1
            if tag in APPENDICES:
                schedule = seq
            num = el.find("num")
            number = (num.get("value") or simple_text(num)) if num is not None else None
            node = [seq, owner, tag, attr.get("id"), attr.get("temporalId"),
                    attr.get("name"), number, simple_text(el.find("heading")),
                    attr.get("status"), attr.get("reason"), attr.get("startPeriod"),
                    attr.get("endPeriod"), schedule, int(quoted), start, None]
            nodes.append(node)
            owner = seq
            if tag == "section":
                counts["sections"] += 1
                if not quoted:
                    if schedule is None:
                        counts["body_sections"] += 1
                        if number:
                            counts["numbered_body_sections"] += 1
                    else:
                        counts["schedule_sections"] += 1
            elif tag == "schedule" and not quoted:
                counts["schedules"] += 1
        if tag == "img":
            counts["images"] += 1
            emit("⟦img " + attr.get("src", "") + " " + attr.get("alt", "") + "⟧")
        if tag == "math":
            counts["formulas"] += 1
            emit("⟦math ")
        if el.text:
            emit(SPACE.sub(" ", el.text))
        for child in el:
            walk(child, owner, schedule, quoted, note)
            if child.tail:
                emit(SPACE.sub(" ", child.tail))
        if tag == "math":
            emit("⟧")
        if tag == "ref":
            href = attr.get("href")
            match = TARGET.match(href or "")
            target = (match.group(1) or match.group(2)).upper() if match else None
            if href:
                counts["href_count"] += 1
            refs.append((len(refs)+1, owner, note, href, target, simple_text(el), start, at))
        if node is not None:
            node[-1] = at
        if tag == "num":
            emit(" ")
        if tag in BLOCKS:
            boundary()

    walk(main)
    text = "".join(pieces)
    if not text.strip():
        raise ValueError(f"Empty body in {member}")
    version = chapter["Version"][0]
    vd = version["VersionDate"]
    data = (lang, chapter["CapNo"], chapter["LegislationType"], chapter["PrincipalOrdinance"],
            chapter[TITLES[lang]], vd["statusCategory"], vd["statusCode"],
            int(vd["isPencilMarked"]), vd["value"], version["Web"], root.tag,
            root.findtext("meta/docStatus"), root.findtext("meta/date"),
            root.findtext("meta/docNumber"), package, member, sha256(raw).hexdigest(),
            counts["sections"], counts["body_sections"], counts["schedule_sections"],
            counts["schedules"], counts["numbered_body_sections"], counts["images"],
            counts["formulas"], len(nodes), len(refs), counts["href_count"], at, text)
    return data, nodes, refs


def process(db, package, spec, force):
    lang, updated, mh, entry, expected = spec
    path = SOURCE / package
    if not path.is_file() or path.stat().st_size != entry["fileSize"]:
        raise ValueError(f"Package missing or incomplete: {path}")
    zh = digest(path)
    if zh != entry["sha256"].lower():
        raise ValueError(f"SHA-256 mismatch: {path}")
    cached = db.execute("SELECT zip_sha256,manifest_sha256 FROM packages WHERE package=?",
                        (package,)).fetchone()
    if not force and cached == (zh, mh):
        print("Verified, already indexed:", package, flush=True)
        return
    print("Indexing", package, len(expected), "chapters", flush=True)
    with ZipFile(path) as z, db:
        files = [f for f in z.infolist() if f.filename.lower().endswith(".xml")]
        actual = {f.filename.replace(chr(92), "/"): f for f in files}
        if len(files) != len(actual) or actual.keys() != expected.keys():
            raise ValueError(f"Mismatch in {package}: missing {list(expected.keys()-actual.keys())[:5]}, "
                             f"extra {list(actual.keys()-expected.keys())[:5]}")
        db.execute("DELETE FROM packages WHERE package=?", (package,))
        db.execute("INSERT INTO packages VALUES(?,?,?,?,?,?,?,?,?)",
                   (package, lang, entry["url"], entry["fileDate"], updated, zh, mh, len(files),
                    sum(not item.is_dir() for item in z.infolist()) - len(files)))
        for filename, chapter in expected.items():
            member = actual[filename]
            data, nodes, refs = parse(z.read(member), chapter, lang, package, member.filename)
            q = ",".join("?" for _ in data)
            doc_id = db.execute(f"INSERT INTO chapters VALUES(NULL,{q})", data).lastrowid
            db.executemany("INSERT INTO nodes VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           ((doc_id, *n) for n in nodes))
            db.executemany("INSERT INTO refs VALUES(?,?,?,?,?,?,?,?,?)",
                           ((doc_id, *r) for r in refs))


def report(db, specs):
    db.row_factory = sqlite3.Row
    def rows(sql):
        return [dict(row) for row in db.execute(sql)]
    packages = rows("SELECT * FROM packages ORDER BY lang,package")
    present = {p["package"] for p in packages}
    stale = [p["package"] for p in packages if p["package"] not in specs
             or specs[p["package"]][2] != p["manifest_sha256"]]
    expected = sum(len(s[-1]) for s in specs.values())
    aggregates = """
               count(*) AS documents,sum(sections) AS section_nodes,
               sum(body_sections) AS body_sections,sum(numbered_body_sections) AS numbered_body,
               sum(schedule_sections) AS schedule_sections,sum(schedules) AS schedules,
               sum(sections=0) AS without_section,sum(images) AS image_tags,
               sum(formulas) AS math_tags,sum(node_count) AS nodes,sum(ref_count) AS refs,
               sum(href_count) AS refs_with_href,sum(characters) AS characters
    """
    summary = rows(f"""
        SELECT lang,kind,status,{aggregates}
        FROM chapters GROUP BY lang,kind,status ORDER BY lang,kind,status""")
    indexed = sum(r["documents"] for r in summary)
    # XML dates may include explicit UTC+8 offsets and omit zero seconds,
    # whereas the current-version manifest emits local ISO timestamps.
    def local_time(value):
        if not value:
            return None
        time = datetime.fromisoformat(value)
        if time.tzinfo is not None:
            time = time.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
        return time

    dates = rows("SELECT lang,cap,version,xml_date FROM chapters ORDER BY lang,cap")
    totals = rows("""SELECT sum(node_count) AS nodes, sum(ref_count) AS refs,
                    sum(characters) AS characters, sum(length(text)!=characters) AS bad_lengths,
                    (SELECT count(*) FROM nodes) AS stored_nodes, (SELECT count(*) FROM refs) AS stored_refs
                    FROM chapters""")[0]
    if (totals['nodes'] != totals['stored_nodes'] or totals['refs'] != totals['stored_refs']
            or totals['bad_lengths']):
        raise ValueError("Document counts or rendering lengths failed validation")
    meta = dict(expected_documents=expected, indexed_documents=indexed,
                complete=present==specs.keys() and not stale and indexed==expected,
                missing_packages=sorted(specs.keys()-present), stale_packages=stale,
                packages=packages, by_language_kind_status=summary,
                all_records_totals=totals,
                local_by_language_status_code=rows(f"""
                    SELECT lang,status,status_code,xml_status,{aggregates}
                    FROM chapters WHERE kind IN ('O','S')
                    GROUP BY lang,status,status_code,xml_status ORDER BY lang,status,status_code,xml_status"""),
                number_mismatches=rows("""SELECT lang,cap,kind,status_code,xml_number FROM chapters
                    WHERE cap IS NOT xml_number ORDER BY lang,cap"""),
                version_mismatches=[r for r in dates if local_time(r['version'])!=local_time(r['xml_date'])],
                different_section_counts=rows("""
                    SELECT e.cap,e.kind,e.status_code,e.sections AS en_sections,z.sections AS zh_sections
                    FROM chapters e JOIN chapters z ON z.cap=e.cap
                    WHERE e.lang='en' AND z.lang='zh-Hant' AND e.sections<>z.sections ORDER BY e.cap"""),
                notes=[
                    "Document counts are language-specific. O ordinances, S subsidiary legislation, I separate instruments.",
                    "InEffect includes status code 5 (suspended). To restrict to code 1, filter status_code='1'.",
                    "Section counts are XML nodes. Subtotals exclude quotations; schedule_sections includes annexes and appendices.",
                    "Chapter status comes from the manifest. Node status is the literal local XML attribute, nullable without inheritance.",
                    "Use the manifest chapter and ZIP member to identify the document. Metadata and section-count differences require review.",
                    "The full main text is searchable even without section markers. Some records consist mainly of editorial or repeal text.",
                    "References are ref elements including source notes. No inference that targets are binding or resolved.",
                    "Tables, equations and images need inspection in the original ZIP. Offsets apply only to the normalised rendering."
                ])
    (DATA / "xml_stats.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n",
                                        encoding="utf-8")
    print(f"Indexed {indexed}/{expected} language documents. Complete: {meta['complete']}", flush=True)
    return meta["complete"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", action="append", help="ZIP filename (repeatable)")
    parser.add_argument("--force", action="store_true", help="rebuild selected packages")
    args = parser.parse_args()
    specs = manifests()
    chosen = args.package or list(specs)
    for key in chosen:
        if key not in specs:
            parser.error("Unknown ZIP. Available: " + ", ".join(specs))
    DATA.mkdir(exist_ok=True)
    db = sqlite3.connect(DATA / "hklaws.sqlite", timeout=60)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA cache_size=-65536")
        db.executescript(SCHEMA)
        for package in chosen:
            process(db, package, specs[package], args.force)
        complete = report(db, specs)
        if not args.package and not complete:
            raise SystemExit("Incomplete snapshot. Inspect data/xml_stats.json")
    finally:
        db.close()


if __name__ == "__main__":
    main()
