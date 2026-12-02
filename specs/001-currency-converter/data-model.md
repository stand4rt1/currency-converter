# Data Model: Desktop Currency Converter

## Currency

| Field | Type | Rules |
|---|---|---|
| `code` | String | One of MDL, EUR, USD, RON, UAH, GBP. |
| `display_name_ru` | String | Russian-language UI label; identifiers and stored codes remain English/ISO currency codes. |

The supported-currency set is fixed for this feature. MDL is the calculation
base and has an exact unit rate of `Decimal("1")`.

## Rate Quote

| Field | Type | Rules |
|---|---|---|
| `currency_code` | String | Supported non-MDL currency code. |
| `nominal` | Positive integer | Number of foreign currency units represented by the BNM value. |
| `value_mdl` | Decimal | BNM `Value`: MDL for `nominal` units; finite and greater than zero. |

Derived value:

```text
mdl_per_unit = value_mdl / Decimal(nominal)
```

Keep the derived rate as Decimal and do not round it before conversion beyond
the configured Decimal context (at least 50 significant digits, increased for
longer user inputs) needed for division.

## Rate Set

| Field | Type | Rules |
|---|---|---|
| `source` | String | `BNM` for rates retrieved from the official National Bank of Moldova. |
| `rate_date` | Date | Parsed from the BNM XML root `Date` attribute; this is the official date associated with the rate set, not the local download time. |
| `downloaded_at` | UTC datetime | Time the app successfully retrieved the rate set; diagnostic/cache metadata only. |
| `rates` | Mapping of code to Rate Quote | Must include EUR, USD, RON, UAH, and GBP exactly once. MDL is implicit at 1. |

A rate set is valid only when its source, date, required currency codes,
nominals, and decimal values all pass validation. Incomplete or invalid data
must not replace a valid cached rate set.

## Conversion Request

| Field | Type | Rules |
|---|---|---|
| `amount` | Decimal | Finite and greater than zero; parse from the user's text without conversion through binary float. |
| `source_currency` | String | One supported currency code. |
| `target_currency` | String | One supported currency code. |

The UI accepts one decimal separator (comma or period) and rejects malformed
or ambiguous values, empty text, zero, and negative amounts.

## Conversion Result

| Field | Type | Rules |
|---|---|---|
| `exact_amount` | Decimal | Unrounded working result calculated at high Decimal precision; no display rounding has been applied. |
| `display_amount` | Decimal/string | Rounded to two decimal places using the specification's half-up rule. |
| `target_per_source_rate` | Decimal | Target units per one source unit, derived from normalized MDL rates at high Decimal precision. |
| `display_rate` | Decimal/string | Shown to at most six decimal places; display formatting does not feed back into calculations. |
| `rate_date` | Date or not applicable | BNM rate date used; not applicable for identical-currency 1:1 conversion. |
| `source` | String | BNM for external rates; a localized no-external-rate label for identical currencies. |
| `is_cached` | Boolean | True only when the conversion used the local cached rate set. |

For different currencies:

```text
target_per_source_rate =
    mdl_per_unit(source_currency) / mdl_per_unit(target_currency)

exact_amount = request.amount * target_per_source_rate
```

Use a Decimal context of at least 50 significant digits, increased for longer
user inputs, and quantize only when formatting the final amount. For identical
currencies, the amount is unchanged and the rate is 1:1.

## Persistent Cache Record

The JSON document contains:

| Field | JSON representation | Validation |
|---|---|---|
| `schema_version` | Integer | Supported cache schema version. |
| `source` | String | Must equal `BNM`. |
| `rate_date` | ISO date string | Must parse as a valid date. |
| `downloaded_at` | ISO-8601 UTC timestamp | Must parse as a valid timestamp. |
| `rates` | Object keyed by currency code | Must contain each required non-MDL currency exactly once. |
| `rates.<code>.nominal` | Positive integer | Must be greater than zero. |
| `rates.<code>.value_mdl` | Decimal string | Must parse as a finite, positive Decimal. |

The cache is written to a temporary sibling file and then atomically replaced.
Malformed JSON, unsupported schema, invalid fields, or incomplete rates produce
an explicit cache error; partial data is never returned as a valid rate set.
