"""Stable HK e-Legislation digest for the Lean audit. Pure Python 3.9+."""
import collections, csv, hashlib, json, sys, zipfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
R = Path(__file__).resolve().parent
S, D, L = R/'source', R/'data', R/'HKLaw'
D.mkdir(exist_ok=True)
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''): h.update(b)
    return h.hexdigest()
def manifest(catalog):
    return [p['DataResource'] for p in catalog['DataSet']]
def archive(r):
    url=urlparse(r['url'])
    assert url.scheme=='https' and url.netloc=='resource.data.one.gov.hk'
    path=S/Path(url.path).name
    def valid(p):
        return p.exists() and p.stat().st_size==r['fileSize'] and digest(p).upper()==r['sha256']
    if not valid(path):
        if '--fetch' not in sys.argv: raise ValueError(f'ZIP missing or invalid: {path.name}')
        t=path.with_suffix('.zip.part')
        with urlopen(r['url'],timeout=150) as resp, t.open('wb') as out:
            for b in iter(lambda:resp.read(2**20),b''): out.write(b)
        if not valid(t): raise ValueError('Wrong snapshot: '+path.name)
        t.replace(path)
    return path
def table(path,header,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header); w.writerows(rows)
def fields(x):
    v=x['Version'][0]['VersionDate']
    return [x['CapNo'],x['PrincipalOrdinance'],x['LegislationType'],v['statusCategory'],
            v['statusCode'],v['value'],str(int(v['isPencilMarked'])),str(int(v['isCurrentVersion']))]
def inventory(lang):
    src=S/('hkel_list_c_all_'+lang+'.json')
    cat=json.loads(src.read_text(encoding='utf-8-sig'))
    assert cat['lang']==lang and cat['pointOfTime']=='c' and cat['UpdatedDateTime'].startswith('2026-12-07')
    records={}; names=collections.defaultdict(set); lean=[]
    for x in cat['Chapter']:
        key=x['CapNo']
        assert key not in records and len(x['Version'])==1
        records[key]=x
        v=x['Version'][0]; member=v['FileLocation']+'/'+v['FileName']
        if x['LegislationType']=='I':
            member='/'.join(k.removeprefix('cap_') for k in member.split('/'))
        assert member not in names[v['DataResourceUrl']]
        names[v['DataResourceUrl']].add(member)
        parts=fields(x)
        assert all(not set(k).intersection('|\n\r') for k in parts)
        lean.append('|'.join(parts))
    assert len(records)==3174 and len(names)==4
    (L/(lang+'.txt')).write_bytes(('\n'.join(lean)+'\n').encode('utf-8'))
    packages=[]
    for resource in manifest(cat):
        url=resource['url']
        if '--index-only' not in sys.argv:
            path=archive(resource)
            with zipfile.ZipFile(path) as z:
                files=[n.replace('\\','/') for n in z.namelist() if n.lower().endswith('.xml')]
                assert len(files)==len(set(files)) and set(files)==names[url], path.name
        packages.append(dict(url=url,bytes=resource['fileSize'],sha256=resource['sha256'],xml=len(names[url])))
    return records,dict(date=cat['UpdatedDateTime'],indexSHA256=digest(src),packages=packages)
en,em=inventory('en'); zh,zm=inventory('zh-Hant')
assert list(en)==list(zh)
assert all(fields(en[k])==fields(zh[k]) for k in en)
old=dict(line.split() for line in (S/'lexifina_numbers.tsv').read_text().splitlines())
assert len(old)==2912 and sum(map(int,old.values()))==14318
assert set(old)<=set(en)
header=['章号','类别 O条例 S附属 I文书','母法字段','繁体中文标题','英文标题','状态大类','状态代码','版本时间字段','有铅笔标记','英文历史库版本数（空为未列）','繁中原件','英文原件']
records=[]; diff=[]; counts=collections.Counter()
for k,x in en.items():
    _,parent,kind,category,code,version,pencil,current=fields(x)
    row=[k,kind,parent,zh[k]['ChapterTitleTraditionalChinese'],x['ChapterTitleEnglish'],category,code,version,pencil,
          old.get(k,''),zh[k]['Version'][0]['Web'],x['Version'][0]['Web']]
    records.append(row);counts[kind,category,code]+=1
    if kind!='I' and k not in old:diff.append(row)
assert len(diff)==200
table(D/'catalogue.csv',header,records)
table(D/'history_gap.csv',header,diff)
table(D/'instruments.csv',header,[v for v in records if v[1]=='I'])
table(D/'status.csv',['type','category','statusCode','count'],[list(k)+[n] for k,n in sorted(counts.items())])
print('O/S/I',collections.Counter(x[1] for x in records),'missing from historical key set',len(diff))
if '--index-only' not in sys.argv:
    (D/'checksums.json').write_text(json.dumps({'en':em,'zh-Hant':zm},indent=2)+'\n')
    print('8/8 archives verified, no unaccounted XML members')
