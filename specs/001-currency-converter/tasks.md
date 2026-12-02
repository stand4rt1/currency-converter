# Tasks: Desktop Currency Converter

**Input**: Design documents in `specs/001-currency-converter/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`,
`contracts/bnm-xml.md`, and `quickstart.md`

**Execution note**: Tasks are ordered into the nine implementation phases
requested by the user. `[US1]` through `[US4]` identify the specification
stories so their implementation and independent acceptance remain traceable.
Unit tests are included because the constitution requires tests for critical
business logic and the requested workflow includes unit and integration
testing. Write each unit test before its corresponding implementation and
confirm it fails for the expected reason.

## Phase 1: Project Setup

**Purpose**: Establish the specified Python 3.14, standard-library-only project
layout.

- [x] T001 Create/checkout feature branch `001-currency-converter` and create the root-level application modules `main.py`, `ui.py`, `converter.py`, `rate_provider.py`, `cache.py`, and `tests/__init__.py`; acceptance: all paths in `plan.md` exist on the feature branch, no third-party dependency is introduced, and no feature behavior is implemented in this setup task.

## Phase 2: Core Architecture and Data Models

**Purpose**: Define module-owned data types and explicit error boundaries before
implementing rate retrieval, conversion, or persistence.

- [x] T002 [P] Define `RateQuote`, `RateSet`, and provider error types in `rate_provider.py`; use `data-model.md` definitions for `Rate Quote.currency_code`, `Rate Quote.nominal`, `Rate Quote.value_mdl`, `Rate Set.source`, `Rate Set.rate_date`, `Rate Set.downloaded_at`, and `Rate Set.rates`; acceptance: a rate set can represent each required BNM quote and its date/source metadata without converting decimal strings through float.
- [x] T003 [P] Define the supported currency catalog, `ConversionRequest`, `ConversionResult`, and conversion error types in `converter.py`; use `data-model.md` definitions for `Currency.code`, `Currency.display_name_ru`, `Conversion Request.amount`, `Conversion Request.source_currency`, `Conversion Request.target_currency`, `Conversion Result.exact_amount`, `Conversion Result.display_amount`, `Conversion Result.target_per_source_rate`, `Conversion Result.display_rate`, `Conversion Result.rate_date`, `Conversion Result.source`, and `Conversion Result.is_cached`; acceptance: domain types represent all six supported currencies, validation state, and result metadata.
- [x] T004 [P] Define cache schema version and explicit cache error types in `cache.py`; use `data-model.md` definitions for `Persistent Cache Record.schema_version`, `Persistent Cache Record.source`, `Persistent Cache Record.rate_date`, `Persistent Cache Record.downloaded_at`, `Persistent Cache Record.rates`, `Persistent Cache Record.rates.<code>.nominal`, and `Persistent Cache Record.rates.<code>.value_mdl`; acceptance: cache failures can be reported explicitly and the schema distinguishes unsupported, incomplete, and corrupt records.

**Checkpoint**: The modules own their respective data and error types; user
story implementation can proceed without a shared catch-all module.

## Phase 3: BNM Exchange-Rate Retrieval and XML Parsing

**Purpose**: Retrieve dated official BNM XML and return a validated rate set,
including weekends and public holidays.

- [x] T005 [P] [US1] Write provider tests and XML fixtures in `tests/test_rate_provider.py` and `tests/fixtures/bnm_rates.xml`; reference `data-model.md` fields `Rate Quote.currency_code`, `Rate Quote.nominal`, `Rate Quote.value_mdl`, `Rate Set.rate_date`, and `Rate Set.rates`; acceptance: tests cover the five non-MDL currencies, nominal 1 and nominal greater than 1, weekend/holiday dates, malformed XML, missing/duplicate codes, invalid values, and mocked timeout/HTTP/URL errors, and fail before provider behavior is implemented.
- [x] T006 [US1] Implement the dated BNM request and XML parser in `rate_provider.py` using `urllib.request` and `xml.etree.ElementTree`; use `contracts/bnm-xml.md` and `data-model.md` fields `Rate Quote.currency_code`, `Rate Quote.nominal`, `Rate Quote.value_mdl`, `Rate Set.source`, `Rate Set.rate_date`, `Rate Set.downloaded_at`, and `Rate Set.rates`; acceptance: request the BNM date in `DD.MM.YYYY` form with a 10-second timeout, normalize `Value / Nominal` with `Decimal`, use MDL as 1, validate all required codes and fields, preserve the XML date, and raise a typed provider error for invalid responses or network failures.

## Phase 4: Currency Conversion Logic

**Purpose**: Implement and verify exact-decimal single and cross-currency
conversion independently of the UI, network, and filesystem.

