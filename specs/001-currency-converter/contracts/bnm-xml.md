# External Data Contract: BNM Exchange-Rate XML

## Source

Use the official National Bank of Moldova rate export linked from the
[official exchange-rates page](https://www.bnm.md/en/content/official-exchange-rates).
The date-specific export follows this pattern:

```text
https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=DD.MM.YYYY
```

The official page links to the equivalent dated XML export. Use a URL-encoded
date value in `DD.MM.YYYY` format. This integration is read-only and requires no
credentials.

## Response Shape

The UTF-8 XML response uses this structure:

```xml
<ValCurs Date="DD.MM.YYYY" name="...">
  <Valute>
    <NumCode>978</NumCode>
    <CharCode>EUR</CharCode>
    <Nominal>1</Nominal>
    <Name>...</Name>
    <Value>20.1500</Value>
  </Valute>
</ValCurs>
```

The fields used by the application are:

- `ValCurs@Date`: official BNM date associated with this rate set.
- `Valute/CharCode`: currency code.
- `Valute/Nominal`: number of foreign currency units represented by `Value`.
- `Valute/Value`: MDL amount for the nominal quantity.

Normalize each quote to MDL per one unit as `Decimal(Value) /
Decimal(Nominal)`. MDL itself is represented as an exact unit rate of 1 and
does not need to be present in the XML.

## Request and Failure Behavior

- Set a 10-second `urllib.request.urlopen` timeout and close the response
  deterministically.
- Reject malformed XML, missing date/required fields, duplicate required
  currency codes, invalid dates, non-positive nominal/value, and missing
  EUR/USD/RON/UAH/GBP rates as an invalid rate set.
- Do not save an invalid or incomplete response over a valid cache.
- Treat URL/network/timeout/HTTP errors as provider failures. The workflow then
  tries a valid cache; if none can supply the selected pair, report a
  Russian-language error and show no conversion result.
- Never infer an exchange rate or substitute the local current date for the
  XML date.

## Rate Date Semantics

BNM's export is requested for a specific date and the XML `Date` attribute
identifies the date associated with that returned set. Research observed a
weekend date response with the same numerical rates as the preceding date.
Display the BNM date from the response, not the fetch timestamp. The XML does
not expose a separate timestamp for the first publication of an unchanged
rate; the app therefore treats `Date` as the official rate/effective date.

## Test Fixtures

Provider tests must use local XML fixtures covering:

- the five required non-MDL currencies;
- both nominal 1 and a nominal greater than 1;
- decimal values represented with a period;
- missing, duplicate, malformed, zero, and negative fields;
- a valid dated response;
- mocked timeout, HTTP, and URL errors.

Automated tests must not depend on live BNM availability.
