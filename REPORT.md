# Laboratory Work 3: Spec-Driven Currency Converter

## Title and objective

**Title:** Desktop Currency Converter Using Spec-Driven Development

**Objective:** Specify, plan, implement, and test a small desktop currency
converter that uses official National Bank of Moldova (BNM) exchange rates for
MDL, EUR, USD, RON, UAH, and GBP. The work demonstrates a traceable workflow
from project principles and functional requirements through architecture,
implementation tasks, and automated verification.

## Spec-Driven Development methodology

Spec-Driven Development (SDD) makes reviewed requirements and design artifacts
the source of truth for implementation. Work proceeds in a traceable sequence:

1. Establish project principles and constraints.
2. Specify user goals, acceptance scenarios, functional requirements, and
   measurable success criteria.
3. Research external interfaces and choose an architecture.
4. Break the design into dependency-ordered implementation and test tasks.
5. Analyze artifacts for conflicts, missing coverage, and unresolved decisions.
6. Implement against the specification and validate with automated tests.

The project artifacts use English identifiers and documentation, Russian
user-facing UI, Decimal arithmetic, official BNM data, offline caching, and
standard-library dependencies. See the [constitution](.specify/memory/constitution.md),
[feature specification](specs/001-currency-converter/spec.md), and
[implementation plan](specs/001-currency-converter/plan.md).

## GitHub Spec Kit workflow

The repository's Spec Kit artifacts record the following workflow:

- **Constitution:** [`.specify/memory/constitution.md`](.specify/memory/constitution.md)
  defines modular boundaries, Decimal monetary arithmetic, BNM/offline
  behavior, validation and error handling, testing, language rules, and the
  feature-branch/pull-request process.
- **Specify:** [`spec.md`](specs/001-currency-converter/spec.md) defines four
  prioritized user stories, acceptance scenarios, FR-001–FR-016, edge cases,
  and SC-001–SC-006.
- **Plan:** [`plan.md`](specs/001-currency-converter/plan.md),
  [`research.md`](specs/001-currency-converter/research.md),
  [`data-model.md`](specs/001-currency-converter/data-model.md), and
  [`contracts/bnm-xml.md`](specs/001-currency-converter/contracts/bnm-xml.md)
  record technology choices, module responsibilities, data contracts, and
  BNM-specific behavior.
- **Tasks:** [`tasks.md`](specs/001-currency-converter/tasks.md) decomposes
  delivery into phases, task identifiers, dependencies, acceptance criteria,
  and story mappings. The original plan had 27 tasks. T028 was added after a
  later request introduced a standalone `REPORT.md` deliverable that was not
  covered by the original README/quickstart task; it now tracks that report's
  contents and evidence requirements.
- **Analyze:** A cross-artifact analysis compared the constitution,
  specification, plan, data model, provider contract, and tasks for coverage,
  dependency consistency, testability, and semantic conflicts. It identified
  the date-field interpretation and finite Decimal precision as issues that
  should remain explicit in review.

The specification file currently says **Draft**, whereas the plan calls it
approved. This report does not change that approval state.

## Google Antigravity implementation process

The task-list instructions state that implementation work was intended for
Google Antigravity. The tasks were organized into nine phases: setup, data
models, BNM retrieval, conversion, cache, GUI, validation/error handling,
testing, and documentation/final verification. The plan calls for tests around
isolated provider and cache boundaries, mocked network behavior, and
incremental user-story acceptance.

