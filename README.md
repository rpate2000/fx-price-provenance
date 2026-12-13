# FX Price Provenance

[Download the full source and test suite](fx-price-provenance-source.zip). The archive preserves the folder layout used by the commands below; extract it before running them. The browser demo runs directly from this repository.


**A point-in-time market data quality audit, not an FX forecasting dashboard.** An operations analyst must decide whether enough independently sourced inputs support an illustrative reference rate. The demo freezes what was observable at the chosen second, exposes each rejection, and exports the evidence needed to reproduce the hold or release.

[Open the interactive quote tape](https://rpate2000.github.io/fx-price-provenance/)

## Decision in 30 seconds

1. Open session **A**, pair **USD/INR**, at **T+35 seconds**. With a 15-second age limit, a 7-basis-point band, and three independent supplier groups required, the release is **83.192096** synthetic INR per USD. Five independent groups qualify; feed E is outside the band.
2. Read the arrival chronology above the quote tape. Hollow circles mark source timestamps, filled squares denote delivery, and the link represents transport delay. The freshness line and row labels update when thresholds change; the as-of cut only includes messages already delivered.
3. Change the age limit to **8 seconds**, the band to **4 bps**, group requirement to **5**, supplier universe to **Core only**, and exclude feed **B**. Only **two groups** qualify, so the board **holds** instead of releasing a rate.
4. Download the CSV. It records the selected setting, the observed and arrived timestamps, quote age, independent group, departure from centre, rejection reason, actual quorum, and final decision. The metric summary distinguishes a new scope from a decision-rule change.

All sessions, quotes, issuers and policies are fictional. The thresholds do not represent an exchange or regulatory fixing process. Do not use the output for trading, valuation, or compliance.

## How a decision is formed

- **As-of evidence.** The timestamp of a quote and the timestamp of delivery are different. The SQLite query admits only records already observable; it selects the latest quote-time for each feed, breaking ties by arrival and sequence. A newest invalid message does not revive an older valid record.
- **Independent groups.** Identify eligible observations by validity, maximum age, supplier tier, and manual exclusion. Form one representative median per independent group, then take their median.
- **Frozen outlier band.** Compare each remaining quote to the provisional centre in basis points. Recalculate one representative per surviving group. If groups fall below quorum, hold. Otherwise publish the median of the surviving representatives.
- **Limits.** Independent ownership is a synthetic known dimension, not something inferred from co-movement. This is an illustrative single-pass band, not a manipulation detector; a biased majority can move the provisional centre. The display rounds to six decimals. The CSV also includes each quote in integer millionths. This prototype does not detect crossed markets, model exchange holidays, or ingest a live feed.

## Full-scale verification, separate from the browser demo

The generator produces **6,362,400 quote observations**: 550 sessions × 6 currency pairs × 241 sequence slots × 8 vendor feeds. A quote has a source event time, a later arrival time, a price in integer millionths, a validity field and a supplier hierarchy. The streams include late arrivals, invalid recent updates, shared-origin groups, isolated outliers, session drift and clustered lags. Each pair/session is generated separately; duplicate supplier ancestry is intentional, not treated as independent evidence.

Run `python audit.py --audit` for an audit of the entire corpus. It streams the generated events, retaining only one pair/session’s candidate quotes at a time. It reconstructs all **16,500** audit decisions (five observation seconds for every session/pair) from the newest observable message for each feed; no records arriving after the chosen cut are considered. The standard policy is 15 seconds, 7 bps and a quorum of 3 independent groups; the tightened audit policy uses 8 seconds, 4 bps and a quorum of 5 (both include all tiers with no manual exclusion). [The checked-in aggregate proof](full-scale-audit.json) includes both hold/release distributions, counts by pair and feed, invalid and aged arrivals, and a reproducible integer-price checksum. The measured run released **16,489** and held **11** under the standard policy, versus **10,693** released and **5,807** held under the tighter policy. The corpus contains **64,800** invalid messages and **1,749,782** observations already more than 15 seconds old on arrival. The proof is a small evidence file, not a raw data dump.

## Evidence of technical skills

| Skill | Working evidence | Checks |
| --- | --- | --- |
| SQL point-in-time selection and event data quality | `audit.py` selects observed quote records with a partitioned `ROW_NUMBER()` and separate source/arrival time checks | `test_sql_point_in_time_and_tie` |
| Python analytics, measurement and reproducible simulation | `audit.py` builds 6,362,400 deterministic quote observations across 550 sessions, 6 pairs, and 8 feeds; separately evaluates medians and quorum | `test_scale`, `test_quorum_counts_groups_not_feeds`, `test_empty_universe` |
| Dashboard design and evidence export | `docs/index.html`, `docs/app.js` and `docs/style.css` provide eight independent inputs, a per-feed dispersion plot, an arrival chronology, an adaptive change summary, and a CSV for Excel or SQL | browser checks for hold/release, reset and export |
| JavaScript rules and UAT | `docs/rules.js` implements the public decision; `tests/test_audit.py` compares it to the independently implemented Python rule | 2,556 fixture/policy comparisons: four sessions × three pairs × 71 seconds × three policy sets |

## Run locally

Python 3.10+ and Node 18+, no npm install or external API needed. The browser fixture covers four sessions and three pairs at 71 as-of seconds (852 snapshots). It is a small slice, not the full corpus.

```sh
python audit.py --sample
python audit.py --audit
python -m unittest discover -s tests -v
python -m http.server 8000 --directory docs
# Optional: materialize the full synthetic dataset to an unused SQLite filename or CSV.
python audit.py --db synthetic-fx.sqlite --csv synthetic-fx.csv
```

Open `http://127.0.0.1:8000`. The design uses a sage field-notebook surface, aubergine holds, a ruled monospaced tape, and aligned per-feed distance marks. Colour is supplementary: each outcome is also written on the tape. On a narrow screen the table scrolls separately and is keyboard-focusable.
