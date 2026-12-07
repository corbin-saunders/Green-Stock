# Green score data sources

Candidate sources for the four green-score inputs (D15), each checked against the rules fixed in D65
in `docs/decisions.md`: licence, access, coverage of the fixed 25-company sample, history and
publication dates, identifiers, and update frequency. The chosen source for each input and the reason
are recorded as decisions (D66 onwards); this file keeps the evidence behind them.

Checked in December 2026. Terms and coverage change, so recheck before relying on anything here.

## Contents

1. [Emissions intensity](#1-emissions-intensity) (decided, D66)
2. [Climate targets](#2-climate-targets) (decided, D67)
3. [Controversies](#3-controversies) (not yet researched)
4. [Green revenue](#4-green-revenue) (not yet researched)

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

### Open points for the score plan

- Location-based or market-based Scope 2.
- One currency for intensities (Shell reports in USD).
- A denominator for banks and insurers, whose own Scope 1 and 2 emissions are small next to the
  emissions they finance.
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

### Open points for the score plan

- Written permission from SBTi for a free, non-commercial public screener, before launch.
- Save a dated copy of both SBTi files at each run, since it is not certain every replaced target stays
  in the file.
- Legal & General's targets sit with four subsidiaries, not the listed group: decide whether these count.
- Match on ISIN or LEI, not name, once identifiers are added to the companies table.

## 3. Controversies

Not yet researched. Candidates: ASA rulings, CMA green-claims cases, Environment Agency enforcement and
pollution data, Ofwat and Environment Agency water company assessments.

## 4. Green revenue

Not yet researched. Candidates: company segment disclosures and taxonomy reporting where it exists, or
our own transparent classification of activities.
