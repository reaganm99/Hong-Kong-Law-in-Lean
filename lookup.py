"""Read normalised bilingual text or references from the local SQLite snapshot."""
import argparse, sqlite3
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('cap', help="542, 155L or A405")
p.add_argument("location",nargs="?",help="temporalId, for example s7 or s205_1")
p.add_argument("--refs",action="store_true",help="show raw references on this node or in the chapter")
p.add_argument("--lang",choices=['en','zh-Hant','both'],default='both')
args=p.parse_args()
loc=Path(__file__).resolve().parent/'data'/'hklaws.sqlite'
if not loc.is_file():p.error("data/hklaws.sqlite missing. Run parse_text.py after downloading the ZIPs.")
db=sqlite3.connect(loc.as_uri()+"?mode=ro",uri=True)
db.row_factory=sqlite3.Row
for lang in (('zh-Hant','en') if args.lang=='both' else [args.lang]):
    row=db.execute('SELECT * FROM chapters WHERE cap=? and lang=?',(args.cap.upper(),lang)).fetchone()
    if not row:p.error('Unknown chapter')
    print(row['cap'],row['title'],row['status'],row['status_code'],row['version'],row['web'],sep='  ')
    if args.refs:
        for r in db.execute('SELECT temporal_id, label, href, note_kind FROM citations WHERE doc_id=? AND (? IS NULL OR temporal_id=?) ORDER BY seq',(row['id'],args.location,args.location)):
            print(*r,sep='\t')
    elif not args.location:print(row['text'])
    else:
        items=db.execute('SELECT * FROM provisions WHERE doc_id=? and temporal_id=? ORDER BY seq',(row['id'],args.location)).fetchall()
        if not items:print('No exact location in this language.')
        for r in items:print('[',r['seq'],r['temporal_id'],r['status'] or '—',']',r['text'])
    print()
