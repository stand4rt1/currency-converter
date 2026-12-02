# Implementation Plan: Desktop Currency Converter

**Branch**: `001-currency-converter` | **Date**: 2026-12-02 | **Spec**:
[spec.md](./spec.md)

**Input**: Approved feature specification and user-provided technology stack.

## Summary

Build a small Python 3.14 desktop application with a Russian Tkinter/ttk
interface. The app retrieves the official BNM XML rate set, normalizes each
quote for its nominal amount, and converts through MDL using `Decimal`.
`urllib.request` and `xml.etree.ElementTree` handle rate retrieval; a validated
JSON file provides offline rates. Calculations use a Decimal context of at
least 50 significant digits, increased for longer user inputs, and round only
when formatting the final result. The design uses only Python standard-library
modules and keeps UI, conversion logic, provider, and cache responsibilities
separate.

## Technical Context

**Language/Version**: Python 3.14

**Primary Dependencies**: Tkinter/ttk, `urllib.request`,
`xml.etree.ElementTree`, `decimal.Decimal`, `json`, `unittest`, and
`unittest.mock`; all are part of the Python standard library (Tkinter requires
a Tcl/Tk-enabled Python installation).

**Storage**: One versioned JSON rate-cache file in the user's application data
directory; no database.

**Testing**: `unittest` and `unittest.mock`; no third-party test dependencies.

**Target Platform**: Desktop; the quickstart targets Windows. Python's Tkinter
availability must be confirmed on each supported distribution.

**Project Type**: Desktop application

**Performance Goals**: Show a calculated result within one second once rates
are available, as required by SC-006. Network requests use a 10-second
`urlopen` timeout and run outside the GUI event loop.

**Constraints**: Offline conversion from the last valid cached rate set;
Russian user-facing UI; English identifiers and documentation; exact decimal
arithmetic; only official BNM rates; no unnecessary external dependencies.
Never replace valid cache data with an incomplete or invalid rate set.

**Scale/Scope**: One desktop window, six supported currencies, one BNM rate
source, one local cache file, and unit tests for critical logic and failure
cases.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle or gate | Status | Plan evidence |
|---|---|---|
| Simple modular architecture and separation of concerns | PASS | Separate UI, conversion, provider, and cache modules; `main.py` wires them. |
| Exact monetary arithmetic | PASS | Parse numeric values from strings as `Decimal`; normalize nominal values and round only for display. |
| Official BNM rates and offline operation | PASS | BNM XML is the sole live source; a validated last-successful rate set supports offline conversion. |
| Input validation and graceful errors | PASS | Validate before conversion; expected provider/cache errors become Russian user messages without fabricated results. |
| Critical unit tests | PASS | `unittest` covers arithmetic, rounding, validation, XML parsing, caching, and fallbacks. |
| English identifiers/docs and Russian UI | PASS | Source and plan artifacts are English; all user-facing labels and errors are Russian. |
| No unnecessary dependencies and reproducible execution | PASS | Standard library only; quickstart states Python/Tk prerequisites and exact commands. |
| Spec-Driven Development and feature branch/PR workflow | PASS | This plan traces design to the feature spec; implementation proceeds as feature work and is reviewed in a pull request. |

**Pre-research gate**: PASS. No constitution conflicts or unjustified
complexity identified.

**Post-design gate**: PASS. The proposed modules maintain the required
boundaries; no extra runtime package or additional application module is
introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-currency-converter/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── bnm-xml.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
main.py
ui.py
converter.py
rate_provider.py
cache.py
tests/
├── test_converter.py
├── test_rate_provider.py
├── test_cache.py
└── test_workflow.py
```

**Structure Decision**: Use the user-requested root-level modules and `tests/`
directory. `main.py` is the composition root and coordinates the conversion
workflow. `ui.py` owns widgets and user interaction only. Domain calculations
remain in `converter.py`; BNM transport/XML parsing remain in
`rate_provider.py`; JSON persistence and validation remain in `cache.py`.
Tests use standard-library fixtures and mocks rather than live BNM requests.

## Architecture and Module Responsibilities

| Module | Responsibility | Boundary |
|---|---|---|
| `main.py` | Construct cache, provider, converter, and UI; coordinate refresh, cache fallback, and conversion. | Composition and use-case orchestration only; no widget construction or XML/JSON parsing. |
| `ui.py` | Russian ttk form, amount/currency selection, swap action, validation feedback, result/source/date display. | Calls injected application callback; performs no rate retrieval or monetary conversion. |
| `converter.py` | Validate conversion inputs, normalize a quote to MDL per currency unit, calculate cross rates, and apply display rounding. | Pure Decimal-based domain functions; no file, network, or GUI access. |
| `rate_provider.py` | Request the dated BNM XML document, parse and validate its date and currency entries, and return a rate set. | No cache or UI access; transport and XML errors are surfaced as explicit provider errors. |
| `cache.py` | Load, validate, and atomically save the latest valid rate set as versioned JSON. | No network or GUI access; corrupt or unsupported cache data raises an explicit cache error. |
| `tests/` | Exercise unit and workflow behavior without requiring live network access or opening a GUI for business-logic tests. | Mock `urlopen`, temporary cache locations, and deterministic XML/JSON fixtures. |

Network and cache operations run in a worker thread so the Tk event loop stays
responsive. A thread-safe queue returns results to the UI thread; only the UI
thread updates widgets. The network timeout is 10 seconds. A timeout or
retrieval failure triggers a validated-cache fallback; if no usable cache
exists, the workflow reports a recoverable error in Russian.

## Testing Strategy

- **Conversion unit tests**: each supported currency, MDL identity rate,
  nominal normalization, cross-currency direction, same-currency conversion,
  exact Decimal handling, final two-place half-up rounding, displayed rate
  precision, and invalid amounts/currency codes.
- **Provider unit tests**: fixture XML with `Nominal=1` and `Nominal>1`,
  required supported currencies, decimal parsing, publication/effective date,
  malformed XML, missing/duplicate currencies, invalid nominal/value, and
  request timeout/network errors. Mock `urllib.request.urlopen`; do not rely on
  BNM availability in the test suite.
- **Cache unit tests**: JSON round-trip without float conversion, schema and
  field validation, absent cache, malformed/corrupt JSON, incomplete data, and
  preservation of an existing valid cache after a failed/invalid update.
- **Workflow tests**: fresh BNM rates win; provider/network errors use the
  last valid cache; an unusable or missing cache yields an explicit error;
  cached results are marked as cached; invalid new rates never replace valid
  cached data.
- **GUI smoke checks**: run the quickstart manually to verify Russian labels,
  selection, swap, input feedback, result metadata, and responsiveness while a
  mocked or deliberately delayed request is in progress.

Run the automated suite with:

```powershell
py -3.14 -m unittest discover -s tests -v
```

## Complexity Tracking

No constitution violations or additional architectural complexity are
proposed. The standard-library worker thread and queue are limited to keeping
blocking network I/O out of Tk's event loop.
