<!--
Sync Impact Report
Version change: unratified template -> 1.0.0
Modified principles: unfilled template -> five initial project principles
Added sections: Engineering Constraints; Spec-Driven Development Workflow
Removed sections: none
Follow-up TODOs: none
-->

# Currency Converter Constitution

## Core Principles

### I. Simple Modular Architecture
The application MUST use a simple, modular architecture that separates the user
interface, business logic, exchange rate provider, and local cache into distinct
responsibilities with clear contracts. Dependencies between these areas MUST be
explicit. Add complexity or dependencies only when required by an approved
feature specification.

### II. Exact Monetary Arithmetic
All monetary amounts and exchange-rate calculations MUST use decimal arithmetic.
Binary floating-point values MUST NOT be used for monetary values or intermediate
conversion calculations. Rounding MUST be explicit and consistent with the
specified currency precision; tests MUST cover rounding behavior.

### III. Official BNM Rates and Offline Operation
The exchange rate provider MUST obtain official rates from the National Bank of
Moldova (BNM). Successfully retrieved rates MUST be made available to the local
cache. When BNM cannot be reached, conversion MUST be possible using previously
cached rates when available. The application MUST identify cached rates as such
and MUST NOT present stale or unavailable data as newly retrieved rates.

### IV. Validated Inputs and Graceful Errors
Inputs, including amounts and currency selections, MUST be validated before
conversion. Invalid input, provider failures, and unavailable cached rates MUST
produce clear, recoverable errors rather than incorrect results or silent
fallbacks. User-facing messages MUST be in Russian.

### V. Tested Logic and Consistent Language
Critical business logic MUST have unit tests, including conversion arithmetic,
rounding, input validation, and cached-rate behavior. Source-code identifiers and
project documentation MUST be in English. The user interface MUST be in Russian.

## Engineering Constraints

The project MUST avoid unnecessary dependencies. Installation and execution
instructions MUST be documented in English and be reproducible from a clean
checkout using declared dependencies and explicit steps. The exchange rate
provider and local cache MUST remain independently replaceable or testable
through their defined interfaces.

## Spec-Driven Development Workflow

Development MUST follow Spec-Driven Development: each feature MUST have an
approved specification with observable requirements and acceptance criteria
before its implementation begins. Plans, tasks, and tests MUST be traceable to
that specification. Development work MUST use feature branches and be submitted
through pull requests. Pull requests MUST describe the relevant specification
and include appropriate tests; reviewers MUST check compliance with this
constitution before approval.

## Governance

This constitution governs project decisions and supersedes conflicting local
practices. Amendments MUST be made through a documented proposal and approved
pull request. Every amendment MUST update the version and amendment date and
include a Sync Impact Report for review; remove that temporary report before
committing the amendment. Use semantic versioning: MAJOR for incompatible
principle or governance changes, MINOR for new principles or materially expanded
requirements, and PATCH for clarifications that do not change requirements.
Feature specifications, plans, and pull requests MUST be reviewed for
compliance. Any exception MUST be explicit, justified, and approved in its pull
request.

**Version**: 1.0.0 | **Ratified**: 2026-12-02 | **Last Amended**: 2026-12-02