The repository artifacts and Git commit messages do not record which coding
tool executed the implementation. Therefore, this report describes the
Antigravity workflow as the intended task-execution process and does not claim
that Antigravity ran the implementation. Git does show an application
implementation commit on the `001-currency-converter` branch; see
[Git branches and pull-request workflow](#git-branches-and-pull-request-workflow).

## Application architecture

The application separates UI, workflow coordination, conversion, rate
retrieval, and persistence:

| Module | Responsibility |
|---|---|
| [`main.py`](main.py) | Composition and conversion workflow; tries BNM first, falls back to validated cache, and dispatches blocking work through a worker thread and queue. |
| [`ui.py`](ui.py) | Russian Tkinter/ttk interface for amount entry, currency selection, swapping, results, rate date/source, cached status, and validation feedback. |
| [`converter.py`](converter.py) | Currency catalog, amount parser, request/result models, Decimal conversion, and display rounding. |
| [`rate_provider.py`](rate_provider.py) | Dated BNM HTTP request, XML parsing, required-rate validation, and provider errors. |
| [`cache.py`](cache.py) | Versioned JSON serialization, full-record validation, and atomic cache replacement. |
| [`tests/`](tests/) | Standard-library unit and workflow tests, XML fixtures, temporary cache files, and mocked network calls. |

The UI does not calculate rates or parse external data. The provider does not
access the cache or UI. The cache does not make network requests. There are no
third-party runtime or test dependencies.

## Currency conversion formulas

BNM quotes foreign currency amounts against Moldovan lei. For a BNM quote with
`Value` MDL per `Nominal` foreign-currency units:

```text
mdl_per_unit(currency) = Decimal(Value) / Decimal(Nominal)
mdl_per_unit(MDL) = Decimal("1")
```

For a source amount `A`, source currency `S`, and target currency `T`:

```text
target_per_source_rate = mdl_per_unit(S) / mdl_per_unit(T)
unrounded_target_amount = A * target_per_source_rate
```

The app uses `Decimal` rather than binary floating-point arithmetic. Working
calculations use a context of at least 50 significant digits, increased for
longer amount inputs. Final display uses `ROUND_HALF_UP`: two decimal places
for the converted amount and at most six for the rate. Same-currency
conversions return the original amount and a 1:1 rate without fetching BNM data.

## BNM XML processing and nominal normalization

The provider requests the official dated export:

```text
https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=DD.MM.YYYY
```

It parses `ValCurs@Date` and the `CharCode`, `Nominal`, and `Value` fields in
each `Valute` entry. The five non-MDL currencies must be present exactly once;
nominal and value must be positive, and values are parsed from XML text as
`Decimal`. MDL is implicit at one MDL per MDL. Invalid XML, dates, fields, or
missing rates raise a provider error. Network requests use a 10-second timeout.

The date displayed is the date associated with the BNM XML rate set, not the
local download timestamp. The XML does not provide a separate timestamp for
the first publication of an unchanged rate. Weekend and holiday behavior
depends on the dated BNM export returning the applicable latest rate set; the
automated provider tests verify requested dates and preservation of the
response date using fixture data, not a live BNM request.

## Persistent caching mechanism

The cache stores a versioned JSON record containing the BNM source, rate date,
UTC download timestamp, and each required currency's integer nominal and
decimal-string value. Decimal strings avoid a JSON float round-trip. The cache
validates the complete record when saving and loading; malformed JSON,
unsupported schema, invalid values, and incomplete rates are rejected.

Writes go to a temporary sibling file and then use atomic replacement. Invalid
new data cannot replace a valid cache. If BNM retrieval fails, the workflow
uses the last valid cached rates and marks the result as cached. The cache has
no automatic age limit; the displayed BNM date remains available to the user.

## Manual testing scenarios

These are recommended checks from the quickstart. **No manual GUI testing
result is recorded here**, and no screenshots are claimed.

1. Launch with network access; convert between different currencies and check
   the amount, target-per-source rate, BNM date, and source.
2. Swap the selected currencies; verify the amount is unchanged and the next
   result/rate direction reverses.
3. Try empty, whitespace-only, zero, negative, non-numeric, comma-decimal, and
   period-decimal inputs; verify Russian feedback and no stale result.
4. After a successful download, disable network access and convert; verify the
   cached marker and original BNM rate date. Exercise all 36 pairs if validating
   the full offline acceptance criterion.
5. With no valid cache and no network, verify a recoverable Russian error and
   no fabricated result. With a corrupt cache but available BNM, verify the
   valid response can replace it.
6. On a weekend or public holiday, compare the displayed date with the
   returned BNM XML date rather than the local download date.
7. Simulate delayed network I/O; verify the window remains responsive.

## Actual automated testing results

The suite was run from the repository root with:

```text
python -m unittest discover -s tests -v
```

**Environment:** Python 3.14.2  
**Result:** 44 tests run, 44 passed, 0 failed (0.040 seconds).

Coverage includes:

- all 36 source/target currency combinations and same-currency behavior;
- EUR-to-MDL, MDL-to-EUR, cross-currency, nominal normalization, Decimal
  precision, and half-up display rounding;
- empty, whitespace-only, zero, negative, malformed, comma, and period input;
- valid, malformed, incomplete, duplicate, and invalid BNM XML; mocked HTTP,
  URL, and timeout errors; weekend/holiday request dates;
- cache round-trip, restart persistence, missing/corrupt/unsupported/incomplete
  records, Decimal string storage, and preservation of a valid cache;
- successful online conversion, offline fallback, failure without a cache,
  corrupt-cache recovery, cache labeling, swap/recalculate, and no network
  request for same-currency conversion.

All automated HTTP calls are mocked; the test result does not verify live BNM
availability. The tests do not create a Tk window, so they do not prove visual
layout, platform-specific GUI behavior, the usability target, or the one-second
UI performance target.

## Git branches and pull-request workflow

The constitution requires feature branches and pull requests that link the
specification and tests. The observed repository state/history is:

- Current checkout during this report: `lab3-tests`.
- Branches present: `main`, `lab3-specification`, and
  `001-currency-converter`; corresponding origin refs exist for the latter two
  feature branches and `main`.
- `33676c3` records the specification/plan/task package on
  `lab3-specification`.
- `c1ab0fb` is a merge commit whose message references PR #1 from
  `stand4rt1/lab3-specification`.
- `41db435` records the desktop application implementation on
  `001-currency-converter` and is present on that branch. Its commit message
  defers the dedicated testing phase. Git history inspected here does not show
  a merged implementation pull request.

The feature-branch task file marks T001 complete, and that commit contains
`main.py`, `ui.py`, `converter.py`, `rate_provider.py`, `cache.py`, and
`tests/__init__.py`; T001 is therefore complete. T028 is complete after this
report was created and checked against the repository and test output. T027
remains open: its final pull-request preparation is not evidenced, and manual
GUI responsiveness and other non-automated acceptance checks have not been
performed.

The current `lab3-tests` working tree contains uncommitted implementation,
test, and documentation changes. No commit, push, branch switch, or new pull
request was made for this report. A root `.gitignore` now excludes Python
bytecode and common virtual-environment directories. The implementation
commit already tracks `__pycache__` bytecode files, which ignore rules do not
remove; explicit cleanup of those tracked files on the feature branch remains
repository-cleanup work.

## Known limitations and open verification

- The specification says **Draft**, while the plan describes it as approved;
  clarify the approval state before relying on the constitution's
  implementation gate.
- The spec's phrase “publication date” is interpreted as the BNM XML rate
  date. The inspected XML does not expose a distinct first-publication time.
- Repeating divisions use finite high Decimal precision rather than infinite
  mathematical precision; display rounding is explicit and tested.
- The usability criterion (9 of 10 first-time users within 60 seconds) has not
  been evaluated.
- The one-second result criterion and visual Tkinter behavior have not been
  measured manually.
- Live network behavior and weekend/holiday BNM responses were not exercised
  by the automated suite; provider tests use mocks and local fixtures.
- Cached rates remain usable regardless of age, with date/status labeling
  rather than automatic expiry.

## Conclusion

The repository contains a modular standard-library desktop converter design
and implementation, official BNM XML handling, Decimal-based cross-currency
calculation, validated offline caching, and a passing 44-test automated suite.
The Spec Kit artifacts provide requirements and traceability. Manual GUI/live
BNM verification, the stated usability and timing targets, clarification of
specification status/date semantics, and an implementation pull request remain
open. No unverified completion is claimed.
