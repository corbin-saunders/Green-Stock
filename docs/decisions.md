# Green-Stock: decisions and plan

## Contents

1. [Overview](#1-overview)
2. [Key Decisions](#2-key-decisions)
   - [Scope](#scope) (D1 to D2)
   - [Data](#data) (D3 to D4)
   - [Modelling](#modelling) (D5 to D7)
   - [Risk measures](#risk-measures) (D8 to D9)
   - [Evaluation](#evaluation) (D10 to D13)
   - [Green score](#green-score) (D14 to D17)
   - [Dashboard](#dashboard) (D18 to D20)
   - [Deployment](#deployment) (D21)
   - [Backtest](#backtest) (D22 to D25)
   - [News and legal tracker](#news-and-legal-tracker) (D26 to D29)
   - [Planning](#planning) (D30 to D85)
3. [Build Plan](#3-build-plan)
   - [Stage 1: Data foundation](#stage-1-data-foundation-done)
   - [Stage 2: Risk engine](#stage-2-risk-engine-done)
   - [Stage 3: Green score](#stage-3-green-score-in-progress)
4. [Open Questions](#4-open-questions)

## 1. Overview

A screener that ranks companies within each sector by forecast risk and a transparent green score, built as a portfolio project. This file records every decision made so far, with the reason for it, and the questions still open. It is kept up to date as the project goes on.

**Status:** 10 Dec 2026. Data foundation and volatility forecasting done and merged to main (PRs #2 to #7). Membership: 553 companies, 771 periods (D47, D49). Prices: 1.1 million cleaned daily prices for 407 companies plus both indices; membership coverage rises from 67–77% in the earliest years to over 97% in 2026, reported as survivorship bias (D50 to D53). Daily returns built by one shared function (D54). Volatility: EWMA, GARCH, GJR, HAR and pooled LightGBM forecast next-day variance for all FTSE 350 members from 2019; the equal-weight GJR + LightGBM average is the only model in the 90% Model Confidence Set and becomes the VaR model (D55 to D61). README updated with results. VaR and ES merged (PR #8): combined forecast with a Student-t multiplier, 0.93% 99% breach rate, 88% of companies pass Kupiec, against 14% for RiskMetrics (D62, D63). Repo made public with README results. Results charts drawn by green\_stock/plots.py from summary tables the notebooks save, three of them in the README (D64); Stage 2 is complete. Stage 3 (green score) started with the research: the rules for choosing environmental data sources and a fixed 25-company sample are set before any source is checked (D65). Emissions intensity is decided: no structured source passes, so reported Scope 1 and 2 emissions will be collected by hand from annual reports and divided by revenue, with the evidence in docs/green-data-sources.md (D66). Climate targets are decided: SBTi validation status only, dated by publication (D67). Controversies are decided: UK environmental enforcement records (Environment Agency prosecutions and enforcement undertakings), with ASA and CMA kept for the greenwashing flag (D68). Green revenue is decided: the share of segment revenue from EU Taxonomy-eligible activities, classified by hand (D69). All four inputs now have a source. The licence and FCA scope check is done: the public site stays free and non-commercial, labelled as a portfolio demonstration, with a review in July 2027 before the ESG ratings authorisation window (D70). The green score is planned and its rules are fixed before any data is collected: hand-collected inputs for the 25-company sample from reports published 2018 to 2025, with hand-assigned NACE sectors (D71); four fixed 0 to 100 sub-scores used point-in-time (D72); and an equal-weight total shown as a sector rank and an A to E rating (D73). Past SBTi status is taken from each annual report, and EA undertakings and name mappings are hand files for the sample (D74). Neon's free transfer allowance ran out on 7 Dec and resets on 1 Jan, so database work waits until then. The automatic inputs are built and merged (PR #14): SBTi targets for 18 of the 25 sample companies and 119 Environment Agency conviction cases, with dated copies of both files kept in data/raw/. The collection rules are fixed before any report is read: figures as published, group-wide emissions, ECB exchange rates, the EU Taxonomy mitigation list, eight sector groups, and extension to the FTSE 100 only if the first 10 company-years average 15 minutes or less (D75). The Tesco and Shell pilot added two rules: one emissions boundary per company over time, and fuel trade counted as Energy (D76). Batch 1 added two more: reconciling rows for segments that don't sum to revenue, and no gas or nuclear Taxonomy activities (D77). Batch 3 added one: a Scope 2 figure that does not say whether it is location- or market-based counts as missing (D78). Batch 4 added one: an insurer with no Total income line uses the total revenue given in its notes (D79). Batch 5 added one: a validated target whose level is not stated is recorded as well-below 2°C (D80). The latest year is now collected for all 25 companies. Its minutes were estimated rather than timed, so the extension rule will be applied to the first 10 timed back-year rows (D81). The latest year is merged (PR #15). Back-year reports may be downloaded from company websites, still dated by their NSM filing (D82). The NSM has no usable date for some reports before 2021, so those count from 6 months after their year-end (D83). Where the NSM has no usable date, the company's own announcement of the report is used, and D83 only where there is none (D84). Looking up every back-year filing took too long, so back-year reports are now dated 6 months after their year-end, a median of 109 days after the real filing; if that changes more than 10% of ratings when the scores are first built, the back years go back to NSM dates (D85). Back-year batch 4 added one: an insurer whose only pre-IFRS 17 top line includes investment return has its revenue left blank (D86). The back years are collected for all 25 companies: 169 company-years from reports for 2017 to 2024, 194 in all with the latest year, and every collection check passes (PR #16). Spot check (seed 20261209): 10 random rows re-read against their pages by Claude, not independently. All revenue, emissions, SBTi and page figures matched. One note gave the wrong reason for a blank: Ithaca 2023's Scope 2 is market-based, not unlabelled, and the note was corrected. The figure stays blank. The green score's open details are fixed before any score is computed: which report is in force, the score formulas, sector rank and rating edges (D87). The green score is built (notebook 9.0): 2,400 company-months from January 2019, of which 2,274 have a total, saved locally. The D85 dating check passed: moving the 26 back-year reports with a real NSM date to that date changes the rating in 1.6% of 308 company-months, under the 10% limit, so the year-end + 6 months dates stand. Greenwashing flag rules fixed (D88). Next: collecting offset claims, ASA rulings and CMA cases for the flag.

## 2. Key Decisions

Each decision has a number for easy reference, followed by the reason for it.

### Scope

**D1. Build a green risk screener**

Companies are ranked within their own sector by forecast risk and a green score, so energy companies are compared with energy companies, not with software firms.

**D2. Add layers in stages**

ESG news and legal events come later, followed by a public website with clear disclaimers.

### Data

**D3. Use dividend-adjusted prices**

Unadjusted prices drop on dividend days, which would look like losses.

**D4. Model daily returns, using log returns**

Returns make stocks comparable, and log returns add up neatly across days.

### Modelling

**D5. Forecast volatility, not prices**

Volatility clusters and reverts to normal, so it can be forecast. Price direction is close to random.

**D6. Compare GARCH against one ML model**

GARCH is the industry standard, and beating it is what gives the ML result meaning.

**D7. Quote volatility annualised (× √252)**

This is the standard way volatility is reported.

### Risk measures

**D8. Report Expected Shortfall alongside VaR**

Banks are moving from VaR to Expected Shortfall under the FRTB rules, which apply to UK internal models from January 2028.

**D9. Do not rely on the normal distribution alone**

Real returns have fat tails, so historical VaR or a fat-tailed distribution is also used.

### Evaluation

**D10. Use a rolling out-of-sample backtest**

Models only ever see past data, as in the Rossmann project.

**D11. Use QLIKE as the main metric, with MSE as secondary**

QLIKE ranks models reliably with noisy volatility proxies and punishes under-prediction more.

**D12. Run a Diebold-Mariano test before naming a winner**

This checks that a difference between models is not down to luck.

**D13. Backtest VaR at 97.5% and 99% with the Kupiec and Christoffersen tests**

Kupiec checks the breach rate and Christoffersen checks breaches are not clustered. Testing at both levels matches FRTB.

### Green score

**D14. Build our own transparent green score, focused on environmental impact**

Major ESG ratings mostly measure risk to the company, not impact on the planet, and providers disagree heavily. A transparent score also matches the FCA's push for clear methodologies.

**D15. Use four inputs: emissions intensity, climate targets, controversies and green revenue**

Together they cover where a company is now, where it is heading, how it behaves and whether it is part of the solution.

**D16. Show two green scores side by side: a sector rank and an absolute rating**

A sector rank alone can make the greenest oil company look green, and an absolute rating alone just favours low-emitting sectors. Showing both keeps it fair and honest.

**D17. Add a greenwashing flag covering offset reliance and misleading green claims**

Two signals feed it: offset plans or "carbon neutral" claims while reported emissions are flat or rising, and upheld ASA rulings or CMA action on green claims in the last 2 years. No existing retail tool combines this with risk forecasting.

### Dashboard

**D18. Show model health as a Basel traffic light**

Over 250 days at 99% VaR: 0 to 4 breaches is green, 5 to 9 is yellow, 10 or more is red.

**D19. Let users switch between models or overlay both**

Each model's track record is shown beside the toggle. The page defaults to the better model and labels which model drives the rankings.

**D20. Show the greenwashing flag as a warning badge, with a toggle for a penalised score**

The badge sits beside the two green scores, and users can switch on a version of the score lowered by the flag. No flag means "no evidence found", not "clean", and the dashboard says so.

### Deployment

**D21. Check the FCA's ESG ratings scope guidance before launching publicly**

The FCA's new regime (PS26/22) requires ESG rating providers to be authorised from 29 June 2028, so confirm a free personal project is out of scope. Answered in D70: the site stays free and non-commercial, with a review in July 2027.

### Backtest

**D22. Rebalance monthly, using only data known on each date**

Green scores and ESG data are used as they stood at the time, since they are often published late or revised. This avoids look-ahead bias.

**D23. Report total return, volatility, Sharpe ratio and maximum drawdown**

Each is compared against the market and the sector averages, so returns are always judged alongside the risk taken.

**D24. Split results by period, not one headline number**

Green stocks' recent outperformance largely came from unexpected rises in climate concern, not higher expected returns (Pástor, Stambaugh and Taylor, 2022). Showing calm years, big climate news years and strong oil and gas years separately gives an honest picture.

**D25. Include trading costs, avoid survivorship bias, and fix the rules in advance**

A final period is held back and tested only once, like a test set, so the result is not the product of trial and error.

### News and legal tracker

**D26. Measure market reactions with an event study**

Abnormal returns come from a market model fitted on the 250 days before each event. The window starts a few days early to catch leaks, and out-of-hours news counts from the next trading day.

**D27. Measure the volatility reaction as well as returns**

This ties the tracker to the risk engine: did the stock get jumpier than its forecast said it would?

**D28. Handle overlaps and only report significant effects**

Events that overlap with earnings are flagged or excluded, and sector-wide news counts as one event. Research finds small average effects (around 0.4% for climate litigation), so results need a significance test.

**D29. Classify news with a small open-source LLM run locally**

Recent studies find small open LLMs beat FinBERT in most financial sentiment tasks. FinBERT stays as the benchmark, and accuracy is checked on a hand-labelled sample.

### Planning

**D30. Focus on the UK, starting with the FTSE 100 and expanding to the FTSE 350**

UK data (UK ETS, ASA, CMA, FCA) fits UK companies best, it suits UK employers, and fewer projects use UK stocks. Larger companies have better environmental data coverage, so the pipeline is built on the FTSE 100 first.

**D31. Plan by milestones, not dates**

Each stage is broken into tasks of about one day, each with a clear "done when". A separate list covers reading, learning and hand-labelling tasks that do not need the main computer.

**D32. Use PostgreSQL from the start**

It is an industry standard database and the one the live site will use, so there is no migration later. It runs on a free hosted service (Neon or Supabase), so it can be reached from any device. Docker is kept for packaging the app at deployment.

**D33. Follow the Cookiecutter Data Science v2 folder structure, trimmed, with a sql/ folder added**

It is the most widely used data science project template. Code lives in a named package (green\_stock/), data is split into raw, interim, processed and external, and notebooks are numbered (e.g. 1.0-cs-ftse-membership.ipynb). models/, tests/ and packaging files are added only when needed.

**D34. Collect data for the full FTSE 350, with features focused on the FTSE 100 first**

Companies joining the FTSE 100 almost always come from the FTSE 250, so they are already in the data when they join, and a late membership update never leaves a gap. Investment funds are kept, tagged by fund type (e.g. renewable infrastructure, property, global equity) and shown separately on the dashboard. Their risk is forecast like any other stock.

**D35. Start the data in 2015**

2015 is the earliest point where Wikipedia's page history has a full FTSE 100 table with tickers, so membership history can be built fully automatically from openly licensed data. It still covers the Brexit vote, COVID, the 2022 energy shock and the gilt crisis, and the years when UK companies report emissions.

**D36. Build index membership from official history plus a weekly automatic update**

History is rebuilt from past versions of Wikipedia's FTSE 100 and FTSE 250 pages (openly licensed), read through its API at each quarterly review date: FTSE 100 from 2015, FTSE 250 from November 2018. Only the main constituents table is read, because the page's navigation box always shows today's members, even on old versions. FTSE Russell's official files were ruled out because their copyright notice forbids storing them without a licence, and LSEG's website terms forbid automated access. A weekly scheduled job reads the current lists through Wikipedia's API, with safety checks (around 100 and 250 members, only a few changes at a time) that stop and alert instead of saving bad data. The dashboard shows a "membership last updated" date, and Wikipedia's API rate limits are respected by requesting slowly.

**D37. Take monthly membership snapshots and fix the change dates**

A snapshot is taken on the 1st of each month and consecutive snapshots are compared to find joiners and leavers. A change takes a quarterly review's effective date (the Monday after the third Friday of March, June, September and December) only when that review falls between the snapshots either side of it; otherwise it takes the snapshot date (basis "snapshot"). Dates are never earlier than the evidence, so the backtest never treats a company as a member before it was one. Every snapshot keeps its Wikipedia revision ID so each row can be traced to its source. Monthly accuracy matches the monthly backtest (D22).

**D38. Keep raw data untouched and do all cleaning in a separate processing layer**

index\_snapshots\_raw stores exactly what Wikipedia's tables said, mistakes included, with revision IDs. Processing then normalises ticker spelling, applies a small documented file of verified ticker changes (e.g. Shell RDSA to SHEL) first, then builds a company master that stores each company's ticker history (which ticker applied over which dates). How tickers are corrected is set out in D39 to D41, fills short gaps, builds membership periods and runs automatic checks. Membership refers to company IDs, not tickers, because tickers change and Wikipedia's are sometimes wrong. Better cleaning rules can be re-run in seconds without re-fetching.

**D39. Correct remaining tickers with the latest-ticker rule, not majority voting**

Majority voting and collision fixing failed on this data: some Wikipedia errors lasted up to 30 months (shifted rows in the 2018 to 2020 FTSE 250 table), so the wrong ticker was sometimes the usual one. In every reviewed case the latest ticker was right. A company not covered by a verified change takes its latest ticker on every row, flagged latest\_applied; if its latest month shows two tickers, it is flagged needs\_review instead of guessed.

**D40. Store verified changes with company IDs, name windows and a date timeline**

references/ticker\_changes.csv holds sourced renames, ticker changes and corrections (95 rows on 29 Nov 2026). A company\_id joins chains of names (Standard Life to Standard Life Aberdeen to abrdn to Aberdeen Group), and old\_name\_until / new\_name\_from stop one name meaning two companies (the original Standard Life vs Phoenix, renamed Standard Life in 2026). Processing runs in two passes: match names to companies, then apply each company's tickers as a timeline sorted by date, so row order in the file never matters. A chain check flags any row whose old ticker differs from the previous row's new ticker. A correction of a Wikipedia error is a row with the same old and new ticker.

**D41. Find hidden renames with timing, ticker, name and Wikipedia redirect checks**

A rename can look like one company leaving and another joining. Pairs where one leaves and another joins 1 to 3 months later in the same index are checked for a shared ticker (accepted as the same company), shared distinctive words, and both names redirecting to the same Wikipedia article (resolve\_titles, cached in data/resolved\_titles.csv). Redirects also send absorbed companies to their buyer (Asia Dragon), so every match without a shared ticker is verified before it goes in the file. The weekly job sends new matches to review.

**D42. Check every ticker against yfinance at the price stage**

Each final company-ticker period must return matching price data. This catches wrong or US tickers, and renames the checks in D41 miss because the names, tickers and Wikipedia articles all differ.

**D43. Drop rows with no company, and keep missing tickers missing**

Pandas 3 keeps blank cells as missing values instead of the text "nan", so 28 junk rows (2024 to 2026) and 5 rows of real members with blank ticker cells slipped past the old filter. Processing drops rows with no company name; a blank ticker stays missing and the rules fill it (Henderson Smaller Companies, Signature Aviation).

**D44. Never save a backfill that looks broken, and retry dropped connections**

The backfill replaces index\_snapshots\_raw only if failures are at most the known 11 and the new table is at least 95% the size of the saved one; otherwise it prints NOT SAVED. Requests retry on connection errors and timeouts (waits of 10 to 40 seconds) as well as rate limits. The weekly job will need its own limits. Wikipedia API code lives in green\_stock/wikipedia.py; membership.py only reads index tables.

**D45. Build membership as periods: one row per company per continuous stay in an index**

Monthly snapshots become periods with first\_seen and last\_seen months, keyed by company ID. A gap of up to 2 snapshots is filled (flagged gap\_filled) only when the company was in neither index meanwhile; a short stay in the other index is a real move (Darktrace, Just Eat and Harbour Energy all moved for one or two months, checked against FTSE Russell announcements). before\_data marks members when reliable data starts and ongoing marks current members. Changes also happen between reviews when a takeover or spin-off forces a replacement, so turning months into exact join and leave dates is a separate step.

**D46. Only trust Wikipedia's FTSE 100 table from October 2017**

The table had no changes from Feb 2015 to Jan 2016 or from Jun 2016 to Jun 2017, then large catch-up edits (Feb to Mar 2016, Jul to Sep 2017), so membership before that is an out-of-date list. Membership is built from RELIABLE\_FROM in processing.py: FTSE 100 from October 2017, FTSE 250 from November 2018. Since then the FTSE 100 has exactly 100 members every month and changes every quarter. Prices still start in 2015 (D35), because volatility models need price history, not membership. Rebuilding 2015 to 2017 from official review announcements is possible later if the backtest needs it.

**D47. Save three processed tables with a full refresh in one transaction**

companies (one row per company, latest name), company\_tickers (each ticker with valid\_from and valid\_to, from the verified ticker timeline) and index\_membership (dated periods) are created once from sql/processed\_tables.sql (python -m green\_stock.db) with primary keys, foreign keys and checks. Each run checks the tables in Python first, then deletes and re-inserts all three in one transaction, so readers never see a half-written table and a failure leaves the old data in place. Only companies with a reliable membership period are kept (563 on 30 Nov 2026). company\_id is a readable slug made by processing; it can change when a rename is added, so ISIN and LEI will be added later as stable identifiers for matching prices and ESG data.

**D48. Use yfinance for analysis only; show prices on the public site with TradingView widgets**

yfinance's README says Yahoo Finance data is for personal use only, so Yahoo prices (or charts drawn from them) are not shown publicly. All analysis, model training and backtests use yfinance with auto\_adjust set explicitly. The public site shows price charts through free TradingView widgets, which carry their own licensed (delayed) data and a small TradingView credit, styled to match the site; our own charts show only what we calculate (volatility forecasts, VaR, green scores, backtest results). Before deploying, check London-listed symbols are available in the widgets. Delisted companies have no widget chart, only our analysis.

**D49. Merge companies split by Wikipedia name variants with a name alias file, and block any ticker held by two companies at once**

The price coverage test found 10 current tickers (MKS, BRBY, HWDN and others) belonging to two company\_ids each, and a new notebook check (the same ticker under more than one company\_id at any time) found 12 such pairs. Eleven are Wikipedia writing the same legal name differently ("Marks & Spencer Group" vs "Marks & Spencer"); for Burberry and M&S the two spellings alternate between revisions, so no rename date would be true. These go in a new references/name\_aliases.csv (name, company\_id), applied in match\_companies before the verified changes, each pointing to the slug of the most recently seen name. The one real rename, Avon Protection to Avon Technologies on 1 August 2024 (ticker unchanged), is a verified row in ticker\_changes.csv; the Avon Rubber row was corrected to 14 July 2021 with the RNS source. check\_processed now fails if two companies hold the same ticker over overlapping dates (missing dates count as open-ended); tested to fire. Result: 553 companies, 590 ticker ranges and 771 membership periods.

**D50. Accept the delisted price gap for now, measure and report it, and keep the price pipeline source-agnostic**

After the duplicate fix, yfinance has prices for all 350 current members but only 58 of 203 companies that have left (29%); takeovers and delistings are missing, and some recent delistings have only a 1-row stub (treated as missing). The screener for today's companies is unaffected; only the backtest is. Rather than wait for another source, the backtest runs on companies with prices and reports, per year, how much of the index is missing and the likely direction of the bias (mostly takeovers, which leave out bid jumps, so the bias is mixed rather than simply optimistic). The prices table records a source for every row, so delisted prices can be added later without changing anything else, and the backtest can be re-run to show the before and after. Options checked: Bath's LSEG Workspace with Datastream (listed for students, staff and researchers, two-week accounts; worth one email to ask about graduate access), EODHD (All World plan includes delisted tickers, personal use only; check LSE coverage with one free API call first) and Stooq (free bulk downloads, unclear delisted coverage and terms).

**D51. Price pipeline: raw downloads as Parquet files, adjusted OHLCV in Neon with a full refresh, keep every valid row, and measure coverage against membership**

Each yfinance run (auto\_adjust=True, from 2015-01-01, current tickers plus ^FTSE and ^FTMC) is saved untouched as one Parquet file in data/raw/prices/ (git-ignored), keeping Neon well under its 1 GB free limit. Processing maps symbols to company\_id, checks for duplicates, non-positive prices and high below low, and lists daily moves over 40% for review rather than dropping them. Tables: prices and index\_prices (open, high, low, close, volume, source), primary key (id, date), replaced in one transaction each run, because adjusted prices change backwards in time after every dividend. Full OHLC is kept for range-based volatility estimators. No minimum history at processing: new listings keep their short histories, and each model sets its own minimum later. For the coverage report, a company counts as covered only with at least 20 trading days (about one month, the shortest standard volatility window), and coverage is measured as the share of membership days with prices, because some histories are truncated rather than short (Harworth and JPMorgan India start only in July 2026 on Yahoo). The check found 8 one-row stubs (Flutter, Beazley, Schroders, JTC, Pinewood, IPF, Senior, Bluefield).

**D52. Clean Yahoo prices: drop non-trading days, rescale pence/pounds jumps, keep real big moves for review**

The first download (1.11 million stock rows) had 146 daily moves over 40%. Three problems were found: (1) 4,474 flat zero-volume rows across 228 companies, where Yahoo fills days with no trades with an old price (Home REIT, suspended, alternated a stale 38.05p with real trades near 10p; thin investment trusts have many too); these carry no price information and would make volatility look too low, so they are dropped. (2) Pence/pounds switches, a jump of about 100 times: 16 of 17 were on those filler rows, and the other was Caledonia's 10:1 sub-division on 25 July 2025, after which Yahoo's earlier history is 100 times too small. Units are consistent within each stretch, so only the return across a switch is wrong; any jump with a ratio between 95 and 105 (or 1/105 and 1/95) rescales everything before it to the latest units, which also fixes one-day glitches. Non-trading rows are dropped first, because they cause most of the jumps. (3) Other moves are kept: most are real (the March 2020 crash, the November 2020 vaccine rally, profit warnings at Tullow, Capita and Provident, Amigo's collapse) and are exactly the tail events VaR must capture. They are saved to data/interim/big\_moves\_review.csv; suspicious ones (Vistry and Capita, both about a quarter of the previous price in late November 2026, and Videndum's implausible levels) are checked by hand and handled once confirmed.

**D53. Leave prices as the source gives them; exclude verified bad returns and returns across long gaps at the returns step**

Of 101 remaining daily moves over 40%, 29 happened while the company was in an index. Each was checked against company announcements and news: 25 are real (the March 2020 crash, Elementis +124% on its Covid update, Marston's +103% on the Carlsberg joint venture, the vaccine rally, profit warnings, and 2026 bids for Rotork, Tate & Lyle and Spire). Four are corporate actions Yahoo adjusted wrongly, where the price is right but the one return across the event is not: Galliford Try's demerger (3 Jan 2020), Aston Martin's 4-for-1 rights issue at 30p (1 Apr 2020), Capricorn Energy's 115p special dividend and consolidation (16 May 2023) and Playtech's €5.73 special dividend (8 May 2025). Rather than editing prices, these go in references/excluded\_returns.csv (company\_id, date, reason, source), checked against announcements like ticker\_changes.csv, and are skipped when daily returns are built. Returns across long gaps (suspensions, such as Home REIT and Finablr, or missing history) are also skipped, with the gap threshold set at the returns step. The price tables stay a faithful copy of the source and every correction is visible with its source. Saved: 1,107,069 price rows for 407 companies (Pinewood's only row was a non-trading day) and 6,023 index rows.

**D54. Daily returns: log and simple, calculated by one function, gaps over 5 trading days dropped**

green\_stock/returns.py has one daily\_returns function used by every later notebook, so exclusions are always applied the same way; no returns table for now (fast enough to calculate, keeps Neon small). It gives log returns (for volatility models; they add over time) and simple returns (for the backtest; portfolio returns are weighted averages of them). Gaps are counted on the index trading calendar, so weekends and bank holidays are normal: 99.8% of returns are next-day, and a return is dropped if 6 or more trading days have passed since the previous price (100 returns, mostly suspensions). Rows in excluded\_returns.csv are checked before the gap rule, and the function fails if any row does not match a return, so a typo cannot pass silently. The same function builds index returns. Result: 1,106,558 stock returns (1,107,069 prices, minus 407 first days, 4 excluded and 100 gaps) and 6,021 index returns, none infinite.

**D55. Volatility forecasting: next-day variance for all FTSE 350 members, EWMA as the industry benchmark against GARCH, HAR and LightGBM**

Scope moves from the FTSE 100 to the FTSE 350, reported by index (more data, which the pooled ML model needs). Each model forecasts next-day variance, scored against the squared daily return (it matches what is forecast, overnight move included), with a range-based (Garman–Klass) estimate from OHLC as a cross-check. Models: EWMA (RiskMetrics, λ = 0.94, the industry standard and the benchmark to beat), GARCH(1,1) and GJR-GARCH with Student-t errors (arch 9.0), HAR (past daily, weekly and monthly volatility), and LightGBM pooled across companies with HAR-style, range, market and volume features. A naive rolling-volatility baseline was dropped as adding nothing to the story: does ML beat the industry standard and the classic models. Testing has no look-ahead: out-of-sample from January 2019, expanding window, GARCH and HAR refit monthly per company, at least 250 earlier returns before a company is scored, and only days in an index are scored, so every model is scored on the same rows. Main score is QLIKE (ranks models correctly with a noisy proxy, Patton 2011), with MSE alongside; results by index, year and calm versus stressed periods, and a Diebold–Mariano test later. Full forecast history is kept as local Parquet; only latest forecasts and scores go to Neon.

**D56. GARCH and GJR fitted monthly in parallel, with EWMA as the fallback for bad fits**

GARCH(1,1) and GJR-GARCH with Student-t errors (arch 9.0) are refitted per company on the first of each month from 2019, on returns before that date (scaled by 100 for the optimiser), and produce one-day-ahead forecasts for that month; joblib spreads companies across CPU cores (about 10 and 12 minutes on a 6-core laptop, 754,410 forecasts each). Thinly traded stocks (Hansa, Pollen Street, Supermarket Income REIT, GlobalData, Molten) gave impossible forecasts, up to millions of percent a year. Two guards now replace a forecast with EWMA's: a failed or non-stationary fit (no convergence, or persistence alpha + beta + gamma/2 of 1 or more), and an implausible forecast (more than 10 times or less than a tenth of EWMA's variance; the 99.9th percentile of that ratio was 5 to 7, so only broken fits are caught). About 8% of forecasts fall back (GARCH 8.4%, GJR 8.1%), reported with a fallback column. Remaining forecasts above 500% a year are real crashes (Amigo, Videndum, Capita). First results on 582,925 shared rows, QLIKE (lower is better): EWMA −6.973, GARCH −7.020, GJR −7.023; GJR is best in both indices, consistent with bad news raising volatility more. Significance testing to follow.

**D57. HAR on squared returns, refit monthly by least squares; scoring shared in one function**

HAR regresses the next day's squared return on the averages of squared returns over the last 1, 5 and 22 trading days, refit per company on the first of each month using only days whose outcome was known before the refit (seconds to run, no optimiser). Negative predictions go to the same EWMA fallback (0.3% of 753,247 forecasts). Scores on 582,254 rows shared by all models, QLIKE (lower is better): EWMA −6.974, HAR −6.994, GARCH −7.021, GJR −7.024. HAR beats the industry benchmark but not GARCH, as expected when it is built from noisy daily squared returns rather than intraday realised variance; range-based (OHLC) measures go into LightGBM as features instead. Comparison code moved into score\_models in volatility.py so every model notebook scores the same way.

**D58. LightGBM: one pooled model, gamma loss, yearly retraining, settings tuned on 2015 to 2018 only**

One model is trained on all companies together (about a million rows) with no company identifier, so it learns patterns that carry across companies. The gamma objective is used because its loss has the same form as QLIKE, the score it is judged on; next-day squared returns of exactly zero are floored at 1e-8 in training only. Features, all known at the close on day t: 1, 5 and 22-day averages of squared returns (the HAR terms) and of Garman–Klass range variance from OHLC, the squared overnight gap, yesterday's and the 5-day return, volume relative to its 22-day average, 1, 5 and 22-day volatility of the FTSE 100 and FTSE 250, and a FTSE 100 / FTSE 250 flag. GARCH forecasts are not used as features, so the comparison stays independent. Retrained each January from 2019 on rows whose outcome was known before that date (8 fits; yearly rather than monthly keeps runtime down and slightly handicaps ML against monthly GARCH refits). Settings are chosen once on 2015 to 2018 and frozen, so test years never influence choices. Feature importance reported for the write-up. lightgbm 4.7.0.

**D59. LightGBM results; long-run features tested on 2018 and rejected by a rule set in advance**

Range glitches: the Garman–Klass cross-check in 7.4 exposed two kinds of bad OHLC data while the close was correct: single columns in pounds instead of pence (mostly autumn 2019), and bad ticks (one erroneous trade making the low or high 2 to 10 times away from a calm day's prices). Garman–Klass now ignores a day if the open is more than 10 times from the close, the low is below half of the lower of open and close, or the high is above double the higher of them; the overnight gap uses the same open check. Real crashes (FirstGroup in March 2020, Ferrexpo) pass because the open and close move too; a few borderline highs (for example BP on 29 Dec 2020) remain, about 50 of 582,254 rows, which is accepted rather than chasing further rules. Stored prices are untouched. This changed LightGBM's features, so 7.3 was re-run. Tuning on 2015 to 2017 with 2018 as validation: the best settings sat at the simple edge of the first grid, so the grid was extended; all results fell within 0.006 of each other, and by the rule the top row was frozen (15 leaves, at least 1,000 rows per leaf, 34 rounds; 0.0005 ahead of 4 leaves, 20,000 rows, 59 rounds). On 2018 LightGBM scored about −7.28 against −7.18 for EWMA. Test results (2019 onwards, 582,254 shared rows, QLIKE): LightGBM is the best single model for the FTSE 100 (−7.055 against −7.041 for GJR) but behind GARCH and GJR for the FTSE 250 (−6.990 against −7.017 for GJR); overall GJR −7.024, GARCH −7.021, LightGBM −7.010, HAR −6.994, EWMA −6.974. The settings chosen by the rule did worse on the test years than the near-tied alternative had before the fix; the rule is kept anyway, because switching after seeing test results would be tuning on the test set. The lesson for the write-up: setting choices within validation noise can still move test results, so single-model rankings this close should not be over-read. Range-based features carry most of the model (Garman–Klass weekly about 50% of gain), then 5 and 22-day return volatility; market, volume, overnight and direction are barely used. A per-company long-run level (250-day averages) was tested on 2018 only, with the rule fixed before looking (keep only if QLIKE improves by more than 0.006): it improved by 0.0040, so it was rejected. The experiment stays in notebook 7.3 as the record.

**D60. Final comparison plan: three scores, calm versus stressed, significance tests, and a selection rule fixed in advance**

Notebook 7.4 compares all models on shared rows by QLIKE (main), MSE, and QLIKE against Garman–Klass range variance as a cross-check of the proxy; by year as improvement over EWMA; and on calm versus stressed days (stressed: FTSE 100 22-day volatility in its top 10%). Significance: Diebold–Mariano on the daily average loss difference across companies (averaging per day first, because companies move together), with Newey–West standard errors; pairs are each model against EWMA and LightGBM against GJR. The Model Confidence Set (Hansen et al., in arch) gives the set of models that cannot be told apart from the best at 90% confidence. One extra candidate is added before seeing results: the equal-weight average of GJR and LightGBM forecasts (no weights to tune, so nothing can leak). Selection rule for VaR, fixed now: the model with the best overall QLIKE among those in the Model Confidence Set; if effectively tied, the simpler one.

**D61. The GJR + LightGBM average is the volatility model for VaR**

On 582,254 shared rows (2019 to 2026, FTSE 350 members), the equal-weight average of GJR and LightGBM forecasts has the best QLIKE overall, in both indices, under the Garman–Klass cross-check and on MSE, and beats EWMA in every year. Diebold–Mariano on daily average losses with Newey–West errors: GARCH, GJR and the combination beat EWMA (p < 0.001), LightGBM beats EWMA (p = 0.02), HAR does not (p = 0.30); LightGBM and GJR cannot be told apart (p = 0.21); the combination beats GJR (p < 0.001) and LightGBM (p = 0.001). The 90% Model Confidence Set contains only the combination, so the rule fixed in D60 selects it. Why it works: LightGBM and HAR do badly in stress (2020 and the top 10% most volatile market days, where both are worse than EWMA), while GJR reacts quickly; averaging keeps LightGBM's calm-period edge and GJR's stress response, and the combination beats EWMA on calm and stressed days alike. Headline for the write-up: a simple average of the classic and ML models beats both, and the industry standard, with the margin statistically significant.

**D62. VaR and ES plan: combined volatility times a bad-day multiplier, three ways to get the multiplier, backtested per company**

For every company and day from 2019: one-day VaR at 95% and 99% and ES at 97.5% (the Basel FRTB measure). VaR is the combined volatility forecast (D61) times a multiplier q, estimated three ways: Normal; Student-t with tail thickness fitted on past standardised returns; and filtered historical simulation (the empirical quantile of past returns divided by their forecast volatility, no distribution assumed). Student-t and FHS are estimated pooled across companies from past data only, refreshed monthly. Benchmark: RiskMetrics (EWMA plus Normal), the industry-standard VaR. Backtests: breach rate against target, Kupiec (unconditional coverage), Christoffersen (independence of breaches), the Basel traffic light for 99% VaR over 250 days, the ratio of actual loss on breach days to ES, and calm versus stressed days. Tests are run per company and summarised as the share passing, because breaches cluster across stocks on crash days and pooled tests would overstate certainty. Selection rule fixed in advance: the method with breach rates closest to target that passes Kupiec and Christoffersen for the most companies; if tied, the simplest. Code in green\_stock/risk.py and notebook 8.0, merged in PR #8.

**D63. VaR results: Student-t multiplier on the combined forecast, chosen by the D62 rule; the industry standard fails**

Standardised returns on the combined forecast have standard deviation 1.007 (EWMA 1.109, so EWMA underestimates volatility by about 11%) and excess kurtosis about 28. Because the combined forecasts start in 2019, 2019 is the first estimation year and VaR is backtested from January 2020 (520,118 rows per method); multipliers are estimated monthly from all earlier standardised returns (Student-t ν about 4) and saved to Parquet, as the Student-t fits take about 13 minutes. 99% VaR breach rates (target 1%): RiskMetrics 2.10%, combined + Normal 1.52%, combined + Student-t 0.93%, combined + FHS 0.91%; loss beyond 97.5% VaR relative to ES: 1.27, 1.23, 1.03 and 1.00. Per company (354 with at least 250 days), 99% Kupiec passes: RiskMetrics 14%, Normal 57%, Student-t 88%, FHS 89%; Christoffersen 84%, 94%, 97%, 97%. Basel traffic light at 99% (company-years): RiskMetrics 37% green, 60% amber; Student-t 91% green and FHS 92% green, no red years. On stressed days the 99% breach rate rises to 1.6% (Student-t) and 1.5% (FHS) against 2.4% (RiskMetrics) and 2.6% (Normal). At 95% RiskMetrics passes Kupiec most often (94%) but its breaches cluster (71% pass Christoffersen); the fat-tailed methods pass Kupiec for about 75% of companies at 95% because one multiplier is pooled across companies with different tails (possible later improvement: per-index or per-company multipliers). By the rule fixed in D62, Student-t is selected: its breach rates are closer to target at all three levels and it passes slightly more tests overall. FHS is effectively tied and matches ES slightly better, but ES was not in the rule. Headline: the industry-standard RiskMetrics VaR fails the 99% backtest for 86% of companies; the combined volatility model with a fat-tailed multiplier passes for about 9 in 10 with no red years.

**D64. Results charts come from a module that only draws, from summary tables saved by the notebooks**

Charts are not a pipeline step, so they live in green\_stock/plots.py, and python -m green\_stock.plots regenerates every figure into reports/figures/. The numbers behind them existed only in notebook memory, and recomputing them in plots.py would need the full database load and would copy the notebooks' logic. Instead, notebooks 7.4 and 8.0 save the small tables they already print to data/interim/results/ (RESULTS\_DIR in config.py): QLIKE minus EWMA by year and by regime, breach rates, traffic-light shares, and the 99% breach rate by regime. plots.py only reads these and draws, needs no database and runs in seconds. Four charts: improvement over EWMA by year, calm versus stressed, 99% VaR breach rates against the 1% target, and the Basel traffic light by method; the README shows the first, third and fourth. LightGBM feature importance and price coverage by year are left out because they are not saved (that would mean re-running 7.3 and 5.0); either can be added later the same way. Only aggregates of our own calculations, never price or return series (D48).

**D65. Choose green data sources by fixed rules: licence first, then coverage on a fixed sample, then point-in-time history**

Each candidate source for the four D15 inputs is checked against the same list: licence (can it be stored, can scores built from it and its raw values be shown on a public site, and is it non-commercial only or attribution-required), access (bulk download or API, and whether its terms allow automated access; no LSEG sites), coverage of a fixed company sample, history back to 2015 and whether publication dates are known (D22), identifiers for matching to company IDs, and update frequency and a public methodology. A source that cannot be stored or used for a public derived score is ruled out, as FTSE Russell's files were (D36). Among the rest, higher coverage wins, then point-in-time history, then easier access. An input with no source covering at least 70% of the FTSE 100 part of the sample is collected by hand from annual reports, with a source for every row in references/. The sample is fixed before any source is checked. FTSE 100: Shell, Ithaca Energy, Rio Tinto, Fresnillo, SSE, United Utilities, Barclays, Legal & General, Tesco, Diageo, Whitbread, JD Sports, BAE Systems, Weir, AstraZeneca, Vodafone, Sage, Segro, easyJet, Croda. FTSE 250: Drax Group, Harbour Energy, Mondi, Greggs, Ceres Power. It spans high- and low-emitting sectors and leaves out investment funds (their score is a later look-through). Fixing the rules first means the choice of source is not shaped by which one makes the results look best.

**D66. Emissions intensity: reported Scope 1 and 2 emissions collected by hand from annual reports, divided by revenue**

Under D65, no structured source covers 70% of the FTSE 100 sample. None of the five 2025–26 filings checked on filings.xbrl.org (Tesco, Shell, SSE, Drax, Barclays) tags any emissions figure, because tagging them is optional. Climate TRACE matches 5 of 20 parent companies; Fresnillo's mines sit under its parent Peñoles, and Mondi appears only through subsidiaries. CDP needs a paid licence, and UK ETS verified emissions per installation are behind a registry sign-in. UK-incorporated quoted companies have had to report Scope 1 and 2 emissions and an intensity ratio in the directors' report since 2013, so the figures exist from 2015. Annual reports come from the FCA National Storage Mechanism, whose terms let users store, copy and pass on filed documents, and each row records the document and page it came from. Revenue comes from ifrs-full:Revenue on filings.xbrl.org from 2021 and from the same annual reports before that. A value counts from the annual report's NSM publication date, not its year end (D22). Climate TRACE (CC BY 4.0) is kept only as a cross-check for heavy emitters. Left for the score plan: location-based or market-based Scope 2, currency, a denominator for banks and insurers, companies not incorporated in the UK, and how much to collect by hand. The evidence for each source is in docs/green-data-sources.md.

**D67. Climate targets: SBTi validation status only, taken from the SBTi target dashboard as it stood on each date**

The input is whether a company has a near-term target validated by the Science Based Targets initiative, and at what level (1.5°C, well-below 2°C), with the net zero status alongside. SBTi lists 14 of the 20 FTSE 100 sample companies and 4 of the 5 FTSE 250, all with validated targets. Because it is the complete list of validated targets, a company missing from it has none, so the input is known for every company. Net Zero Tracker (CC BY-NC 4.0) covers 12 of 20 and 1 of 5, because it only tracks the world's 2,000 largest listed companies, so it fails D65; TPI and Climate Action 100+ need written permission for derived or automated use and are ruled out. Self-declared targets that SBTi has not validated (for example Shell's, Barclays' and Rio Tinto's) score the same as no target: unchecked claims belong to the D17 greenwashing flag, not the score. Each target's publication date sets when it starts to count (D22). SBTi keeps removed and replaced targets under statuses such as Removed and Legacy, but it is not certain every replaced target stays in the file, so the pipeline saves a dated copy of the weekly Excel file each time it runs. SBTi's terms allow storage for non-commercial use with credit and a link, but not explicitly public derived scores, so written permission from SBTi is needed before the public site launches, alongside the D21 FCA check. Evidence in docs/green-data-sources.md. Refined in D74: past status comes from each annual report.

**D68. Controversies: UK environmental enforcement records, starting with Environment Agency prosecutions and enforcement undertakings; ASA and CMA stay in the greenwashing flag**

The input counts environmental harm that a regulator has punished: Environment Agency convictions (Open Government Licence; 17,652 charges from 1998 to 2025, each with date, fine and offence, updated quarterly) and enforcement undertakings accepted by the Environment Agency (OGL, from 2019). These are complete registers of events, so under D65 a company missing from them has no record rather than missing data. In the sample, United Utilities (6 charges since 2015) and Tesco (1, in 2017) have convictions since 2015. Each record counts from its conviction or acceptance date (D22). Defendants are operating subsidiaries (for example United Utilities Water Ltd, Tesco Stores Ltd), so records are matched to listed parents through a mapping file with a source for every row. SEPA's penalties and undertakings (2022 onwards) are added only if their licence is confirmed; Natural Resources Wales could not be checked. Environment Agency pollution incidents are not used: their licence lapses after a year, and it is unclear whether they name the responsible company. ASA rulings and CMA green-claims cases stay in the D17 greenwashing flag only, so a misleading claim is not counted twice; this also keeps ASA's missing reuse terms and five-year archive out of the score. The input covers enforcement in England (and Scotland if SEPA is added), not harm abroad, so companies with mainly overseas operations, such as Rio Tinto and Fresnillo, can look clean; the dashboard labels it "UK enforcement record", and the Stage 6 news tracker (D29) is where events abroad can be added later. Evidence in docs/green-data-sources.md. Refined in D74: undertakings and defendant mappings are hand files for the sample.

**D69. Green revenue: share of segment revenue from EU Taxonomy-eligible activities, classified by hand from annual reports**

No free structured source exists: LSEG/FTSE Russell Green Revenues and S&P Trucost are paid, Wikirate (CC BY 4.0) has no taxonomy revenue metric, no openly licensed academic dataset was found, the UK government dropped its Green Taxonomy on 15 July 2025, and none of the five filings checked on filings.xbrl.org tags revenue by segment. Listed groups must report revenue by operating segment (IFRS 8), so the input can be collected for the whole sample from the same annual reports as D66. Each segment is marked green if its main activity is on the EU Taxonomy's list of eligible activities; EU legal texts can be reused for commercial or non-commercial purposes with credit (Decision 2011/833/EU), whereas the Climate Bonds Taxonomy reserves all rights. Green revenue share is green segment revenue divided by total revenue, and each segment's classification is recorded with the Taxonomy activity it matches and the annual report page. This measures eligibility, not alignment: the Taxonomy's technical screening criteria cannot be checked from public reports, and a mixed segment counts all or nothing. Company-reported Taxonomy alignment, where published, is kept as a cross-check only, because UK companies do not have to report it and few do. A value counts from the annual report's publication date (D22). Evidence in docs/green-data-sources.md. Refined in D75: the mitigation list only, as consolidated on 1 December 2026.

**D70. Licence and FCA scope: the public site stays free and non-commercial, labelled as a portfolio demonstration, and the FCA position is reviewed in July 2027**

The ESG ratings regime (SI 2025/1349, FCA PS26/22) applies from 29 June 2028, so nothing restricts the project before then. Under the FCA's guidance (PERG 19.4.3) single figures such as emissions intensity, green revenue share or SBTi status are data products, but the combined green score with sector ranks and rating bands (D16) is probably an ESG rating. Because it rates listed shares, it is also probably "likely to influence" investment decisions (PERG 19.4.10). No exclusion clearly applies. The journalist, academic and charity exclusion (article 63Z1) does not cover a private individual, and the private-use exclusion (63Z) needs a contract. So the deciding test is whether the site is run "by way of business" (PERG 2.3.3G). That test weighs continuity, a commercial element, scale, and how the activity compares with the person's other activities. Weekly updates count as continuity, but a free personal project with no income, at small scale, points to out of scope. To keep it that way, the site stays free, with no ads, paid tier, donations or sponsorship, and it is described as a portfolio demonstration of a method, not for investment decisions, with a short terms-of-use note saying so. The source licences point the same way. SBTi allows non-commercial use only (D67), while the NSM filer licence, OGL (Environment Agency), CC BY 4.0 (Climate TRACE) and EU reuse terms all allow a free public score with credit. The site credits every source on an about page. The FCA position is reviewed in July 2027, before the authorisation window for small firms (30 July to 31 August 2027). At that review there are three options: keep the site as it is, drop the public bands and ranks so only input figures are shown, or seek advice. This is a reading of the legislation and guidance, not legal advice. Evidence in docs/green-data-sources.md.

**D71. Green score coverage: hand-collected inputs for the 25-company sample from reports published 2018 to 2025, with hand-assigned NACE sectors**

Emissions (D66) and green revenue (D69) need collecting by hand, at roughly 10 to 15 minutes per company-year, so the first collection covers the fixed 25-company sample (D65) rather than the FTSE 100. It runs from annual reports published in 2018, so the first test month (January 2019) has an input, to 2025: about 200 company-years. The latest year is collected first for all 25. The first 10 company-years are timed, and that measured time, not the results, decides whether to extend to the FTSE 100. Climate targets (D67) and enforcement records (D68) are automatic and cover all companies. Revenue is entered by hand from the same report as the emissions for every year, which refines D66, and ifrs-full:Revenue on filings.xbrl.org is kept as an automatic cross-check from 2021. Each company's sector is the EU NACE section of its largest segment, assigned by hand with a source and grouped into about 6 to 8 broad sectors. Companies House SIC codes were rejected because listed parents are often filed as head offices (Diageo and Shell are both 70100), and ICB belongs to FTSE Russell. NACE is also the code system the EU Taxonomy uses, so sectors and green revenue line up. Collected rows live in references/green/ with a document and page for each. The NSM filer licence allows them to be published, which makes the score reproducible. Refined in D75: the sector groups, the collection method and the extension rule are fixed.

**D72. Green sub-scores: four inputs, each scored 0 to 100 on fixed rules, using only data published before each month starts**

Scores are calculated on the first day of each month from January 2019. An input counts only if it was published strictly before that day: annual reports from their NSM submission date, SBTi targets from date_published (refined in D74: the status stated in each annual report), EA records from their action date (D22). Fixed rules, rather than ranks, let a whole sector score badly.
- **Emissions intensity:** Scope 1 plus location-based Scope 2 in tCO2e, divided by revenue in £m. It scores 100 at 10 t/£m or less and 0 at 1,000 or more, in a straight line on a log scale between. Location-based Scope 2 is used because SECR reports it consistently, and market-based figures can be lowered by buying certificates. Non-sterling revenue is converted at the Bank of England annual average rate (changed in D75 to ECB reference rates).
- **Climate targets:**
  - no validated target, including commitments: 0
  - near-term well-below 2°C: 50
  - near-term 1.5°C: 75
  - 1.5°C plus a validated net zero target: 100
- **Controversies:** 100 minus 25 for each Environment Agency conviction case or enforcement undertaking in the previous 3 years, with a floor of 0. A case is one defendant on one action date, because the EA file lists each charge separately.
- **Green revenue:** the Taxonomy-eligible share of revenue times 100.

**D73. Green total, sector rank and absolute rating**

The total is the equal-weight mean of the sub-scores available. A company needs at least 3 of the 4, or it gets no score that month. Equal weights are the most transparent choice (D14), and no evidence was found for any other weighting. The sector rank is the total's percentile within its sector group (D71), with no rank for a group of fewer than 3 scored companies. The absolute rating bands the total: A 80 or more, B 60 to 80, C 40 to 60, D 20 to 40, E below 20. Known limitations, shown on the dashboard:
- Banks' own emissions are small next to what they finance, so the absolute rating flatters them, and the sector rank is the fair view.
- Biogenic CO2, such as Drax's biomass, is outside Scope 1 under the GHG Protocol.
- Enforcement covers England only (D68).

The greenwashing flag (D17) is planned separately once the score works. Refined in D87: which report is in force, the score formulas, sector rank and rating edges.

**D74. Climate target status is taken from each annual report, and EA undertakings and name mappings are hand files for the sample**

The SBTi file keeps only each company's latest target, re-dated when it is updated: Croda committed in 2019, but its targets are dated September 2025. So the file cannot show what a company's status was on an earlier date. Instead, each annual report's stated SBTi status is recorded during hand collection (near-term target validated or not, at 1.5°C or well-below 2°C, and net zero validated or not), dated by the report's NSM publication date as for emissions (D72). The current SBTi file is the cross-check for the latest year, and the weekly dated copies still start now, so later history comes straight from SBTi (refines D67). gov.uk lists Environment Agency enforcement undertakings only from July 2024, as free text, so the sample's undertakings are entered by hand in references/green/ea_undertakings.csv with the EU reference, accepted date and source. Prosecutions stay automatic from the EA file, where a case is one defendant on one date of action (refines D68). SBTi company names and EA defendant names are mapped to company_id by hand for the 25 sample companies (sbti_names.csv, ea_defendants.csv), with a source for every row. EA defendant names vary in case and suffix, and similar names belong to unrelated firms (Weir Waste Services is not The Weir Group), so each defendant name is listed exactly. Covering every company later means adding rows, not changing code.

**D75. Collection rules for the hand-collected inputs: figures as published, group-wide emissions, ECB exchange rates, the EU Taxonomy mitigation list, eight sector groups and a timing rule for extending**

These rules are fixed before any annual report is read for the score, so the data cannot shape them.
- **As published:** each report's figures for its own year are used as printed in that report. Later restatements are ignored, because a restated figure was not known on the earlier date (D22).
- **Group-wide emissions only:** Scope 1 and location-based Scope 2 must cover the whole group. Quoted companies have reported global figures since 2013. A year with only UK figures, or no location-based Scope 2, is left blank rather than estimated.
- **Revenue:** the top line of the income statement, in the reporting currency, in millions. That is "Revenue", or "Total income" for banks and insurers, and the label used is recorded with each figure.
- **SBTi status:** a report that doesn't mention SBTi is recorded as having no validated target (D74).
- **Exchange rates (changes D72):** the Bank of England's exchange-rate data is partly licensed from LSEG and can't be republished without LSEG's consent. Annual averages of the ECB euro reference rates are used instead, crediting the ECB, with GBP per USD worked out from EUR/USD and EUR/GBP. Each financial year uses the average for the calendar year in which most of it falls.
- **Green revenue (settles the open points in D69):** a segment counts as eligible only if its main activity is on the climate change mitigation list (Annex I of Delegated Regulation 2021/2139), as consolidated on 1 December 2026. A copy of that list is kept. Adaptation and the other four environmental objectives are left out, because almost any activity can qualify under adaptation.
- **Sector groups (completes D71):** each company is placed by the NACE code of its largest segment, using fixed groups:
  - Energy: B05–B06, B09.1, C19
  - Utilities: D, E
  - Materials: B07–B08, C16–C17, C20, C22–C24
  - Industrials: C25–C30, C33, F, H, N
  - Consumer: C10–C15, C31–C32, G, I
  - Health: C21, M72, Q
  - Technology and telecoms: J
  - Financials and property: K, L

  Groups with fewer than 3 scored companies show "too few peers" (D73). Groups are never merged to get around this.
- **Method and extension (completes D71):** Claude drafts each row from the report with page numbers, and every figure is checked against its page before it is entered. If the first 10 company-years average 15 minutes or less, the latest year is extended to the FTSE 100 once the sample is done. That is about 19 hours for 75 more companies. Otherwise the score stays on the sample.

Refined in D76: one emissions boundary per company over time, and fuel trade counted as Energy. Refined in D77: reconciling segment rows, and no gas or nuclear activities. Refined in D78: an unlabelled Scope 2 counts as missing. Refined in D79: insurers without a Total income line use the total revenue in their notes. Refined in D80: a validated target of unstated level is recorded as WB2C. Refined in D81: the extension rule is applied to the first 10 timed back-year rows. Refined in D82: back-year reports may come from company websites, dated by the NSM filing. Refined in D83: a report with no usable NSM date counts from 6 months after its year-end. Refined in D84: a report with no usable NSM date is dated by the company's own announcement where one exists. Refined in D85: back-year reports are dated 6 months after their year-end.

**D76. Pilot refinements to the collection rules: one emissions boundary per company over time, and fuel trade counted as Energy**

The Tesco and Shell pilot found two gaps in D75.
- **One boundary per company:** some reports give emissions on more than one boundary. Shell's 2024 report has an operational-control table under UK regulations, and from 2024 a separate figure for the consolidated accounting group. The boundary used is the one the company reports under UK regulations (SECR), which it has used every year, usually operational control. So each company's series stays on one boundary, and the boundary is noted on each row.
- **Fuel trade is Energy:** Shell's largest segment by revenue is Marketing (fuel retail and wholesale), and the D75 table put all of NACE section G in Consumer. G46.71 (wholesale of fuels) and G47.30 (retail sale of automotive fuel) are added to the Energy group, in line with standard sector classifications. No score threshold changes.

**D77. Segments that don't sum to revenue are recorded with reconciling rows, and the gas and nuclear Taxonomy activities don't count**

Batch 1 found two more gaps in D75.
- **Reconciling rows:** segments use third-party revenue where the report gives it. Where the segment table includes equity-accounted shares or inter-segment sales, as at Rio Tinto, the segments are recorded as shown, and the reconciling lines are added as rows marked "reconciling", which may be negative. So every company-year still sums to revenue, and the 2% check still works. Green share is eligible segment revenue divided by total revenue, capped at 100%.
- **No gas or nuclear:** the gas-fired power and nuclear activities added by Delegated Regulation 2022/1214 (4.26 to 4.31) don't count as eligible, because counting fossil gas power as green revenue would undercut what the input is meant to show. Other later additions to the mitigation list stay in.

**D78. An unlabelled Scope 2 counts as no location-based Scope 2**

If a report gives Scope 2 without saying whether it is location-based or market-based, the year's emissions are left blank, as under D75. The two methods can differ several-fold (Croda 2024: 15,900 t market-based against 70,403 t location-based), so a figure whose method is unknown can't be compared with the others. Found in batch 3: Mondi 2024 is left blank, although its report gives Scope 1 (1.54 MtCO2e).

**D79. An insurer with no Total income line uses the total revenue given in its notes**

Under IFRS 17 an insurer's income statement may have no "Total income" line, and its top line is insurance revenue only. In that case revenue is the total revenue from contracts with customers that the notes give (insurance revenue, fund management fees and other operational income), with its label recorded. This keeps fee businesses such as asset management in the denominator, gives a figure that the reported breakdown sums to, and leaves out investment return, which is mostly market gains passed to policyholders and would make the intensity swing with markets. Found in batch 4: Legal & General 2024 uses Total revenue of £12,689m rather than insurance revenue of £10,574m and investment return of £21,744m. Its 2024 report was read from the PDF filed on the NSM on 19 March 2025, because the tagged copy was filed in January 2026.

**D80. A validated target whose level the report doesn't state is recorded as well-below 2°C**

If a report says SBTi validated its near-term target but doesn't say at what level, the status is recorded as WB2C. SBTi only validates targets at well-below 2°C or 1.5°C, so WB2C is the lowest level that "validated" can mean, and it uses only what the report states. Working the level out from the reduction rate would mean judging targets ourselves, which doesn't work for intensity targets; recording none would treat a validated target as no target, which the report contradicts. A 1.5°C level is still recorded where the report states it, or where it states a validated net zero target, since the SBTi Net-Zero Standard requires 1.5°C near-term targets. Found in batch 5: Ceres Power 2024 and easyJet 2025.

**D81. The extension rule uses timed back-year rows, because the latest-year minutes were estimated**

The minutes logged for the 25 latest-year rows were estimated afterwards (5 for each), not timed, so they can't settle the extension rule (D75). Instead, the first 10 back-year company-years are timed while they are checked, and the rule is applied to their average: 15 minutes or less extends the latest year to the FTSE 100 once the sample is done. The estimated rows are labelled "minutes estimated" in collection_log.csv.

**D82. Back-year reports may be taken from the company's website, dated by the NSM filing**

For the back years, the User reads each report's submission date and reference from the NSM, and Claude downloads the same annual report from the company's investor website, because the NSM's terms ban automated access and downloading about 175 reports by hand would take hours. The publication date and the document reference still come from the NSM filing, so no look-ahead is unchanged. Rows taken from a website copy say so in their notes, so the spot check can compare them with the filed version. If a website copy can't be found or doesn't match, the User downloads the NSM copy.

**D83. A report with no usable NSM date counts from 6 months after its year-end**

The NSM holds no filing for some reports published before 2021 (Shell's reports published in 2018 to 2020, BAE Systems' report published in 2021), and for others it shows a date on or before the report's own year-end (31 December placeholders on older records), which can't be a submission date. For these reports, `published` is set to 6 months after the financial year-end. UK listed companies must publish their annual financial report within 4 months of the year-end (DTR 4.1.3), and in 2020 the FCA allowed 2 more months because of Covid, so every report in the sample was public by then: the rule date is never earlier than the real one, and no look-ahead holds. It is the same for every company and needs no searching of other sites, and it keeps the 2018 and 2019 years, so January 2019 still has inputs (D71). A real NSM date is always used where one exists. `nsm_filings.csv` keeps what the NSM shows, placeholders included; the `reports.csv` row says "published set to year-end + 6 months (D83)", and its document is cited as "(company website; no usable NSM filing)". If the report can't be found on the company website either, that year stays empty.

**D84. A report with no usable NSM date is dated by the company's own announcement of it, where one exists**

D83's fallback is safe but late: Tesco's own news page shows its 2018 and 2019 annual reports announced on 10 May 2018 and 14 May 2019, while D83 would date them 31 August. On the latest years Tesco's announcements match the NSM to the day. So where the NSM has no filing, or only a placeholder, `published` is the date of the company's first regulatory announcement that the annual report has been published or made available, as shown on the company's own website. A press release only counts if it says the report is available that day. Only the company's own site is used, never London Stock Exchange or other LSEG pages (D65). If the company keeps no such announcement, D83 applies. The NSM date always takes priority, and `nsm_filings.csv` still records only what the NSM shows. The `reports.csv` row's note gives the announcement's title, date and page address, and says "published from company announcement (D84)".

**D85. Back-year reports are dated 6 months after their year-end, not by their NSM filing**

Finding each back-year filing on the NSM by hand took longer than reading its figures was expected to: after batch 1, SSE and Barclays, about 120 lookups were left. So every report published before 2025 now has `published` set to 6 months after its financial year-end, the same date D83 gave the reports the NSM had no usable date for. No look-ahead still holds: UK listed companies must publish within 4 months of the year-end (DTR 4.1.3), 6 in 2020, and on the 60 filings already dated from the NSM the rule date was never earlier than the real one. It was a median of 109 days later (56 to 138). The cost is that each report starts counting about 3½ months late, the same for every company, which matters little for slow-moving annual inputs. The latest year (reports published in 2025) keeps its NSM dates. D82 still applies to where the reports come from; D84 is no longer needed for the back years. `nsm_filings.csv` is kept, with no more rows added, as the record of the real dates found and the evidence for the lag. The rule is checked once, when the green scores are first built and before any backtest result is looked at: on the company-years with a real NSM date, each month's A to E rating (D73) is worked out with both dates. If the rating differs in more than 10% of those company-months, the lag counts as noticeable, and the back years go back to NSM dates collected by hand. The check compares ratings only, never returns or backtest results. Result, when the scores were first built (notebook 9.0): 1.6% of 308 company-months differ, so the dates stand.

**D86. An insurer's revenue is left blank when its only top line includes investment return**

Before IFRS 17 (reports for 2022 and earlier) an insurer's income statement has no revenue line, only "Total income", which includes the investment return on assets held for policyholders. Legal & General's swung from £40.5bn in 2017 to £1.3bn in 2018 and minus £89.3bn in 2022, so as a denominator it would make emissions intensity and green revenue share move with markets, not with the business, and a negative year can't be used at all. D79 already keeps investment return out of insurer revenue under IFRS 17; for these years the notes give no total without it. So `revenue_m` is left blank, the year has no segment rows, and its emissions and SBTi status are still collected. The note records the Total income figure and says "Revenue blank (D86)". Those years have no emissions intensity or green revenue sub-score. Found in back-year batch 4: Legal & General 2017 to 2022. Revenue is not rebuilt from parts of the income statement, because that would be a figure the company never reported (D75).

**D87. Green score details: which report is in force, the score formulas, sector rank and rating edges**

D72 and D73 set the scores. These details are fixed before any score is computed, so the results cannot shape them.
- **Report in force:** each month uses the latest report published strictly before the 1st of that month. It stays in force until a newer report is published, and lapses 24 months after its own year-end. So a company that stops reporting drops out rather than keeping old figures for ever.
- **Months:** scores run from 1 January 2019 to the 1st of the month they are built.
- **Emissions intensity:** the score is 100 × (3 − log10 x) / 2, clipped to 0 to 100. Here x is Scope 1 plus location-based Scope 2 in tonnes per £m of revenue, converted at the ECB rate for the financial year's calendar year (D75). It is missing if either emissions figure or revenue is blank.
- **Green revenue:** non-reconciling segments with a Taxonomy activity, divided by `revenue_m`, times 100, capped at 100 (D77). It is missing if revenue is blank (D86).
- **Controversies:** cases dated on or after the same day 3 years earlier, and before the 1st, each cost 25 points, with a floor of 0. A company with no records scores 100.
- **Total and rank:** the total needs at least 3 of the 4 sub-scores (D73). The sector rank is the percentile of the total within its group that month (the top company is 100, ties averaged), and a group with fewer than 3 scored companies gets no rank.
- **Rating:** each band includes its lower edge: A ≥ 80, B ≥ 60, C ≥ 40, D ≥ 20, E < 20.

**D88. Greenwashing flag rules: offset reliance and upheld green-claims cases**

D17 sets two signals. These rules are fixed before any claim, ruling or case is collected, so the results cannot shape them. No flag means "no evidence found", not "clean" (D20).
- **Offset reliance:** this signal is on in a month when the report in force (D87) makes an offset claim and its emissions are flat or rising.
  - **What counts as an offset claim:** the report says that the company, an operation, or a product or service it sells is carbon neutral, climate neutral, net zero (achieved, not a target) or carbon negative, relying at least partly on carbon credits or offsets. It also counts if the report says the company buys or retires credits or offsets to compensate its own emissions.
    - Products sold as carbon neutral count when the company buys the credits itself, even if customers opt in, as with Shell's carbon-neutral driving.
    - The report itself must say the claim uses offsets or credits. A claim to be carbon neutral with no mention of how it was reached doesn't count, even if the standard behind it usually involves offsets (as with Diageo's 2021–2022 distilleries).
    - The company's own offset projects count when the report says they offset its emissions, even without certified credits (as with JD Sports' tree planting in 2024).
  - **What doesn't count:** targets to neutralise residual emissions in future, offsets customers choose to buy, and renewable energy certificates.
    - **Printing notes:** a note that the printed report or its paper is climate neutral or carbon balanced is the printer's label, not a claim about the company's operations or products.
    - **Compliance credits:** credits surrendered because a law requires it, such as Australia's Safeguard Mechanism, are not a claim. Only voluntary credits count.
  - **Search terms:** each report is searched for "carbon neutral", "climate neutral", "net zero", "carbon negative", "offset", "carbon credit", "verified emission reduction" and "VER". A report with no row was searched and showed no claim.
- **Flat or rising:** Scope 1 plus location-based Scope 2 fell by less than 2% from the company's previous report, both years as published. If either year is blank (D78), the signal stays off.
- **Misleading green claims:** this signal is on in a month when an upheld ASA ruling under the environmental claims rules (CAP Code section 11 or BCAP section 9) is dated on or after the same day 2 years earlier, and before the 1st. CMA action on green claims counts the same way: an investigation opened, undertakings accepted or court action.
  - The ruling can be against the company or one of its brands or subsidiaries.
  - ASA rulings are dated by their ruling date. CMA actions are dated by the CMA's case page.
- **Flag:** the flag is on if either signal is on. Each signal is stored separately, so the dashboard can say why.
- **Known limit:** the ASA keeps rulings online for only 5 years, so months before about December 2023 may miss older rulings. The dashboard says so.
- **Penalty:** how far the flag lowers the score is still open. It will be fixed once the flag counts are known, but before any backtest result is seen.

## 3. Build Plan

Seven stages, each usable on its own: data foundation, risk engine, green score, strategy backtest, local dashboard, news and legal tracker, then deployment.

### Stage 1: Data foundation (done)

Done when there is a clean table of daily returns for every company that has been in the FTSE 350, including companies that have since left, stored in PostgreSQL.

- [x] Repo, Python environment, folder structure (D33) and hosted PostgreSQL database
- [x] Historical index membership from Wikipedia page history (D35 to D37, D39 to D47, D49)
- [x] Daily adjusted prices for past and present members and both indices, cleaned and checked (D48, D50 to D53)
- [x] Daily log and simple returns (D54)

### Stage 2: Risk engine (done)

- [x] Volatility forecasts: EWMA, GARCH, GJR, HAR, LightGBM and their combination (D55 to D61)
- [x] VaR and Expected Shortfall with backtests (D62, D63)
- [x] Results charts (D64)

### Stage 3: Green score (in progress)

- [x] Source selection rules and company sample (D65)
- [x] Data sources for emissions intensity, climate targets, controversies and green revenue (D15, D66 to D69)
- [x] Licence and FCA scope check (D21, D70)
- [x] Green score plan (D71 to D73)
- [x] Automatic inputs: SBTi targets and Environment Agency enforcement (PR #14)
- [ ] Hand collection for the 25-company sample, 2018 to 2025
- [ ] Score calculation, tests and notebooks 9.0 and 9.1
- [ ] Greenwashing flag (D17)

### Stages 4 to 7

Strategy backtest, local dashboard, news and legal tracker, deployment. Each is planned in detail when it starts.

## 4. Open Questions

- How much the greenwashing flag should lower the score. Decide once the flag counts are known, before any backtest result is seen (D88).
- Written permission from SBTi to show scores derived from its data publicly (D67).
- Review the FCA ESG ratings position in July 2027, before the small-firm authorisation window (D70).
- Mapping regulator records for operating subsidiaries and brands (Environment Agency, SEPA, ASA, UK ETS) to their listed parent companies.
- A free or cheap source of prices for delisted UK companies, to reduce survivorship bias in early backtest years (D50).
- Wider green score coverage (FTSE 350) through automated drafting with sampled verification. Revisit once the sample is done, using the timed minutes and the verified rows as a test set; it would need its own rules, fixed before any results (D71, D75).
- A look-through green score for investment funds (weighted average of their holdings' scores, with coverage shown), as a later stage.
- Detailed plans for stages 3 to 7, made as each stage starts.