- [x] T007 [P] [US1] Write conversion unit tests in `tests/test_converter.py`; reference `data-model.md` fields `Conversion Request.amount`, `Conversion Request.source_currency`, `Conversion Request.target_currency`, `Conversion Result.exact_amount`, `Conversion Result.display_amount`, `Conversion Result.target_per_source_rate`, and `Conversion Result.display_rate`; acceptance: tests cover all 36 currency pairs, same-currency identity, nominal normalization, direction reversal, and two-place half-up output rounding, and fail before the conversion implementation.
- [x] T008 [US1] Implement pure conversion and formatting functions in `converter.py`; use `data-model.md` fields `Rate Quote.nominal`, `Rate Quote.value_mdl`, `Conversion Request.amount`, `Conversion Request.source_currency`, `Conversion Request.target_currency`, `Conversion Result.exact_amount`, `Conversion Result.display_amount`, `Conversion Result.target_per_source_rate`, and `Conversion Result.display_rate`; acceptance: use the MDL cross-rate formula, a Decimal context of at least 50 significant digits (increased for longer inputs), no binary floats, and round only final display values to two amount places and at most six rate places.

## Phase 5: Persistent Offline Cache

**Purpose**: Persist only complete, valid BNM rate sets and reliably load the
last valid set for offline use.

- [x] T009 [P] [US3] Write cache tests in `tests/test_cache.py`; reference `data-model.md` fields `Persistent Cache Record.schema_version`, `Persistent Cache Record.source`, `Persistent Cache Record.rate_date`, `Persistent Cache Record.downloaded_at`, `Persistent Cache Record.rates`, `Persistent Cache Record.rates.<code>.nominal`, and `Persistent Cache Record.rates.<code>.value_mdl`; acceptance: tests cover exact decimal-string round-trip, absent cache, malformed JSON, unsupported schema, invalid/incomplete rates, and preservation of existing valid data after a failed update.
- [x] T010 [US3] Implement validated versioned JSON load/save in `cache.py`; use `data-model.md` fields `Persistent Cache Record.schema_version`, `Persistent Cache Record.source`, `Persistent Cache Record.rate_date`, `Persistent Cache Record.downloaded_at`, `Persistent Cache Record.rates`, `Persistent Cache Record.rates.<code>.nominal`, and `Persistent Cache Record.rates.<code>.value_mdl`; acceptance: serialize Decimal values as strings, validate the entire rate set, write via temporary sibling file and atomic replacement, and raise a typed cache error without returning partial data.

## Phase 6: Tkinter Graphical User Interface

**Purpose**: Provide the Russian desktop workflow for selecting, swapping, and
converting currencies.

- [x] T011 [P] [US1] Build the Russian ttk amount, source/target selectors, calculate action, and result/metadata layout in `ui.py`; use `data-model.md` fields `Currency.code`, `Currency.display_name_ru`, `Conversion Request.amount`, `Conversion Request.source_currency`, `Conversion Request.target_currency`, `Conversion Result.display_amount`, `Conversion Result.display_rate`, `Conversion Result.rate_date`, `Conversion Result.source`, and `Conversion Result.is_cached`; acceptance: all six currencies are selectable and the UI has dedicated result, rate, date, source, and cache-status presentation without doing conversion or I/O in widget code.
- [x] T012 [US1] First write and confirm a failing online conversion workflow integration test in `tests/test_workflow.py`, then wire the callback in `main.py` to `rate_provider.py`, `converter.py`, and `ui.py`; use `data-model.md` fields `Rate Set.source`, `Rate Set.rate_date`, `Rate Set.rates`, `Conversion Request.amount`, and `Conversion Result.rate_date`; acceptance: the test passes with mocked valid BNM data and verifies the converted amount, target-per-source rate, BNM date, and BNM source.
- [x] T013 [P] [US2] Write swap-state tests in `tests/test_ui.py`; reference `data-model.md` fields `Conversion Request.source_currency`, `Conversion Request.target_currency`, and `Conversion Request.amount`; acceptance: tests verify swapping reverses only the currency pair and preserves the entered amount, and fail before the swap action is implemented.
- [x] T014 [US2] Implement the swap action in `ui.py`; use `data-model.md` fields `Conversion Request.source_currency`, `Conversion Request.target_currency`, and `Conversion Request.amount`; acceptance: activating swap exchanges source and target, preserves the amount, and the next calculation uses the reversed pair.

## Phase 7: Input Validation and Error Handling

**Purpose**: Reject invalid amounts and surface provider/cache failures
gracefully in Russian, including cache fallback.

