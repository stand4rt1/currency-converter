# Research: Desktop Currency Converter

**Date**: 2026-12-02
**Scope**: Resolve the BNM XML contract, nominal-value normalization, runtime
choices, cache representation, and desktop responsiveness.

## Decision: Use the official BNM dated XML endpoint

**Decision**: Retrieve dated exchange rates from the National Bank of Moldova
official exchange-rate XML endpoint:

```text
https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=DD.MM.YYYY
```

The official English exchange-rates page links to this XML export. The
corresponding Romanian endpoint was fetched successfully with a dated request.
The response is UTF-8 XML with a `ValCurs` root and `Valute` entries. The root
includes a `Date` attribute; each rate entry includes `CharCode`, `Nominal`, and
`Value`.

**Rationale**: This is an official BNM source and the XML contains both the
currency identifier and the nominal/value pair required for exact rate
normalization.

**Alternatives considered**: Scraping the HTML rates table; rejected because
the XML export is the official structured representation and avoids dependence
on presentation markup. Third-party currency services are rejected because the
constitution requires official BNM rates.

## Decision: Normalize every quote for its nominal value

**Decision**: Treat BNM `Value` as the MDL amount for `Nominal` units of the
foreign currency. Compute the unit quote as `Value / Nominal` using `Decimal`.
Treat MDL as exactly `1 MDL per MDL`. For cross conversion:

```text
target_amount =
    source_amount * source_MDL_per_unit / target_MDL_per_unit
```

The raw `Nominal` and `Value` are retained in the rate-set model and cache as
an integer and decimal string, respectively. Use a Decimal context of at least
50 significant digits, increased for longer user inputs, for divisions and
round only when formatting the final result. All nominal values must be
positive; all values must be finite and positive.

**Rationale**: BNM publishes nominal values greater than one for some
currencies. The official page fetched during research, for example, lists HUF
with nominal 100 and value 5.4650. Treating `Value` itself as a per-unit quote
would overstate that rate by a factor of 100. Supported currencies happened to
have nominal 1 in the sample; the generic nominal rule is still required.

**Alternatives considered**: Assume all six project currencies always have
nominal 1; rejected because it is not robust to provider data changes and
ignores BNM's explicit `Nominal` field.

## Decision: Use BNM's date field as the official rate date

**Decision**: Parse and display `ValCurs@Date` as the BNM date associated with
the returned rate set. Never substitute the download timestamp or the
computer's current date for it. Retain the fetch timestamp separately for
diagnostics/cache metadata.

**Rationale**: The official XML and linked BNM page expose a rate date but no
separate timestamp for when identical rate values were first published. In
research, requesting 29.11.2026 returned a `ValCurs` date of 29.11.2026 and
values matching the preceding date; requesting the public holiday 27.08.2026
also returned a dated BNM rate set. The app can accurately show the BNM date
associated with the selected day, including weekends and holidays; it cannot
infer a distinct first-publication date from this feed alone.

**Alternatives considered**: Display the local retrieval date; rejected
because it is not the date supplied by BNM. Infer the first date a rate value
appeared by scanning older values; rejected because repeated identical values
do not establish when the current rate was first published.

**Specification interpretation**: For this plan, "publication date" means the
official BNM rate date reported in the XML. If the requirement instead means
the timestamp or first date the BNM first released a value, that metadata is
not present in the inspected XML and would require a separate product decision
or source.

## Decision: Keep the application on the Python standard library

**Decision**: Use the user-selected Python 3.14 standard-library modules:
Tkinter/ttk, `urllib.request`, `xml.etree.ElementTree`, `Decimal`, JSON,
`unittest`, and `unittest.mock`. Use standard-library `threading` and `queue`
to keep blocking I/O off the UI event loop. Do not add a third-party package.

**Rationale**: Python documentation describes Tkinter as the standard Python
interface to Tcl/Tk, available on Windows, macOS, and most Unix platforms,
although it can be absent from a distributor's build. `urllib.request.urlopen`
supports a timeout parameter. `Decimal` supports exact base-10 values and
explicit rounding. These choices satisfy the user's stack and the
constitution's dependency constraint.

**Alternatives considered**: A third-party HTTP client, XML parser, GUI toolkit,
or test runner; rejected because the user specified standard-library
components and the project requires no unnecessary dependencies.

## Decision: Store decimals as strings in a versioned JSON cache

**Decision**: Persist BNM source identity, schema version, BNM rate date,
download timestamp, and each rate's nominal integer and decimal-string value.
Validate the full record on load and save through a temporary file followed by
an atomic replace.

**Rationale**: JSON has no Decimal type; decimal strings avoid a float
round-trip. Validation prevents corrupt, partial, or unsupported cache content
from being used. Atomic replacement prevents a partial write from replacing a
last known-good file.

**Alternatives considered**: JSON numeric floats; rejected because they lose
the exact decimal representation. A database; rejected as unnecessary for one
small rate set.

## Decision: Bound and isolate network work

**Decision**: Call the BNM endpoint using `urllib.request.urlopen` with a
10-second timeout. Perform the request and XML parsing on a worker thread;
return results through a queue for processing and display on the Tk thread.
Treat malformed responses, HTTP errors, timeouts, and URL errors as provider
failures and try the cache.

**Rationale**: `urlopen` blocks during connection and response operations;
running it on Tk's event thread would freeze the desktop UI. The timeout bounds
individual blocking network operations, while a worker maintains UI
responsiveness.

**Alternatives considered**: Perform requests directly from a button callback;
rejected because the GUI would block during network delays. Add asynchronous
network dependencies; rejected because the standard library and a bounded
worker are sufficient.

## Sources

- National Bank of Moldova, [Official exchange rates](https://www.bnm.md/en/content/official-exchange-rates), including its linked rate XML export.
- National Bank of Moldova, [dated Romanian XML export example](https://www.bnm.md/ro/official_exchange_rates?get_xml=1&date=02.12.2026).
- National Bank of Moldova, [weekend XML export example](https://www.bnm.md/ro/official_exchange_rates?get_xml=1&date=29.11.2026) and [public-holiday XML export example](https://www.bnm.md/ro/official_exchange_rates?get_xml=1&date=27.08.2026).
- Python 3.14 documentation: [`tkinter`](https://docs.python.org/3.14/library/tkinter.html),
  [`urllib.request`](https://docs.python.org/3.14/library/urllib.request.html),
  [`xml.etree.ElementTree`](https://docs.python.org/3.14/library/xml.etree.elementtree.html),
  [`decimal`](https://docs.python.org/3.14/library/decimal.html),
  [`json`](https://docs.python.org/3.14/library/json.html), and
  [`unittest`](https://docs.python.org/3.14/library/unittest.html).
