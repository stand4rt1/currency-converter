# Lab 3: Currency Converter

A Python desktop currency converter with a Russian-language Tkinter interface.
It converts between MDL, EUR, USD, RON, UAH, and GBP using official National
Bank of Moldova (BNM) exchange rates. Rates are cached locally so conversions
can continue when the network is unavailable.

## Functional requirements

- Enter a positive amount and choose source and target currencies.
- Convert all supported pairs, including same-currency 1:1 conversion.
- Swap the selected currencies without changing the amount.
- Display the converted amount, target-per-source rate, BNM rate date, and
  source.
- Validate empty, zero, negative, malformed, and non-numeric amounts.
- Use BNM's latest available dated rate data, including weekends and holidays.
- Cache valid rates and label results that use cached data.
- Recover from network, missing-rate, and corrupt-cache errors without
  fabricating a result.
- Keep monetary calculations in `Decimal`; round for display only.

The detailed requirements and acceptance scenarios are in
[`specs/001-currency-converter/spec.md`](specs/001-currency-converter/spec.md).

## Technology stack

- Python 3.14
- Tkinter and ttk
- `urllib.request` for HTTP
- `xml.etree.ElementTree` for BNM XML
- `decimal.Decimal` for monetary arithmetic
- JSON for the persistent rate cache
- `unittest` and `unittest.mock` for automated tests

Only Python standard-library packages are used. A Python distribution with
Tcl/Tk support is required to launch the GUI.

## Project structure

```text
main.py                         Application workflow and entry point
ui.py                           Russian Tkinter interface
converter.py                    Input validation and Decimal conversions
rate_provider.py                BNM request and XML parsing
cache.py                        Validated JSON cache
tests/
  fixtures/bnm_rates.xml        Local BNM-format XML fixture
  test_converter.py             Conversion and input tests
  test_rate_provider.py         XML and mocked network tests
  test_cache.py                 Cache persistence and validation tests
  test_workflow.py              Online/offline workflow tests
  test_cache_fallback.py        Cache fallback tests
  test_error_workflow.py        Error and invalid-rate workflow tests
  test_offline_workflow.py      Offline pair coverage
  test_swap_workflow.py         Swap and reverse-conversion tests
  test_ui.py                    UI state helper tests
  test_validation.py            Amount validation tests
specs/001-currency-converter/   Constitution-driven feature artifacts
```

## Installation and launch

1. Install Python 3.14 with Tcl/Tk support. On Windows, verify it in
   PowerShell:

   ```powershell
   py -3.14 --version
   py -3.14 -m tkinter
   ```

   The second command opens a Tk demonstration window. Close it before
   continuing.
2. From the repository root, launch the application:

   ```powershell
   py -3.14 main.py
   ```

No `pip install` step is required. The Windows quickstart is in
[`specs/001-currency-converter/quickstart.md`](specs/001-currency-converter/quickstart.md).

## Unit and workflow tests

From the repository root, run:

```powershell
python -m unittest discover -s tests -v
```

Tests use local XML fixtures, mocked network calls, and temporary cache files;
they do not require internet access.

## Online and offline behavior

For a conversion between different currencies, the app requests BNM data using
the current date, parses and validates the response, saves the valid rate set,
then performs the conversion. HTTP and XML operations run outside Tk's event
loop. The request timeout is 10 seconds. On weekends and public holidays,
behavior relies on BNM's dated export returning the applicable latest rate set;
the app displays the date from the returned XML.

If BNM cannot be reached or returns invalid data, the app tries the last
successfully cached valid rate set. The result displays the cached rate date and
indicates that cached data is in use. A cache file is stored under
`%LOCALAPPDATA%\currency-converter\rates.json` on Windows (or
`~/.currency-converter/rates.json` when no application-data environment
variable is available). Invalid cache records are rejected rather than used
partially. Same-currency conversions return the amount unchanged without
requesting rates.

## Official BNM rate source

The live source is the [BNM official exchange-rates page](https://www.bnm.md/en/content/official-exchange-rates)
and its dated XML export:

```text
https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=DD.MM.YYYY
```

The app reads the XML `ValCurs@Date` and each required currency's `CharCode`,
`Nominal`, and `Value`. It displays the BNM date associated with the returned
rate set; it does not substitute the local download date.

## Known limitations

- The BNM XML reports the date associated with a rate set, not a separate
  timestamp for when an unchanged rate was first published. The application
  displays the XML date.
- Repeating cross-rate divisions use a high-precision finite `Decimal`
  context (at least 50 significant digits, increased for longer inputs);
  the displayed amount is rounded half-up to two decimal places and the
  displayed rate to at most six.
- Cached rates do not expire automatically. Their BNM rate date and cached
  status are shown so users can assess age.
- Automated tests mock BNM and do not establish live service availability.
  GUI appearance, platform-specific Tcl/Tk behavior, usability targets, and
  the one-second UI performance target require manual verification.
- The feature specification still labels itself Draft, while the technical
  plan describes it as approved; resolve that status inconsistency during
  project review.

See [`REPORT.md`](REPORT.md) for the laboratory objective, process, architecture,
manual scenarios, test results, and repository history.