- [x] T015 [P] [US4] Write amount-validation tests in `tests/test_validation.py`; reference `data-model.md` fields `Conversion Request.amount`, `Conversion Result.display_amount`, and `Conversion Result.exact_amount`; acceptance: tests cover empty, whitespace-only, negative, zero, non-numeric, comma-decimal, period-decimal, and unsupported grouped input, and fail before validation is implemented.
- [x] T016 [US4] Implement amount parsing and validation in `converter.py` and `ui.py`; use `data-model.md` fields `Conversion Request.amount`, `Conversion Request.source_currency`, and `Conversion Request.target_currency`; acceptance: trim surrounding whitespace, accept one comma or period decimal separator, reject invalid/zero/negative input before calculation, and keep parsed values as Decimal.
- [x] T017 [P] [US3] Write offline-fallback workflow tests in `tests/test_cache_fallback.py`; reference `data-model.md` fields `Rate Set.rate_date`, `Rate Set.rates`, `Persistent Cache Record.source`, `Persistent Cache Record.rate_date`, `Persistent Cache Record.rates`, and `Conversion Result.is_cached`; acceptance: mocked provider failure uses a valid cached set with its date/status, while missing, corrupt, or insufficient cache data produces no result.
- [x] T018 [US3] Implement last-valid-cache fallback and cache-status propagation in `main.py` and `ui.py`; use `data-model.md` fields `Rate Set.rate_date`, `Rate Set.rates`, `Conversion Result.rate_date`, `Conversion Result.source`, and `Conversion Result.is_cached`; acceptance: provider failures use the last valid cache when it contains the selected rates, cached use is visibly labeled, and invalid new data never replaces valid cached data.
- [x] T019 [P] [US4] Write workflow error tests in `tests/test_error_workflow.py`; reference `data-model.md` fields `Conversion Request.amount`, `Rate Set.rates`, and `Persistent Cache Record.rates`; acceptance: tests cover unavailable selected rates, network timeout, corrupted cache, and no valid fallback, and assert there is no fabricated conversion.
- [x] T020 [US4] Map validation, provider, missing-rate, and cache errors to recoverable Russian UI states in `main.py` and `ui.py`; use `data-model.md` fields `Conversion Request.amount`, `Conversion Result.display_amount`, `Conversion Result.source`, and `Conversion Result.rate_date`; acceptance: show a clear Russian message, clear or withhold stale result values, keep the window usable, and do not silently suppress unexpected errors.

## Phase 8: Unit Testing and Integration Testing

**Purpose**: Verify the full user journeys with deterministic fixtures and
mocked network/cache boundaries.

- [x] T021 [P] [US1] Add online conversion workflow integration tests in `tests/test_workflow.py`; reference `data-model.md` fields `Rate Set.rate_date`, `Rate Set.rates`, `Conversion Request.amount`, `Conversion Request.source_currency`, `Conversion Request.target_currency`, and `Conversion Result.display_amount`; acceptance: mocked BNM XML flows through provider and converter to the presentation callback with correct result and source/date metadata.
- [x] T022 [P] [US2] Add swap-and-recalculate integration tests in `tests/test_swap_workflow.py`; reference `data-model.md` fields `Conversion Request.source_currency`, `Conversion Request.target_currency`, and `Conversion Request.amount`; acceptance: after swap, amount is unchanged and the output/rate direction is reversed.
- [x] T023 [P] [US3] Add offline conversion integration tests in `tests/test_offline_workflow.py`; reference `data-model.md` fields `Persistent Cache Record.rate_date`, `Persistent Cache Record.rates`, and `Conversion Result.is_cached`; acceptance: a seeded valid cache converts offline with the cached marker and original BNM date, while absent/corrupt cache returns a recoverable failure.
- [x] T024 [P] [US4] Add validation and error-path integration tests in `tests/test_error_workflow.py`; reference `data-model.md` fields `Conversion Request.amount`, `Conversion Result.display_amount`, and `Conversion Result.rate_date`; acceptance: invalid amounts, unavailable rates, and corrupted cache leave no success-shaped result and produce Russian-language feedback.
- [x] T025 Run the complete unit and integration suite from `tests/` with `py -3.14 -m unittest discover -s tests -v`; acceptance: all tests pass without live network access and test coverage includes conversion, parsing, cache integrity, fallback, validation, and error paths.

## Phase 9: Documentation and Final Verification

**Purpose**: Keep setup instructions reproducible and verify acceptance criteria
before the implementation pull request.

- [x] T026 Update `README.md` and `specs/001-currency-converter/quickstart.md` with Python 3.14/Tk prerequisites, no-package installation, launch/test commands, and cache behavior; acceptance: a clean Windows checkout can follow the documented commands without installing third-party packages.
- [ ] T027 Verify the acceptance criteria in `specs/001-currency-converter/spec.md`, `specs/001-currency-converter/quickstart.md`, and `specs/001-currency-converter/plan.md`, then prepare a pull request from `001-currency-converter`; acceptance: confirm all 36 pairs, rounding, rate/source/date display, weekend/holiday rates, offline labeling, invalid inputs, corrupted cache handling, UI responsiveness, constitution compliance, and a PR description linking the spec and test results.
- [x] T028 Create the Lab 3 `REPORT.md` with the objective, Spec-Driven Development and Spec Kit workflow, implementation process, architecture, conversion formulas, BNM XML and cache behavior, manual test scenarios, actual automated test results, Git/PR evidence, limitations, and conclusion; acceptance: statements reflect repository files, Git history, and executed tests, and unverified manual checks or pull requests are not presented as complete.

