# Green score data sources

Candidate sources for the four green-score inputs (D15), each checked against the rules fixed in D65
in `docs/decisions.md`: licence, access, coverage of the fixed 25-company sample, history and
publication dates, identifiers, and update frequency. The chosen source for each input and the reason
are recorded as decisions (D66 onwards); this file keeps the evidence behind them.

Checked in December 2026. Terms and coverage change, so recheck before relying on anything here.

## Contents

1. [Emissions intensity](#1-emissions-intensity) (decided, D66)
2. [Climate targets](#2-climate-targets) (decided, D67)
3. [Controversies](#3-controversies) (decided, D68)
4. [Green revenue](#4-green-revenue) (decided, D69)
5. [Licences and FCA scope](#5-licences-and-fca-scope) (decided, D70)

## 1. Emissions intensity

**Decision:** reported Scope 1 and 2 emissions collected by hand from annual reports, divided by
revenue (D66).

| Source | What it is | Licence | Access | Coverage of sample | History | Result |
|---|---|---|---|---|---|---|
| Annual reports, via the [FCA National Storage Mechanism](https://data.fca.org.uk/#/nsm/nationalstoragemechanism) | Company-reported Scope 1 and 2 emissions and an intensity ratio, required in the directors' report of UK-incorporated quoted companies since 2013 | Filers grant other users a licence to use, store, copy and distribute their documents, including for commercial purposes ([Terms of Use](https://data.fca.org.uk/artefacts/NSM_Terms_of_Use.pdf), updated March 2020) | Free; no ban on automated access, but links may only point to the NSM home page | Required by law for UK-incorporated quoted companies; companies incorporated abroad still to check | From 2013 | **Chosen** (by hand) |
| [filings.xbrl.org](https://filings.xbrl.org) | The same annual reports as structured data (xBRL-JSON), taken from the NSM | "No restrictions on the ways that the data can be used" ([About](https://filings.xbrl.org/docs/about)); no named licence | Free JSON API; asks for a user agent and low volume | Emissions: 0 of 5 filings checked. Revenue: 4 of 5 (`ifrs-full:Revenue`; Barclays has none) | UK filings from period end 2020-12-31 | **Revenue only**, from 2021 |
| [Climate TRACE](https://climatetrace.org) | Modelled emissions per asset, linked to parent companies with LEI and ownership share (ownership from Global Energy Monitor) | CC BY 4.0, ownership included; some third-party country datasets excepted ([terms](https://climatetrace.org/terms), [data guide](https://media.climatetrace.org/about_the_data_latest_b6e7b8d419.pdf)) | Free bulk downloads; API in beta, "keep volume low" | Parent found for 5 of 20 FTSE 100 and 2 of 5 FTSE 250; Mondi only through subsidiaries | Varies by sector | **Cross-check only** |
| [UK ETS Registry](https://reports.view-emissions-trading-registry.service.gov.uk/ets-reports.html) | Verified emissions per installation | Open Government Licence (GOV.UK) | Public reports give only account holders and free allocations; verified emissions need a registry sign-in | Not measured | From 2021 | **Ruled out** (access) |
| [EU ETS Union Registry](https://climate.ec.europa.eu/eu-action/eu-emissions-trading-system-eu-ets/union-registry_en) | Verified emissions per installation, probably including UK sites to 2020 | Not confirmed | Excel downloads | Not measured | 2008 to 2020 | Not pursued (installations only, licence unconfirmed) |
| [CDP](https://www.cdp.net/en/data-licenses) | Company-reported emissions | Needs a data licence agreement; no free tier found | (n/a) | (n/a) | (n/a) | **Ruled out** (licence) |

### Coverage details

**filings.xbrl.org.** The latest annual filing for Tesco (year to Feb 2026), Shell (2025), SSE (year
to Mar 2026), Drax (2025) and Barclays (2025) was downloaded and every tagged fact scanned for
emissions, energy, carbon, Scope, intensity or SECR concepts. All five use only the IFRS taxonomy plus
their own extensions; none tags an emissions or energy figure (SECR tagging is optional). Revenue is
tagged as `ifrs-full:Revenue` by Tesco, SSE and Drax (GBP) and Shell (USD); Barclays tags only
`ifrs-full:InterestRevenueCalculatedUsingEffectiveInterestMethod`. The `published` field is empty for
every UK filing seen, so the NSM's own submission date is the safer point-in-time date.

**Climate TRACE.** Each sample company's name was searched with the owner search (`GET /v7/owners?name=`);
the search is not case-sensitive. Name variants were tried for every company not found.

| Index | Parent found | Subsidiaries only | Not found |
|---|---|---|---|
| FTSE 100 | Shell, Ithaca Energy, Rio Tinto, SSE, AstraZeneca | (none) | Fresnillo, United Utilities, Barclays, Legal & General, Tesco, Diageo, Whitbread, JD Sports, BAE Systems, Weir, Vodafone, Sage, Segro, easyJet, Croda |
| FTSE 250 | Drax, Harbour Energy | Mondi | Greggs, Ceres Power |

Fresnillo's mines appear under its majority owner, Industrias Peñoles, so a listed subsidiary can
disappear into its parent. easyJet and United Utilities are missing even though aviation and wastewater
are modelled sectors. Where a parent is found, its total covers only the sectors Climate TRACE models:
Drax's 2024 total (`GET /v7/sources/emissions?ownerIds=...&year=2024&gas=co2e_100yr`) comes from Drax
power station alone.

### Method notes

- Requests used a generic user agent (`green-stock-research/0.1`) and were spaced at least one second
  apart. Downloads were kept in a scratch folder, not in the repo.
- Reporting duty: Companies Act 2006 (Strategic Report and Directors' Report) Regulations 2013
  ([SI 2013/1970](https://www.legislation.gov.uk/uksi/2013/1970/made/data.html)), extended by SECR
  from April 2019 ([guidance](https://assets.publishing.service.gov.uk/media/67161e8696def6d27a4c9ab3/environmental-reporting-guidance-secr-march-2019.pdf)).

- Exchange rates: the Bank of England database is under the Open Government Licence, but its
  [legal page](https://www.bankofengland.co.uk/legal) excludes selected exchange-rate series licensed
  from third parties, and its spot-rate notes say LSEG content may not be republished without LSEG's
  consent. The ECB's [reuse terms](https://www.ecb.europa.eu/services/disclaimer/html/index.en.html)
  allow free reuse with the ECB cited as the source, and require any change, such as an average
  computed from daily rates, to be stated. So ECB euro reference rates are used (D75).

### Open points for the score plan

All settled: location-based Scope 2 (D72); GBP at ECB annual average rates (D75); revenue as "Total
income" for banks and insurers, with the bank limitation shown on the dashboard (D73, D75).
- Companies not incorporated in the UK, which may not have to report.
- How much to collect by hand (FTSE 100 from 2015 is about 1,100 company-years), fixed before any
  collection starts.

## 2. Climate targets

**Decision:** SBTi validation status only, dated by each target's publication (D67).

| Source | What it is | Licence | Access | Coverage of sample | History | Result |
|---|---|---|---|---|---|---|
| [SBTi target dashboard](https://sciencebasedtargets.org/target-dashboard) | Every company with a target validated by (or a commitment to) the Science Based Targets initiative: status, classification (1.5°C, well-below 2°C), base and target years, ISIN, LEI | Pages may be stored "for research, your personal use, or other non-commercial use"; data must credit the "Science Based Targets initiative" with a link; other uses need permission ([terms](https://sciencebasedtargets.org/about-us/website-terms-of-use)) | Two Excel files updated weekly (by company, by target); no API; no clause on scraping | 14 of 20 FTSE 100, 4 of 5 FTSE 250; absence means no validated target | `date_published` per target, June 2015 onwards; statuses include Removed, Inactive and Legacy | **Chosen** (permission needed for public display) |
| [Net Zero Tracker](https://zerotracker.net) | Net zero and interim targets of the world's 2,000 largest listed companies, with quality ratings (offsets, Scope 3, plans) | Current data CC BY-NC 4.0; the snapshot of 2 Dec 2024 is CC BY 4.0 ([data terms](https://zerotracker.net/data-terms-of-use), updated Feb 2025) | Legacy snapshot is a direct Excel download; current data via the site | 12 of 20 FTSE 100, 1 of 5 FTSE 250 (legacy snapshot) | One snapshot; year the target was set | **Ruled out** (coverage) |
| [TPI](https://www.transitionpathwayinitiative.org/corporates) (LSE) | Management Quality levels and Carbon Performance alignment | Derived data, redistribution and "automated tools (including bots, scrapers, or spiders)" need written permission; Management Quality licensed through LSEG ([use of data](https://www.transitionpathwayinitiative.org/use-of-the-centre-s-data)) | Web selector | Not measured | Assessment cycles | **Ruled out** (licence) |
| [Climate Action 100+](https://www.climateaction100.org/net-zero-company-benchmark/) | Net Zero Company Benchmark for 166 focus companies | Republication "for any commercial purpose" needs permission; access "through automated or non-human means" banned ([terms](https://www.climateaction100.org/terms-of-use/)) | One Excel file | Not measured (166 companies worldwide) | Rounds since 2021 | **Ruled out** (licence, coverage) |

### Coverage details

| Index | SBTi, validated near-term target | Net Zero Tracker (2 Dec 2024) |
|---|---|---|
| FTSE 100 | SSE, United Utilities, Tesco, Diageo, Whitbread, JD Sports, BAE Systems, Weir, AstraZeneca, Vodafone, Sage, Segro, easyJet, Croda | Shell, Rio Tinto, SSE, United Utilities, Barclays, Legal & General, Tesco, Diageo, BAE Systems, AstraZeneca, Vodafone, Segro |
| FTSE 250 | Drax, Mondi, Greggs, Ceres Power | Mondi |
| Not listed | Shell, Ithaca Energy, Rio Tinto, Fresnillo, Barclays, Harbour Energy; Legal & General only through four subsidiaries | Ithaca Energy, Fresnillo, Whitbread, JD Sports, Weir, Sage, easyJet, Croda, Drax, Harbour Energy, Greggs, Ceres Power |

First SBTi publication dates in the sample run from 2019 (Tesco, AstraZeneca, Vodafone, Croda) to
2025 (Segro, Mondi).

### Method notes

- Files checked: SBTi `companies-excel.xlsx` and `targets-excel.xlsx` (last modified 3 Dec 2026) and
  the Net Zero Tracker legacy snapshot `snapshot_2024-12-02_12-09-56.xlsx`. Companies were matched by
  name, and every miss was rechecked with a looser search (for example, Net Zero Tracker lists Shell as
  "Royal Dutch Shell"; "Rio Tinto Citricos" in SBTi is unrelated).
- Net Zero Tracker's current scope ("the world's largest 2,000 publicly listed companies by annual
  revenue", per its data explorer) means the legacy snapshot is a fair guide to current coverage.
- The target file keeps only each company's latest target, re-dated when it is updated: Croda's
  commitment is from July 2019 but its targets are dated September 2025, Diageo's 2020 commitment has
  2025 targets, and Greggs, Mondi and SEGRO have target rows with no commitment row. So past status is
  recorded from each annual report during hand collection (`sbti_near_term`, `sbti_net_zero`,
  `sbti_page` in `reports.csv`), and the current file is the cross-check for the latest year (D74).

### Open points for the score plan

- Written permission from SBTi for a free, non-commercial public screener, before launch.
- Save a dated copy of both SBTi files at each run, since it is not certain every replaced target stays
  in the file.
- Legal & General's targets sit with four subsidiaries, not the listed group: decide whether these count.
- Match on ISIN or LEI, not name, once identifiers are added to the companies table.

## 3. Controversies

**Decision:** UK environmental enforcement records, starting with Environment Agency prosecutions and
enforcement undertakings; ASA and CMA kept for the D17 greenwashing flag (D68).

| Source | What it is | Licence | Access | History | Result |
|---|---|---|---|---|---|
| [EA prosecutions](https://www.data.gov.uk/dataset/6f06910a-8411-4117-9905-6284f1997c33/environment-agency-prosecutions) | Every charge in completed EA prosecutions ending in conviction: defendant, sector, date, fine, costs, offence act and section, incident type | Open Government Licence | One Excel file, updated quarterly; companies named, individuals anonymised after one year | 17,652 charges, 1998 to 2025 | **Chosen** |
| [EA enforcement undertakings](https://www.gov.uk/government/publications/enforcement-undertakings-accepted-by-the-environment-agency) | Civil sanctions offered by offenders and accepted by the EA, usually with a payment | OGL | HTML lists by period | From 2019 | **Chosen** |
| [EA pollution incidents](https://www.data.gov.uk/dataset/c8625e18-c329-4032-b4c7-444b33af6780/environmental-pollution-incidents-category-1-and-21) (Category 1 and 2) | Substantiated major and significant incidents | [EA Conditional Licence](https://www.gov.uk/government/publications/environment-agency-conditional-licence/environment-agency-conditional-licence): publication allowed with attribution, but access has "a limited duration of one year" | Quarterly ZIP | Not checked | Not used (licence lapses; responsible company may not be named) |
| [SEPA penalties and undertakings](https://www.sepa.org.uk/regulation/enforcement/penalties-and-undertakings/) | Fixed and variable penalties and undertakings in Scotland, with company names | None stated | HTML tables by year; removed after six years | 2022 onwards | Only if licence confirmed |
| Natural Resources Wales | Enforcement in Wales | Could not be checked | (n/a) | (n/a) | Unknown |
| [ASA rulings](https://www.asa.org.uk/codes-and-rulings/rulings.html) | Advertising rulings; green claims fall under CAP Code section 11 and BCAP section 9 | No terms of use; footer only states "Copyright © 2026 ASA and CAP"; robots.txt allows the rulings pages | Web search, no export | Past five years only | **Kept for D17** |
| [CMA cases](https://www.gov.uk/cma-cases) | Competition and consumer cases, including green claims | OGL | JSON search API (`/api/search.json?filter_format=cma_case`) | 2,600 cases; few on green claims (ASOS, Boohoo and Asda, 2022 to 2024; Unilever, closed without a finding in 2024) | **Kept for D17** |

### Coverage details

These are complete registers of events, so a company that does not appear has no record, not missing
data. Sample companies in the EA prosecutions file (defendant names as recorded):

| Company | Charges since 2015 | Fines since 2015 | Older charges | Defendant names |
|---|---|---|---|---|
| United Utilities | 6 (latest 2023) | £2,816,000 | 157 since 1999 | United Utilities Water Ltd / Limited / plc; United Utilities Utility Solutions (Industrial) |
| Tesco | 1 (2017) | £3,000,000 | 2 since 2001 | Tesco Stores Ltd |
| Shell | 0 | (none) | 8, 2006 to 2011 | Shell UK Limited; Shell UK Oil Products Limited |
| Croda | 0 | (none) | 9, 1999 to 2008 | Croda Europe Limited; Croda Resins Limited |
| Whitbread | 0 | (none) | 4, 1999 to 2004 | Whitbread plc |
| Vodafone | 0 | (none) | 1, 2005 | Vodafone Limited |
| Greggs | 0 | (none) | 1, 2003 | Greggs plc |

No other sample company appears. Rio Tinto, Fresnillo and the other mainly overseas operators have no
English sites to prosecute, which is why the input is labelled a UK enforcement record.

### Method notes

- File checked: `Environment_Agency_Prosecutions.xlsx` from data.gov.uk (dataset last updated
  18 September 2026). Each row is one charge, so counts are charges, not cases.
- Names were matched with patterns that also catch UK operating subsidiaries (for example
  `united utilities`, `tesco`, `shell (uk|...)`), and each match was read to rule out unrelated names.
  Case and suffixes vary ("UNITED UTILITIES WATER LIMITED", "United Utilities Water Ltd"), and similar
  names belong to unrelated firms ("Weir Waste Services Ltd", "Minor, Weir & Willis Limited"), so
  `ea_defendants.csv` lists each defendant name exactly (D74).
- The undertakings page now lists only those accepted from 26 July 2024 (132 entries, free text); of the
  sample, only United Utilities appears (EU947, EU1122). Earlier lists are no longer on gov.uk, so the
  sample's undertakings are entered by hand in `ea_undertakings.csv` with a source for each (D74).

### Open points for the score plan

- Confirm SEPA's licence; check Natural Resources Wales again.
- Build the subsidiary-to-parent mapping file, with a source (such as Companies House) for every row.
- How to weigh a record: by fine size or incident severity, per charge or per case, and how many years
  it keeps counting.

## 4. Green revenue

**Decision:** share of segment revenue from EU Taxonomy-eligible activities, classified by hand from
annual reports (D69).

| Source | What it is | Licence | Coverage | Result |
|---|---|---|---|---|
| [LSEG / FTSE Russell Green Revenues](https://lseg.com/en/data-analytics/financial-data/company-data/ftse-russell-green-revenues) | Green revenue share for about 21,000 listed companies | Paid licence; FTSE Russell data and LSEG sites are excluded by project rule | (not checked) | **Ruled out** |
| [S&P Trucost EU Taxonomy revenue](https://www.spglobal.com/marketintelligence/en/documents/sp-trucost_eu_taxonomy_report_11.pdf) | Taxonomy revenue share for 15,000+ listed companies | Paid | (not checked) | **Ruled out** |
| [Wikirate](https://wikirate.org/data) | Open registry of company sustainability data | CC BY 4.0 for content | No taxonomy or green revenue metric found; site shows a bot check, which was not bypassed | **Nothing usable** |
| Open academic datasets (Zenodo and others) | Searched for company green revenue shares | (n/a) | None openly licensed found | **Nothing usable** |
| [UK Green Taxonomy](https://www.gov.uk/government/consultations/uk-green-taxonomy) | Proposed UK classification of green activities | (n/a) | HM Treasury, 15 July 2025: "the government has decided not to proceed with this policy" | **Does not exist** |
| Segment revenue on [filings.xbrl.org](https://filings.xbrl.org) | Revenue by operating segment, if tagged | See section 1 | 0 of 5 filings tag it (only equity and income statement breakdowns) | **Not available** |
| [EU Taxonomy](https://finance.ec.europa.eu/sustainable-finance/tools-and-standards/eu-taxonomy-sustainable-activities_en) | EU list of environmentally sustainable activities, with NACE codes | EU legal texts reusable "for commercial or non-commercial purposes" with credit ([EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html), [Decision 2011/833/EU](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32011D0833)) | Applies to any company | **Chosen** (as the classification) |
| [Climate Bonds Taxonomy](https://www.climatebonds.net/climate-bonds-taxonomy) | Alternative list of green activities | "All rights reserved"; reuse needs written permission ([terms](https://www.climatebonds.net/legal)) | (n/a) | **Ruled out** |

### Coverage details

Listed groups must report revenue by operating segment under IFRS 8, so every sample company's
segment revenue can be read from its annual report. Companies with one main segment (for example
Greggs, Ceres Power) are classified as a whole.

### Method notes

- Segment tags: the same five filings as section 1 (Tesco, Shell, SSE, Drax, Barclays) were scanned for
  revenue facts with a segment, product or geographical dimension; none had any.
- Wikirate returned a bot-verification page to both the fetch tool and the browser; it was not
  bypassed, so its metrics were checked through web search only.

### Open points for the score plan

- Settled in D75: the activity list is Annex I (climate change mitigation) of Delegated Regulation
  2021/2139, as consolidated on 1 December 2026, with a saved copy; mixed segments count all or
  nothing by main activity (D69); adaptation and the other four objectives are left out.
- Where a company reports Taxonomy alignment, keep it as a cross-check, not an input.

## 5. Licences and FCA scope

**Decision:** the public site stays free and non-commercial, labelled as a portfolio demonstration,
with a review in July 2027 (D70).

### Source licences together

| Source | Input | Public derived score allowed? | Condition |
|---|---|---|---|
| NSM annual reports | Emissions, revenue, segments | Yes, commercial use included ([Terms of Use](https://data.fca.org.uk/artefacts/NSM_Terms_of_Use.pdf)) | Links only to the NSM home page |
| filings.xbrl.org | Revenue from 2021 | Yes ("no restrictions") | User agent, low volume |
| Climate TRACE | Cross-check only | Yes, CC BY 4.0 | Credit |
| SBTi | Climate targets | Non-commercial storage only | Credit and link; written permission before launch (D67) |
| Environment Agency | Controversies | Yes, Open Government Licence v3.0 | "Contains public sector information licensed under the Open Government Licence v3.0." |
| EU Taxonomy | Green revenue classification | Yes (Decision 2011/833/EU) | Acknowledge the source |

SBTi's terms set the limit for the whole site: it must stay non-commercial. The FCA website's general
terms ([legal](https://www.fca.org.uk/legal)) ban scrapers and bots. Filed documents fall under the
NSM's own terms of use, so collection by hand is unaffected.

### FCA scope

| Test | Source | Assessment |
|---|---|---|
| Start date | SI 2025/1349; PS26/22 | 29 June 2028. Small-firm (revenue under £500k) application window 30 July to 31 August 2027 |
| ESG rating or data product? | Art 63Z7; PERG 19.4.3, 19.4.5 | Single input figures are data products. A combined score with ranks or bands is a rating |
| Likely to influence an investment? | Art 63U; PERG 19.4.10 | Probably yes: rates listed shares in a stock screener |
| Exclusions | Arts 63V to 63Z6; PERG 19.6 | None clearly applies. 63Z1 covers journalists, academics and charities only. 63Z needs a contract |
| By way of business? | FSMA s22; PERG 2.3.3G | A judgement on continuity, commercial element, scale and how the activity compares with other activities. Free, small and personal points to out of scope |

### Open points

- July 2027 review: keep as is, drop public bands and ranks, or seek advice.
- About page: list every source and its credit line, plus the not-for-investment-decisions note.
