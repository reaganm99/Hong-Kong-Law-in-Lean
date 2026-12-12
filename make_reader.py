#!/usr/bin/env python3
"""Build a self-contained, bilingual HKeL catalogue. Python 3, no network."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
import json
import re

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "output" / "香港法例全库索引.html"


def read_list(language):
    name = f"hkel_list_c_all_{language}.json"
    raw = (ROOT / "source" / name).read_bytes()
    doc = json.loads(raw.decode("utf-8-sig"))
    if (doc["lang"], doc["pointOfTime"], doc["legislationType"]) != (language, "c", "ALL"):
        raise ValueError(f"Unexpected source {name}")
    chapters = {}
    for c in doc["Chapter"]:
        number = c["CapNo"]
        if number in chapters or not re.fullmatch("[A-Z0-9]+", number):
            raise ValueError(f"Invalid or duplicate CapNo: {number}")
        if c["LegislationType"] not in ("O", "S", "I"):
            raise ValueError(f"Unrecognized chapter type at {number}")
        (v,) = c["Version"]
        if v["VersionDate"]["isCurrentVersion"] is not True:
            raise ValueError(f"Expected current compilation at {number}")
        link = urlsplit(v["Web"])
        if (link.scheme, link.netloc) != ("https", "www.elegislation.gov.hk"):
            raise ValueError(f"Unexpected link at {number}")
        chapters[number] = c
    return chapters, {"name": name, "updated": doc["UpdatedDateTime"], "sha": sha256(raw).hexdigest()}


def build_data():
    en, eng = read_list("en")
    zh, chn = read_list("zh-Hant")
    if en.keys() != zh.keys():
        raise ValueError(f"Unpaired chapters: {en.keys() ^ zh.keys()}")
    result = []
    for key, a in en.items():
        b = zh[key]
        av, bv = a["Version"][0], b["Version"][0]
        if (any(a[k] != b[k] for k in ("LegislationType", "PrincipalOrdinance", "SubLegislation"))
                or av["VersionDate"] != bv["VersionDate"]):
            raise ValueError(f"Bilingual metadata mismatch at {key}")
        kind, parent = a["LegislationType"], a["PrincipalOrdinance"]
        if kind == "S" and en.get(parent, {}).get("LegislationType") != "O":
            raise ValueError(f"No principal ordinance at {key}")
        v = av["VersionDate"]
        result.append({"id": key, "k": kind, "p": parent if kind == "S" else "",
                       "cn": b["ChapterTitleTraditionalChinese"], "en": a["ChapterTitleEnglish"],
                       "group": v["statusCategory"], "code": str(v["statusCode"]),
                       "date": v["value"] or "", "mark": v["isPencilMarked"],
                       "zhUrl": bv["Web"], "enUrl": av["Web"]})
    if not result:
        raise ValueError("Empty list")
    return {"rows": result, "sources": [eng, chn]}


PAGE = r"""<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>香港法例全库索引 · Hong Kong Legislation</title>
<style>
:root{--paper:#f8f7f2;--ink:#202f32;--sub:#526164;--dark:#043f40;--green:#07665d;--pale:#e6f2ed;--accent:#933d26;--rule:#d7ddd7;--serif:"Iowan Old Style","Songti SC","Noto Serif CJK SC","STSong",serif}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.58 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main,footer,header>div{max-width:1320px;margin:auto;padding-inline:clamp(16px,4vw,56px)}
header{background:var(--dark);color:white;border-top:5px solid #bf8554}
.mast{padding-top:29px;padding-bottom:27px;display:flex;justify-content:space-between;gap:20px;align-items:center}
.strap{display:flex;align-items:center;gap:9px;color:#c1ded3;letter-spacing:.18em;font:small-caps 12px/1.4 Georgia,serif}
.strap svg{width:26px;height:22px;color:#edbd8a}
h1{font:600 clamp(28px,3.1vw,42px)/1.25 var(--serif);margin:8px 0 0;letter-spacing:.055em}
.heroRight{text-align:right;line-height:1.8;color:#d3e5e1;font-size:13px;letter-spacing:.03em}
.heroRight strong{display:block;color:#f9f8eb;font-size:17px;font-weight:550}
#help{margin:16px 0;color:var(--sub);font-size:14px}
#help[open]{padding-bottom:12px;border-bottom:1px solid var(--rule)}
#help p{margin:9px 0 0;max-width:90ch}
#help button{margin:6px 8px 0 0;color:var(--green);font-weight:550}
a{color:var(--green);text-underline-offset:3px}
a:hover{text-decoration-thickness:2px}
button,select,input{font:inherit;color:inherit}
button,select{cursor:pointer}
button{border:1px solid var(--rule);background:#fff;border-radius:6px;padding:6px 13px;font-size:14px}
button:not(:disabled):hover,select:hover{border-color:var(--green);color:var(--green);background:#f3faf7}
button:disabled{cursor:default;opacity:.45}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #ce8446;outline-offset:3px}
.group{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0 18px}
.group button{display:flex;position:relative;justify-content:space-between;align-items:center;gap:8px;text-align:left;padding:14px 18px;font-weight:550;color:var(--sub);border-radius:8px}
.group button[aria-pressed=true]{color:var(--dark);box-shadow:inset 0 -3px var(--green);border-color:var(--green);background:#ecf4ee}
.group strong{font:600 27px/1.2 Georgia,serif;font-variant-numeric:lining-nums tabular-nums;color:var(--dark)}
.hint{margin:0 0 16px;font-size:14px;color:var(--sub)}
.box{border:1px solid var(--rule);border-radius:10px;background:white;box-shadow:0 5px 24px #13352b04}
#toolbar{padding:18px 20px 14px;scroll-margin-top:10px}
.searchline,.actions,.facets,.pager,.results{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
.field{position:relative;flex:1 1 350px;min-width:140px}
.field svg{width:18px;height:18px;position:absolute;top:13px;left:14px;color:#627371}
#query{width:100%;border:1px solid #bdc9c4;border-radius:6px;padding:9px 11px 9px 42px;height:44px;background:#fff}
#query::placeholder{color:#687575}
#reset,#save{height:44px;padding:0 16px}
#save{background:var(--dark);color:white;border-color:var(--dark)}
#save:hover{background:var(--green)}
.facets{margin-top:13px;gap:6px}
.facets button{padding:5px 10px;font-size:13px;border:1px solid transparent;background:#f2f4f0;color:#445452}
.facets button[aria-pressed=true]{background:var(--dark);color:white}
.facets button span{font-size:12px;margin-left:6px}
.facets button[data-state=suspended]:not([aria-pressed=true]){color:var(--accent);background:#fff2e8}
.results{justify-content:space-between;gap:9px;border-top:1px solid var(--rule);padding:12px 20px}
.results strong{color:var(--dark);font-weight:650}
.results,select,.pager{font-size:13px;color:var(--sub)}
select{border:1px solid var(--rule);background:white;border-radius:5px;padding:6px}
.linkbtn{background:none;padding:1px 0;border:none;text-decoration:underline;text-decoration-color:#bad3ce;text-underline-offset:4px;border-radius:2px;color:var(--green);font-size:inherit}
#family{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:10px;background:var(--pale);padding:8px 10px;font-size:14px;color:var(--dark);border-radius:4px}
#family[hidden]{display:none}
#family button{margin-left:auto}
#jump{width:63px;padding:5px 6px;background:#fff;border-radius:5px;border:1px solid var(--rule)}
table{border-collapse:collapse;border-spacing:0;text-align:left;width:100%;table-layout:fixed}
th{background:#edf1ec;border-block:1px solid var(--rule);color:#485b58;font-size:13px;font-weight:550}
th,td{padding:13px 9px}
td{vertical-align:top;border-bottom:1px solid #e5e9e4;overflow-wrap:anywhere}
th:first-child,td:first-child{padding-left:20px;width:12%}
th:nth-child(2){width:41%}th:nth-child(3){width:13%}th:nth-child(4){width:12%}th:nth-child(5){width:12%}
th:last-child,td:last-child{padding-right:16px;width:10%}
tbody tr:hover{background:#fbfcf8}
.cap{color:var(--dark);font:600 18px/1.4 Georgia,serif;display:block;padding-top:1px}
.cn{font-weight:550;display:block;line-height:1.52;font-size:15px}
.small,.en{font-size:13px;line-height:1.45;display:block;color:var(--sub);margin-top:4px}
.en{color:#5d696a;font:14px/1.4 Georgia,"Times New Roman",serif}
.badge{font-size:12px;display:inline-block;line-height:1.65;padding:2px 7px;border-radius:4px;color:#505b5b;background:#f0f1ef}
.ok{background:#e8f4ee;color:#145f4d}.warn{background:#fbebdf;color:#8d361c}.notyet{color:#74510b;background:#fff2cb}
.date,.related{font-size:13px;line-height:1.8}
.related{color:#637370}.related button{display:inline-block}
.links{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;font-size:13px;padding-top:2px}
.links a{font-weight:550;text-decoration:underline;text-decoration-color:#accfc6}
.note{padding:0 20px 13px;font-size:13px;color:var(--sub)}
.pager{justify-content:flex-end;padding:15px 20px}
.pager>span:first-child{margin-right:auto}
#empty{text-align:center;padding:45px 18px;line-height:2;color:var(--sub)}
#empty button{display:block;margin:15px auto}
#sample{border-left:3px solid #af754a;background:#fcf4e6;padding:12px 16px;margin:16px 0;color:#5d4a35;font-size:14px}
#sample b{margin-right:8px}
footer{padding-top:20px;padding-bottom:40px;font-size:13px;color:var(--sub);line-height:1.85}
footer p{margin:6px 0}
footer details{border-top:1px solid #cad4cb;padding:12px 0}
summary{cursor:pointer;color:var(--dark);font-weight:600;font-size:14px}
footer code{overflow-wrap:anywhere;font-size:12px}
noscript{display:block;margin:24px 0;padding:18px;background:#fbefe4}
@media(max-width:1030px){
 .group button{padding:13px;flex-direction:column;align-items:flex-start;gap:6px}
 .group strong{font-size:24px}
 th,td{padding-inline:7px}
 th:first-child,td:first-child{padding-left:13px;width:12%}
 th:nth-child(2){width:36%}th:nth-child(3){width:15%}th:nth-child(4){width:15%}
 th:nth-child(5){width:12%}th:last-child,td:last-child{width:10%;padding-right:12px}
}
@media(max-width:780px){
 .mast{padding-block:21px;display:block}.heroRight{margin-top:11px;text-align:left}.heroRight strong{display:inline;font-size:13px;margin-right:9px}
 .group{grid-template-columns:1fr 1fr;gap:7px;margin:15px 0 10px}
 .group button{display:flex;flex-direction:row;align-items:center;font-size:13px;padding:11px 9px}
 .group strong{font-size:20px}.group button[aria-pressed=true]{box-shadow:inset 0 -2px var(--green)}
 .hint,.note{font-size:13px}
 #toolbar{padding:13px}#query{font-size:16px}#save,#reset{height:38px;padding-inline:11px}
 .facets{margin-top:10px;gap:5px}.facets button{padding:5px 7px}
 .results,.pager{padding:12px}.note{padding:0 13px 12px}
 table,tbody{display:block}thead{position:absolute;width:1px;height:1px;white-space:nowrap;overflow:hidden;clip-path:inset(100%)}
 tbody{border-top:1px solid var(--rule)}
 tr{padding:14px;display:grid;gap:8px;grid-template-columns:auto auto 1fr;border-bottom:1px solid var(--rule);align-items:start}
 td,td:first-child,td:last-child{border:none;padding:0;width:auto}
 td:first-child{display:flex;align-items:center;gap:8px;grid-row:1;grid-column:1/3}
 td:first-child .small{margin:0}.cap{font-size:17px}
 td:nth-child(2){grid-row:2;grid-column:1/-1}
 td:nth-child(3){grid-row:1;grid-column:3;text-align:right}
 td:nth-child(3) .small{display:none}
 td:nth-child(4){grid-column:1/2}
 td:nth-child(5){grid-column:2}
 td:last-child{grid-column:3;justify-self:end}
 .links{padding-top:2px;gap:8px}
 .pager>span:first-child{width:100%}
}
@media(max-width:420px){.group strong{font-size:18px}.group button{flex-wrap:wrap;font-size:12px}.field{flex-basis:100%}.facets button span{margin-left:4px}}
</style>
</head>
<body>
<header><div class="mast">
  <div><div class="strap"><svg viewBox="0 0 28 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M1 4h5l2 2h5v16H8l-2-2H1zM27 4h-5l-2 2h-5v16h5l2-2h5zM5 10h5m-5 4h5m8-4h5m-5 4h5"/></svg>HONG KONG LEGISLATION</div>
  <h1>香港法例全库索引</h1></div>
  <div class="heroRight"><strong id="updated"></strong>律政司目录快照 · 中英双语</div>
</div></header>
<main>
<noscript>请在浏览器中启用 JavaScript，以便离线查阅内嵌的双语目录。</noscript>
<details id="help">
 <summary lang="zh-Hant">使用指南 · 社區查詢與立法審議　<span lang="en">Help · Community enquiries and legislative scrutiny</span></summary>
 <p lang="zh-Hant"><strong>市民及社區團體</strong>　準備業主大會資料時，可查第 344 章，在結果中找到第 344B 章的第三者風險保險規例。按「中文」或「EN」連到官方原文。</p>
 <p lang="en"><strong>Residents and community groups</strong>　For an owners’ meeting, look up Cap. 344 and find the regulation on third party risks insurance under Cap. 344B. Select “中文” or “EN” for the official text.</p>
 <button id="communityExample" type="button">查看第 344 章 · Explore Cap. 344</button>
 <p lang="zh-Hant"><strong>立法會議員及其團隊</strong>　查看第 372 章的全部記錄，再選「生效 · 码 1」比較結果。預設的「生效类」包括四項暫時中止實施的附屬法例。按「导出筛选结果」可下載當前清單。</p>
 <p lang="en"><strong>Legislative Council members and staff</strong>　Review all Cap. 372 records, then select “生效 · 码 1” (status code 1). The default “生效类” category includes four suspended entries. Select “导出筛选结果” to export the filtered list.</p>
 <button id="scrutinyExample" type="button">查看第 372 章 · Explore Cap. 372</button>
 <p lang="zh-Hant">離線可按章號及題名搜尋，查閱官方原文須聯網。本項目屬獨立研究，與立法會並無隸屬關係。</p>
 <p lang="en">Search titles and chapter numbers offline. Official texts require internet access. This independent project is unaffiliated with the Legislative Council.</p>
</details>
<nav id="groups" class="group" aria-label="法例范围"></nav>
<p id="hint" class="hint"></p>
<section class="box" aria-label="检索目录">
 <div id="toolbar">
  <div class="searchline">
   <label class="field"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7.2"/><path d="m15 15 6 6"/></svg><input id="query" type="search" placeholder="查章号、中英文题名或母法章号" aria-label="查章号、中英文题名或母法章号" autocomplete="off"></label>
   <button id="reset">重置</button><button id="save">导出筛选结果</button>
  </div>
  <div class="facets" id="states" role="group" aria-label="按法例状态筛选"></div>
  <div id="family" hidden><span id="familyLabel"></span><button id="unfamily" class="linkbtn">退出关联查看</button></div>
 </div>
 <div class="note" id="note"></div>
 <div class="results">
  <strong role="status" id="report" aria-live="polite"></strong>
  <div class="actions">
   <label>排序 <select id="sort"><option value="idx">官方目录顺序</option><option value="date">版本日期从新到旧</option><option value="title">英文题名顺序</option></select></label>
   <label>每页 <select id="pageSize"><option>25</option><option>50</option><option>100</option></select></label>
   <button id="prevTop" aria-label="上一页">上一页</button><button id="nextTop" aria-label="下一页">下一页</button>
  </div>
 </div>
 <table aria-label="香港法例双语目录">
  <thead><tr><th scope="col">章号／编号</th><th scope="col">中文及英文题名</th><th scope="col">法例状态</th><th scope="col">版本日期</th><th scope="col">法例关联</th><th scope="col">官方原文 ↗</th></tr></thead>
  <tbody id="list"></tbody>
 </table>
 <div id="empty" hidden>此范围内没有匹配项。<button id="broaden"></button></div>
 <div class="pager"><span id="total"></span><button id="prev">上一页</button><label>第 <input id="jump" type="number" min="1" step="1" value="1" aria-label="页码"> 页</label><button id="go">前往</button><button id="next">下一页</button></div>
</section>
<aside id="sample"><b>Lean 验证范围</b>这里按章检索，显示官方条目、母法关系与状态。条文级证明样例包括<button id="see542" class="linkbtn">第 542 章《立法会条例》第 7 条</button>和<button id="see155L" class="linkbtn">第 155L 章第 205 条的期限条件</button>。目录覆盖不代表每条法律效果都已验证。</aside>
</main>
<footer>
 <details><summary>如何读数、引用与复核</summary>
 <p>条例（O）和附属法例（S）采用律政司的分类与章号。已失效和尚未实施的条目仍有最新编订版本。文书（I）另列，其中也有部分本地条例。主表数量不能直接当作全港一切现行法律的数量。</p>
 <p>状态栏采用官方章节类别及状态码。“生效类”对应 InEffect，其中状态码 5 的条目已暂时中止实施。“版本日期”记录该编订本的时间，不能代替每一条的生效日期或个案适用判断。标记“有铅笔标注”表示官方目录的 isPencilMarked 为真。</p>
 <p>中英文题名及链接依原目录配对。按章号查看同章的附属法例，或使用题名关键词（支持部分简繁字匹配）。导出文件是当前筛选的全部结果。点“中文”或“EN”需联网，页面的搜索、分页和导出均可离线使用。</p>
 <p>请对照电子版香港法例中带核证明记的文本及相关宪报。<a href="https://www.elegislation.gov.hk/importantnotices" target="_blank" rel="noopener noreferrer">核证说明</a>　<a href="https://www.elegislation.gov.hk/datagovhk/hkel_list_json-dictionary_en.pdf" target="_blank" rel="noopener noreferrer">目录数据字典</a>　<a href="https://egazette.gld.gov.hk/" target="_blank" rel="noopener noreferrer">政府宪报</a></p>
 <div id="sources"></div></details>
 <p>来源为香港特别行政区政府律政司 <a href="https://data.gov.hk/tc-data/dataset/hk-doj-hkel-list-of-legislation-current" target="_blank" rel="noopener noreferrer">电子版香港法例 · 法例目录</a>，经 DATA.GOV.HK 提供。原始数据的知识产权属于香港特别行政区政府及相关机构。<a href="https://data.gov.hk/en/terms-and-conditions" target="_blank" rel="noopener noreferrer">使用条款</a></p>
</footer>
<script id="catalogue" type="application/json">@@DATA@@</script>
<script>
'use strict';
const DB=JSON.parse(document.getElementById('catalogue').textContent);
const byId=new Map(DB.rows.map(r=>[r.id,r])), children=new Map();
const $=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const typeNames={O:'条例',S:'附属法例',I:'文书'};
const statusNames={1:'生效',3:'部分实施',4:'部分中止',5:'暂时中止实施',6:'尚未实施',7:'已取消',8:'已停止实施',9:'已失效',10:'已届满',11:'已发生作用',12:'未获采用',13:'已略去',14:'期满略去',15:'失效略去',16:'撤回略去',17:'已废除',18:'废除但保留',19:'已取代',20:'已撤销',21:'已撤销',22:'已失效',23:'拟议',27:'已取代',28:'其他',29:'已重排',30:'停止适用',100:'已撤回',101:'修订已合并'};
const scopeNames={OS:'条例与附属法例',O:'条例',S:'附属法例',I:'另列文书'};
const states={InEffect:'生效类',any:'全部状态',effective:'生效 · 码 1',suspended:'中止 · 码 5',NotYetInEffect:'尚未生效',NoLongerInEffect:'不再生效',marked:'有铅笔标注'};
const variants=new Map(`規规 條条 廢废 國国 會会 區区 則则 稅税 員员 務务 業业 關关 費费 證证 選选 權权 別别 電电 聯联 處处 於于 團团
屬属 議议 貨货 機机 課课 舉举 資资 雙双 計计 營营 項项 險险 滿满 冊册 領领 場场 產产 質质 寬宽 註注 訴诉 醫医
亞亚 運运 學学 決决 記记 護护 組组 為为 師师 眾众 訊讯 銀银 書书 動动 氣气 協协 職职 強强 華华 車车 劃划 額额
設设 審审 綜综 體体 進进 織织 標标 調调 係系 統统 執执 紀纪 償偿 經经 際际 發发 視视 衞卫 衛卫 築筑 蘭兰 徵征
採采 約约 療疗 備备 訂订 報报 訟讼 對对 隊队 過过 專专 鐵铁 屆届 廠厂 藥药 責责 適适 裝装 檢检 級级 開开 儲储
內内 財财 暫暂 號号 時时 長长 編编 養养 東东 補补 遊游 構构 監监 輔辅 隻只 雜杂 債债 據据 認认 託托 幣币 維维
匯汇 樂乐 驗验 賣卖 線线 實实 應应 軍军 繳缴 圖图 館馆 聖圣 馬马 無无 併并 聲声 圍围 園园 輸输 類类 積积 遺遗
範范 數数 廣广 兒儿 間间 罰罚 轉转 辦办 頻频 風风 許许 轄辖 灣湾 帳帐 請请 飛飞 釋释 義义 訓训 僱雇 輪轮 評评
煙烟 說说 與与 爾尔 練练 種种 賠赔 碼码 娛娱 頭头 獲获 勞劳 載载 愛爱 羅罗 預预 問问 製制 終终 爭争 單单 劑剂
鄉乡 環环 導导 網网 銷销 門门 錄录 輛辆 買买 貼贴 邊边 換换 傳传 倉仓 點点 壓压 濟济 羈羁 殘残 龍龙 測测 語语
撫抚 艙舱 齡龄 顧顾 試试 崗岗 儀仪 鳥鸟 獎奖 稱称 絡络 準准 總总 纜缆 緊紧 況况 魚鱼 礙碍 錢钱 蘇苏 競竞 簽签
島岛 來来 囑嘱 續续 爐炉 櫃柜 彈弹 輻辐 紙纸 郵邮 麥麦 販贩 後后 題题 違违 層层 結结 憲宪 懲惩 閉闭 礦矿 擔担
臨临 識识 當当 農农 貿贸 術术 緩缓 衝冲 戲戏 貸贷 離离 繼继 價价 庫库 陸陆 潔洁 糧粮 盜盗 連连 塵尘 復复 極极
減减 讓让 歷历 複复 擾扰 須须 帶带 難难 厭厌 惡恶 淨净 習习 絕绝 簡简 漁渔 歐欧 獄狱 靈灵 橋桥 戶户 詳详 黃黄
駕驾 駛驶 穩稳 損损 響响 達达 負负 節节 紅红 傭佣 戰战 訪访 顛颠 廁厕 賄贿 賂赂 藝艺 遠远 購购 將将 討讨 隱隐
傾倾 個个 觀观 檔档 獸兽 興兴 兩两 創创 陳陈 樓楼 紹绍 圓圆 豐丰 歸归 廳厅 賭赌 詞词 辯辩 攜携 禮礼 針针 狀状
話话 斷断 診诊 諮咨 詢询 嚴严 駐驻 貪贪 幾几 確确 礎础 籌筹 細细 啟启 寧宁 寶宝 災灾 譯译 從从 兌兑`.split(/\s+/).map(s=>[s[0],s[1]]));
const norm=s=>s.normalize('NFKC').toLowerCase().replace(/[\u3400-\u9fff]/gu,c=>variants.get(c)||c).replace(/[《》“”"'’()（）\s.,，·-]/g,'');
for(const [idx,r] of DB.rows.entries()){
 r.idx=idx;
 r.index=norm(r.id+' '+r.cn+' '+r.en);
 if(r.p) children.set(r.p,(children.get(r.p)||0)+1);
}
const inScope=(r,g)=>g==='OS'?r.k!=='I':g===r.k;
const inState=(r,t)=>t==='any'||r.group===t||(t==='effective'&&r.code==='1')||(t==='suspended'&&r.code==='5')||(t==='marked'&&r.mark);
function search(query){
 const s=norm(query).replace(/^(?:cap(?:ter)?|第|文件|instrument)(?=[a-z]?\d)/,'').replace(/章$/,'');
 if(!s)return ()=>true;
 if(/^(a?\d+[a-z]*)$/.test(s))return r=>r.id.toLowerCase()===s||r.p.toLowerCase()===s;
 const words=query.trim().split(/\s+/).map(norm).filter(Boolean);
 return r=>words.every(w=>r.index.includes(w));
}
function selectRows(scope,state,query,family,sort){
 const matches=search(query);
 const all=DB.rows.filter(r=>inScope(r,scope)&&(!family||r.id===family||r.p===family)&&matches(r));
 const visible=all.filter(r=>inState(r,state));
 if(sort==='date') visible.sort((a,b)=>b.date.localeCompare(a.date)||a.idx-b.idx);
 if(sort==='title') visible.sort((a,b)=>a.en.localeCompare(b.en,'en')||a.idx-b.idx);
 return {all,visible};
}
let scope='OS',state='InEffect',family='',page=1,shown=[],pageCount=1;
function renderRow(r){
 const rel=r.p?'<button class="linkbtn" data-family="'+r.p+'" title="'+esc(byId.get(r.p).cn)+'">母法 '+r.p+'</button>':
 children.has(r.id)?'<button class="linkbtn" data-family="'+r.id+'">附属 '+children.get(r.id)+' 项</button>':'—';
 const cls=r.code==='5'?'warn':r.group==='InEffect'?'ok':r.group==='NotYetInEffect'?'notyet':'';
 const date=r.date?r.date.slice(0,10):'未注明';
 const time=r.date.length>10&&r.date.slice(11)!=='00:00:00'?'<span class="small">'+esc(r.date.slice(11))+'</span>':'';
 const badge='<span class="badge '+cls+'" title="'+esc(r.group)+'">'+esc(statusNames[r.code]||r.group)+'</span>';
 return '<tr><td><span class="cap">'+r.id+'</span><span class="small">'+typeNames[r.k]+'</span></td>'+
 '<td><span class="cn" lang="zh-Hant">'+esc(r.cn)+'</span><span class="en" lang="en">'+esc(r.en)+'</span>'+
 (r.mark?'<span class="badge notyet">有铅笔标注</span>':'')+'</td>'+
 '<td>'+badge+'<span class="small">状态码 '+esc(r.code)+'</span></td>'+
 '<td class="date">'+esc(date)+time+'</td><td class="related">'+rel+'</td><td><div class="links">'+
 '<a target="_blank" rel="noopener noreferrer" aria-label="'+r.id+' 中文原文" href="'+esc(r.zhUrl)+'">中文</a>'+
 '<a target="_blank" rel="noopener noreferrer" aria-label="'+r.id+' 英文原文" href="'+esc(r.enUrl)+'">EN</a></div></td></tr>';
}
function render(){
 const q=$('query').value;
 const {all,visible}=selectRows(scope,state,q,family,$('sort').value);
 shown=visible;
 const n=visible.length, size=Number($('pageSize').value);
 pageCount=Math.max(1,Math.ceil(n/size));
 page=Math.max(1,Math.min(pageCount,Math.trunc(page)||1));
 const from=(page-1)*size,to=Math.min(from+size,n);
 for(const btn of $('groups').querySelectorAll('button'))btn.setAttribute('aria-pressed',btn.dataset.group===scope);
 for(const btn of $('states').querySelectorAll('button')){
  const t=btn.dataset.state;
  btn.setAttribute('aria-pressed',t===state);
  btn.querySelector('span').textContent=fmt(all.filter(r=>inState(r,t)).length);
 }
 $('hint').textContent=scope==='I'?'文书另列。此栏也收有本地立法，例如 A405《国歌条例》、A602《区旗及区徽条例》。':
 '顶部数字按完整目录计算，含尚未生效和已失效条目。选择法例关联可同时查看母法与各附属法例。';
 const held=all.filter(r=>r.group==='InEffect'&&r.code==='5').length;
 $('note').textContent=state==='InEffect'&&held?'官方 InEffect 分类含 '+held+' 项暂时中止实施的条目。只看状态码 1 请选“生效 · 码 1”。':
 (state==='marked'?'“有铅笔标注”按目录的 isPencilMarked 字段筛选，须另查生效时间。':'状态筛选独立计算，部分集合互相包含。版本日期与实施日期可能不同。');
 $('family').hidden=!family;
 if(family)$('familyLabel').textContent='第 '+family+' 章 '+byId.get(family).cn+' 及关联法例';
 $('report').textContent='共 '+fmt(n)+' 项'+(n?'　显示 '+fmt(from+1)+'–'+fmt(to):'');
 $('list').innerHTML=visible.slice(from,to).map(renderRow).join('');
 $('empty').hidden=n!==0;
 $('broaden').textContent=all.length?'查看全部状态的 '+fmt(all.length)+' 个匹配项':'清除筛选并重置';
 $('total').textContent=n?'第 '+page+' / '+pageCount+' 页':'无匹配项';
 $('jump').max=pageCount;$('jump').value=page;
 for(const id of ['prev','prevTop'])$(id).disabled=page<=1;
 for(const id of ['next','nextTop'])$(id).disabled=page>=pageCount;
 for(const id of ['jump','go','save'])$(id).disabled=!n;
}
function refresh(){page=1;render()}
function topOfTable(){$('toolbar').scrollIntoView({block:'start'})}
function moveTo(n){page=n;render();topOfTable()}
function reset(){
 scope='OS';state='InEffect';family='';$('query').value='';$('sort').value='idx';$('pageSize').value='25';refresh();
}
function showFamily(id){
 scope='OS';state='any';family=id;$('query').value='';$('sort').value='idx';refresh();topOfTable();
}
function exportCSV(){
 const headers=['编号','类别','繁体中文题名','英文题名','官方类别','状态码','状态','版本时间','铅笔标注','母法','中文原文','英文原文','英文目录快照','中文目录快照','数据来源与权属'];
 const body=shown.map(r=>[r.id,typeNames[r.k],r.cn,r.en,r.group,r.code,statusNames[r.code]||r.group,r.date,r.mark?'有':'无',r.p,r.zhUrl,r.enUrl,...DB.sources.map(s=>s.updated),'香港特别行政区政府律政司 HKeL · DATA.GOV.HK · 原始数据知识产权属于香港特别行政区政府及相关机构']);
 const cell=x=>'"'+String(x).replace(/^[=+@-]/,"'$&").replace(/"/g,'""')+'"';
 const csv=[headers,...body].map(row=>row.map(cell).join(',')).join('\r\n');
 const href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
 const link=document.createElement('a');link.href=href;link.download='香港法例_'+scope+'_'+state+'_'+DB.sources[0].updated.slice(0,10)+'.csv';
 document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(href),1000);
}
$('updated').textContent='目录更新　'+[...new Set(DB.sources.map(s=>s.updated.slice(0,10)))].join(' / ');
$('groups').innerHTML=Object.entries(scopeNames).map(([k,v])=>'<button data-group="'+k+'">'+v+'<strong>'+fmt(DB.rows.filter(r=>inScope(r,k)).length)+'</strong></button>').join('');
$('states').innerHTML=Object.entries(states).map(([k,v])=>'<button data-state="'+k+'">'+v+'<span></span></button>').join('');
$('sources').innerHTML=DB.sources.map(s=>'<p><a target="_blank" rel="noopener noreferrer" href="https://resource.data.one.gov.hk/doj/data/'+encodeURIComponent(s.name)+'">'+esc(s.name)+'</a> · '+esc(s.updated.replace('T',' '))+'<br><code>SHA-256　'+s.sha+'</code></p>').join('');
$('groups').onclick=e=>{const b=e.target.closest('[data-group]');if(!b)return;scope=b.dataset.group;family='';state=scope==='I'?'any':'InEffect';refresh()};
$('states').onclick=e=>{const b=e.target.closest('[data-state]');if(b){state=b.dataset.state;refresh()}};
$('query').oninput=()=>{family='';refresh()};
$('sort').onchange=refresh;$('pageSize').onchange=refresh;$('reset').onclick=reset;$('save').onclick=exportCSV;
$('list').onclick=e=>{const b=e.target.closest('[data-family]');if(b)showFamily(b.dataset.family)};
$('unfamily').onclick=()=>{family='';refresh()};
$('communityExample').onclick=()=>showFamily('344');
$('scrutinyExample').onclick=()=>showFamily('372');
$('see542').onclick=()=>showFamily('542');
$('see155L').onclick=()=>{scope='OS';state='effective';family='';$('query').value='155L';refresh();topOfTable()};
$('broaden').onclick=()=>{if(selectRows(scope,'any',$('query').value,family,'idx').visible.length){state='any';refresh()}else reset()};
$('prevTop').onclick=$('prev').onclick=()=>moveTo(page-1);
$('nextTop').onclick=$('next').onclick=()=>moveTo(page+1);
$('go').onclick=()=>moveTo(Number($('jump').value));
$('jump').onkeydown=e=>{if(e.key==='Enter')$('go').click()};
render();
</script>
</body></html>
"""


def main():
    obj = build_data()
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    # Script end tags and Unicode separators cannot escape the JSON data island.
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(PAGE.replace("@@DATA@@", payload), encoding="utf-8")
    print(TARGET.name, TARGET.stat().st_size, "bytes")
    print(dict(Counter((r["k"],r["group"]) for r in obj["rows"])))


if __name__ == "__main__":
    main()
