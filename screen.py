"""Generate a review queue, not a legal equivalence or conflict classification."""
import sqlite3, csv, re, json, collections
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/'data'
db=sqlite3.connect((out/'hklaws.sqlite').as_uri()+'?mode=ro',uri=True)
db.row_factory=sqlite3.Row
def export(name,header,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f);wr.writerow(header);wr.writerows(rows)
# No joining by xml_number: this field sometimes differs from the manifest key.
export('xml_number_review.csv',['lang','cap','xml_number','kind','code','title','link'],db.execute(
  'select lang,cap,xml_number,kind,status_code,title,web from chapters where cap is not xml_number order by cap,lang'))
export('structure_review.csv',['cap','en_sections','zh_sections','en_body','zh_body','en_scheduled','zh_scheduled','en_url','zh_url'],db.execute("""
  select a.cap,a.sections,b.sections,a.body_sections,b.body_sections,a.schedule_sections,b.schedule_sections,a.web,b.web
  from chapters a join chapters b on a.cap=b.cap where a.lang='en' and b.lang='zh-Hant'
  and a.kind!='I' and a.status_code='1' and a.sections!=b.sections order by a.id"""))
export('former_with_live_parent.csv',['附属章','母法章','繁中标题','附属章代码','母法代码','附属链接','母法链接'],db.execute("""
 select c.cap,p.cap,c.title,c.status_code,p.status_code,c.web,p.web from chapters c join chapters p
 on c.principal=p.cap and c.lang=p.lang where c.lang='zh-Hant' and c.kind='S' and p.kind='O'
 and c.status='NoLongerInEffect' and p.status_code='1' order by c.id"""))
nums={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'twelve':12,
 '一':1,'二':2,'兩':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十二':12}
eng={'not less than':'ge','not more than':'le','more than':'gt','less than':'lt','at least':'ge','at most':'le','not exceeding':'le','exceeding':'gt'}
zho={'不少於':'ge','不低於':'ge','至少':'ge','多於':'gt','超過':'gt','逾':'gt','不超過':'le','不多於':'le','不超逾':'le','不足':'lt','未滿':'lt','少於':'lt','不滿':'lt','超逾':'gt','不逾':'le'}
units={'天':'day','日':'day','星期':'week','週':'week','年':'year','個月':'month','小時':'hour','分鐘':'minute'}
def alts(mapping):
    return '|'.join(map(re.escape,sorted(mapping,key=len,reverse=True)))
en=re.compile(r'\b('+alts(eng)+r')\s+([0-9]+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)\s+(day|week|year|month|hour|minute)s?\b',re.I)
zh=re.compile(r'('+alts(zho)+r')\s*([0-9]+|十二|[一二兩三四五六七八九十])\s*('+alts(units)+r')')
def threshold(s,rx):
    ms=list(rx.finditer(s))
    if len(ms)!=1:return
    m=ms[0]; op,n,u=map(str.lower,m.groups())
    if rx is en and re.search(r"\b(?:no|not|never|without)\s*$",s[:m.start()],re.I):return
    if rx is zh and s[:m.start()].endswith(('非','不','未')):return
    return int(n) if n.isdigit() else nums[n],units.get(u,u),(eng if rx is en else zho)[op],m.group()
from collections import Counter
stat=Counter()
def segments(d,rx):
    # Limit to lead text, before a first child node, to avoid counting nested conditions twice.
    items=list(db.execute('select seq,parent_seq,tag,temporal_id,quoted,status,start_char,end_char from nodes where doc_id=? order by seq',(d['id'],)))
    start={}; counters=Counter(); seen={}; buf=d['text']
    for seq,parent,tag,tid,q,status,i,j in items:
        start.setdefault(parent,i)
        if tid and not q: counters[(tag,tid)]+=1
    for seq,parent,tag,tid,q,status,i,j in items:
        if tag not in ('section','subsection','paragraph','subparagraph','article','proviso','item') or not tid or q:continue
        key=tag,tid
        if counters[key]!=1 or status not in ('operational',None):continue
        s=buf[i:start.get(seq,j)]
        if rx is en and 'than' not in s.lower() and 'at least' not in s.lower() and 'exceed' not in s.lower() and 'at most' not in s.lower():continue
        cand=threshold(s,rx)
        if cand:seen[key]=cand
    stat['en_candidates' if rx is en else 'zh_candidates']+=len(seen)
    return seen
rows=[]
for a in db.execute("select id,cap,web,text from chapters where kind in ('O','S') and lang='en' and status_code='1' order by id"):
    b=db.execute("select id,cap,web,text from chapters where cap=? and lang='zh-Hant' and status_code='1'",(a['cap'],)).fetchone()
    assert b
    stat['chapter_pairs']+=1
    E=segments(a,en);Z=segments(b,zh)
    for tag,tid in sorted(E.keys()&Z.keys()):
        n,u,x,m=E[tag,tid];v,w,y,t=Z[tag,tid]
        if n!=v or u!=w or not n or x[0]!=y[0]:continue
        rows.append([a['cap'],tag,tid,n,u,x,y,m,t,'boundary' if x!=y else 'same_operator',a['web'],b['web']])
stat.update(pairs=len(rows),different=sum(r[5]!=r[6] for r in rows),chapters_with_pairs=len(set(r[0] for r in rows)))
assert stat['chapter_pairs']==2297
assert any(r[0]=='155L' and r[2]=='s205_1' and r[3:7]==[1,'year','le','lt'] for r in rows)
export('threshold_review.csv',['章号','节点类型','temporalId','量值','单位','英文比较符','繁中比较符','英文局部命中','繁中局部命中','算符比较','英文原文','中文原文'],rows)
(root/'HKLaw'/'time.txt').write_bytes(''.join('|'.join(map(str,r[:7]))+'\n' for r in rows).encode('utf-8'))
(out/'threshold_stats.json').write_text(json.dumps(stat,indent=2)+'\n')
print(stat)
print('Boundary leads for review:',[r[:9] for r in rows if r[5]!=r[6]][:12])
