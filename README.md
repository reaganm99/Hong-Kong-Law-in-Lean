# Hong Kong Law in Lean · 香港法例形式化

## About · 項目簡介

我們希望讓市民和社區團體更容易查閱香港法例，也為立法會議員及其團隊審議法例提供參考。讀者可以按議題查找條例、對照中英文本，並追查相關的附屬法例。我們用 Lean 4 把部分條文的適用條件寫成可測試的規則，讓讀者看清哪些假設會改變結果。

We help Hong Kong residents and community groups find the laws that matter to them. Legislative Council members and their teams can use the same tools to compare Chinese and English texts and trace subsidiary legislation when preparing for scrutiny. We model selected rules in Lean 4 so readers can test how different assumptions affect a result.

這是獨立研究項目，與立法會並無隸屬關係。 · This independent research project is unaffiliated with the Legislative Council.

## Help · 使用指南

**[下載離線索引 · Download the offline index](https://github.com/reaganm99/Hong-Kong-Law-in-Lean/raw/refs/heads/main/output/香港法例全库索引.html)**　·　[操作示例 · Step-by-step help](HELP.md)　·　[雙語目錄 · Catalogue](data/catalogue.csv)

下載後用瀏覽器開啟 HTML 檔案，毋須安裝 Lean。 · Open the downloaded HTML file in a browser. No Lean installation is needed.

| 用途 · Use | 試一試 · Try it |
| --- | --- |
| 社區查詢 · Community enquiries | 搜尋 `344`，從《建築物管理條例》找到第三者風險保險規例。<br>Search for `344` to find the Building Management Ordinance and the regulation on third party risks insurance. |
| 立法審議 · Legislative scrutiny | 搜尋 `372`，選「全部状态」，檢查哪些附屬法例已暫停實施，再匯出清單。<br>Search for `372`, select “全部状态” (all statuses) and review suspended records before exporting the list. |

**為何要逐項核查？** 在 2026 年 12 月 7 日的目錄中，430 項已不再生效的附屬法例仍指向標為生效的主體條例。可查閱[逐章明細](data/former_with_live_parent.csv)和 [Lean 證明](HKLaw/Audit.lean)。

**Why check each item?** In the 7 December 2026 catalogue, 430 former subsidiary records still point to a principal ordinance marked as in force. See the [review table](data/former_with_live_parent.csv) and [Lean proof](HKLaw/Audit.lean).

[研究報告 · Research notes](RESEARCH.zh-CN.md) · [編譯與復現 · Build and reproduce](#build)

## Scope

This project aims to formalize Hong Kong's local legislation in Lean 4, provision by provision. The first release checks the full bilingual catalogue snapshot and models selected rules from two chapters. The long-term goal is to make assumptions, exceptions and dependencies between provisions explicit enough to test.

| Module | What the model checks |
| --- | --- |
| [Audit](HKLaw/Audit.lean) | Eight metadata fields agree across 3,174 English and Chinese record pairs. All 1,574 subsidiary records with status code 1 link to a principal ordinance with code 1. |
| [LegCo](HKLaw/LegCo.lean) | For a single election date under [Cap. 542, s. 7](https://www.elegislation.gov.hk/hk/cap542!en), the model distinguishes the act of specifying a date, Gazette publication and the scheduled poll. The caller supplies the three-month deadline. |
| [Time](HKLaw/Time.lean) | A screen matched 2,075 pairs of duration expressions in 608 chapters. Exactly one pair differs at equality, in [Cap. 155L, s. 205(1)](https://www.elegislation.gov.hk/hk/cap155L!en). This reproduces [P1-01, reported by stupidzhg](https://github.com/stupidzhg/hkel-errata-2026-11/tree/d90de456fc29fbafb23e6db033519b5364bb785b). |

The [snapshot](data/status.csv) includes 840 ordinances and 2,272 items of subsidiary legislation across all statuses. It lists [62 other instruments](data/instruments.csv) separately. Of the 3,112 ordinance and subsidiary records, 2,297 have status code 1. The broader `InEffect` label also includes four suspended entries.

At exactly one year, the English phrase “not more than one year” passes the isolated duration test and the Chinese phrase “不足一年” fails it. The [screen](data/threshold_review.csv) uses a limited vocabulary. A legal conclusion would require reviewing the full provision, exceptions and context.

## 研究範圍

本項目旨在用 Lean 4 逐條形式化香港本地成文法，明確記錄適用條件、例外及條文之間的依存關係。首版完成整份雙語目錄的資料核查，並選取兩章的部分規則建立可執行模型。

| 模組 | 已核查的問題 |
| --- | --- |
| [Audit](HKLaw/Audit.lean) | 3,174 對中英文記錄的八個目錄欄位一致。狀態碼為 1 的 1,574 項附屬法例，均能找到同為狀態碼 1 的主體條例。 |
| [LegCo](HKLaw/LegCo.lean) | 就[第 542 章第 7 條](https://www.elegislation.gov.hk/hk/cap542!zh-Hant-HK)的單一選舉日情形，分別檢查指定日期的行為、刊憲和預定選舉日。三個月期限的終點由使用者提供。 |
| [Time](HKLaw/Time.lean) | 在 608 章配對的 2,075 組期限表述中，只有[第 155L 章第 205(1) 條](https://www.elegislation.gov.hk/hk/cap155L!zh-Hant-HK)有一組在等號處出現差異。此項核查重現了 [stupidzhg 已報告的 P1-01](https://github.com/stupidzhg/hkel-errata-2026-11/tree/d90de456fc29fbafb23e6db033519b5364bb785b)。 |

[目錄快照](data/status.csv)涵蓋各種狀態的 840 項條例及 2,272 項附屬法例，另列 [62 份文書](data/instruments.csv)。前兩類共 3,112 項，其中 2,297 項的狀態碼為 1。若按較寬的 `InEffect` 分類統計，會多計四項暫停生效的記錄。

以期限恰好一年為例，單看期限條件，英文「not more than one year」包括恰好一年的情形，中文「不足一年」則將其排除。[篩查](data/threshold_review.csv)只採用有限詞表。判斷具體法律效果仍須審閱完整條文、例外和上下文。

<a id="build"></a>
## Build and reproduce · 編譯與復現

With Lean 4.24.0 installed, run the following from the repository root. The build uses only Lean's standard library and the bundled inputs.

安裝 Lean 4.24.0 後，在倉庫根目錄執行以下命令。編譯只需 Lean 標準庫和隨附的輸入檔。

```sh
lake build
```

To regenerate the catalogue inputs and offline HTML with Python 3.9+ and its standard library, run the following. Open the downloaded HTML file locally.

使用 Python 3.9 或更新版本的標準庫，可重新產生目錄輸入和離線網頁。下載後在本機開啟 HTML 檔案即可查閱。

```sh
python3 -B build_catalog.py --index-only
python3 -B make_reader.py
lake build
```

<details>
<summary>Optional XML rebuild · 選做的 XML 全文重建</summary>

The eight original archives (about 1.8 GiB) and the derived SQLite database are excluded. The server may rotate the files. A mismatch with the [pinned SHA-256 values](data/checksums.json) stops the rebuild. If you already have matching archives, place them in `source/`.

倉庫未附八個原始壓縮檔（約 1.8 GiB）及衍生的 SQLite 資料庫。官方下載檔案可能更新，若與[記錄的 SHA-256](data/checksums.json) 不符，重建便會停止。如有相符版本，可先放入 `source/`。

```sh
python3 -B build_catalog.py --fetch
python3 -B parse_text.py
python3 -B lookup.py 542 s7
python3 -B lookup.py 155L s205_1
python3 -B screen.py
lake build
```
</details>

## Evidence and limits · 證明範圍與資料來源

Lean checks propositions about the supplied data and definitions. Some finite checks use `native_decide` and rely on Lean's native compiler. Python extraction, bilingual matching and the interpretation of legal language require separate review. The project provides research tools only. It offers no legal advice and has no government endorsement.

Lean 驗證的是給定資料和定義下的命題。部分有限運算採用 `native_decide`，依賴 Lean 的本機編譯器。Python 資料擷取、雙語配對及法律詮釋均須另行審查。本項目僅供研究，不提供法律意見，亦未獲政府背書。

The [catalogue](https://data.gov.hk/en-data/dataset/hk-doj-hkel-list-of-legislation-current) and [XML](https://data.gov.hk/en-data/dataset/hk-doj-hkel-legislation-current) come from Hong Kong e-Legislation, Department of Justice, Government of the Hong Kong Special Administrative Region, via DATA.GOV.HK. The Government and relevant organisations own the intellectual property rights in the data and all copies. See the [terms of use](https://data.gov.hk/en/terms-and-conditions). The historical comparison uses chapter identifiers and version counts from [Lexifina](https://github.com/lexifina/hong-kong-law/blob/229d0dd0665358ee3dbd95d014765155e143dcb0/caps.csv).

目錄及 XML 源自香港特別行政區政府律政司「電子版香港法例」，經 DATA.GOV.HK 提供。政府及相關機構擁有資料及其所有複本的知識產權，詳見[使用條款](https://data.gov.hk/en/terms-and-conditions)。歷史對照只取自 Lexifina 的章號與版本數。