## User Story Independent Acceptance

### US1 - Convert an Amount (P1; tasks T005-T008, T011-T012, T021)

Using a mocked valid BNM rate set, enter a valid positive amount, choose two
different supported currencies, and calculate. Verify the amount, rate, BNM
date, and source. The online conversion slice is independently testable without
the cache.

### US2 - Swap Currencies (P1; tasks T013-T014, T022)

Choose a currency pair and amount, swap, and calculate. Verify only the
currencies reverse and the result/rate direction reverses. This story requires
the shared UI and converter foundations, not the offline-cache story.

### US3 - Convert with Cached Rates (P2; tasks T009-T010, T017-T018, T023)

Seed a valid cache, simulate provider/network failure, and calculate. Verify
the conversion succeeds with the cache's BNM rate date and an explicit cached
marker. Repeat with missing/corrupt data and verify no result is shown.

### US4 - Receive Clear Validation and Error Feedback (P1; tasks T015-T016, T019-T020, T024)

Submit empty, negative, zero, and non-numeric amounts and simulate unavailable
rates and cache corruption. Verify Russian-language feedback, no fabricated
result, and a still-usable window.

## Dependencies and Execution Order

### Phase Dependencies

- **Phase 1** has no prerequisites.
- **Phase 2** depends on Phase 1 and blocks all feature implementation.
- **Phases 3-5** depend on their corresponding shared data types in Phase 2.
- **Phase 6** depends on the shared currency/result types; online wiring also
  depends on provider and converter implementations.
- **Phase 7** depends on the UI shell, converter, and cache. Offline fallback
  depends on the provider and cache.
- **Phase 8** depends on the implementation tasks for each tested journey.
- **Phase 9** depends on the complete passing test suite.

### Task Dependencies

| Task | Depends on |
|---|---|
| T001 | None |
| T002 | T001 |
| T003 | T001 |
| T004 | T001 |
| T005 | T002 |
| T006 | T002, T005 |
| T007 | T002, T003 |
| T008 | T002, T003, T007 |
| T009 | T002, T004 |
| T010 | T002, T004, T009 |
| T011 | T003 |
| T012 | T006, T008, T011 |
| T013 | T011 |
| T014 | T011, T012, T013 |
| T015 | T003 |
| T016 | T008, T011, T015 |
| T017 | T010, T012 |
| T018 | T006, T010, T012, T017 |
| T019 | T010, T012, T016, T018 |
| T020 | T016, T018, T019 |
| T021 | T012 |
| T022 | T014 |
| T023 | T018 |
| T024 | T020 |
| T025 | T021, T022, T023, T024 |
| T026 | T025 |
| T027 | T025, T026 |
| T028 | T025, T026 |

### Story Dependencies

- **US1 (P1)**: No user-story dependency after Phase 2; needs BNM retrieval,
  converter, and UI integration.
- **US2 (P1)**: Needs the shared UI shell and converter; it does not depend on
  offline cache behavior.
- **US4 (P1)**: Needs the shared UI shell and domain validation; error-path
  coverage also uses provider/cache boundaries.
- **US3 (P2)**: Needs the provider, converter, cache, and UI status display;
  it does not depend on swap behavior.

### Parallel Opportunities

- After T001, T002-T004 can be implemented in parallel because they own
  different modules.
- After the model tasks, T005, T007, and T009 can be prepared in parallel in
  their separate provider, converter, and cache test files; each matching
  implementation must wait for its tests.
- T013 and T015 can be prepared in parallel after the UI/domain types exist.
- T017 can be written after the cache and online workflow boundaries exist;
  T019 follows T018 so its tests can assert the final Russian error states.
- After implementation, T021-T024 can be assigned independently because each
  integration test uses a separate file and a separate user journey.
- Do not parallelize tasks that edit the same application module or test file.

## MVP and Incremental Delivery

**MVP**: Complete T001-T008, T011-T012, and T021, then validate US1
independently: an online BNM-backed conversion with amount, rate, date, and
source. Do not include swap, offline cache, or expanded error states in this
first demonstration.

**Next increments**: Add swap (US2), then validation/error recovery (US4), and
then cached offline conversion (US3). Finish with the full integration suite,
documentation, and final acceptance review.
