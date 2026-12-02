# Feature Specification: Desktop Currency Converter

**Feature Branch**: `001-currency-converter`

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "Create a functional specification for a desktop currency converter. Users enter an amount, select and swap source and target currencies, and calculate conversions for MDL, EUR, USD, RON, UAH, and GBP. Use official National Bank of Moldova rates; show the rate, publication date, and source; use the latest published rate on weekends and public holidays; cache rates for offline conversion and clearly identify cached data. Validate empty, negative, zero, and non-numeric amounts. Handle network errors, unavailable rates, and corrupted cache files without crashing. Include prioritized user stories, acceptance scenarios, functional requirements, edge cases, and measurable success criteria. Do not implement application code yet."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert an Amount (Priority: P1)

As a user, I want to enter an amount, choose source and target currencies, and
calculate a conversion so that I can see the equivalent amount using an official
exchange rate.

**Why this priority**: Conversion is the application's primary user value.

**Independent Test**: Select any two supported currencies, enter a valid
positive amount, and calculate. Verify the amount, rate, publication date, and
source are shown.

**Acceptance Scenarios**:

1. **Given** a valid positive amount and two different supported currencies,
   **When** the user calculates while current BNM rates are available,
   **Then** the app shows the converted amount, the rate expressed as target
   currency per one source currency, the rate publication date, and BNM as the
   source.
2. **Given** the same source and target currency, **When** the user calculates,
   **Then** the app returns the entered amount unchanged and identifies the
   conversion as 1:1 without implying that an external rate was used.
3. **Given** a weekend or public holiday when BNM has not published a newer rate,
   **When** the user calculates,
   **Then** the app uses the latest available published rate and displays its
   actual publication date rather than the current date.
4. **Given** a conversion whose exact result has more than two fractional
   digits, **When** the result is displayed, **Then** the converted amount is
   rounded to two decimal places and the displayed rate to at most six decimal
   places without using those rounded display values for the calculation.

---

### User Story 2 - Swap Currencies (Priority: P1)

As a user, I want to swap the source and target currencies so that I can
calculate the reverse conversion without selecting both currencies again.

**Why this priority**: Reversing a currency pair is a common part of comparing
exchange values and should not require repetitive input.

**Independent Test**: Choose two different currencies, swap them, and verify
that their source and target positions reverse while the amount remains
unchanged. Calculate and verify the result and displayed rate match the reversed
pair.

**Acceptance Scenarios**:

1. **Given** two selected currencies and an entered amount, **When** the user
   activates swap, **Then** the currencies exchange positions and the entered
   amount is preserved.
2. **Given** currencies have been swapped, **When** the user calculates,
   **Then** the result and rate are for the reversed direction and use the same
   available BNM publication date and source as the rate set used.

---

### User Story 3 - Convert with Cached Rates (Priority: P2)

As a user, I want to convert currencies when the network is unavailable so that
I can still use the most recently downloaded official rates.

**Why this priority**: Offline use preserves access to the primary feature when
BNM cannot be reached.

**Independent Test**: Make a valid rate set available, disconnect the network,
and verify a conversion succeeds and clearly states that cached rates were used.

**Acceptance Scenarios**:

1. **Given** a previously downloaded valid BNM rate set and no network
   connection, **When** the user calculates, **Then** the app converts using
   that set and clearly labels the data as cached, with its publication date
   and BNM source.
2. **Given** the network is unavailable and no valid cached rate set exists,
   **When** the user calculates, **Then** the app shows a clear Russian-language
   error and does not show a fabricated conversion.
3. **Given** cached rates are older than the current calendar date, **When**
   those rates are used, **Then** the app shows their actual publication date
   and indicates that cached data is being used.
4. **Given** newly available BNM data is missing a rate required for the chosen
   pair and a valid cached rate set contains both rates, **When** the user
   calculates, **Then** the app uses the cached set and clearly identifies it
   as cached.

---

### User Story 4 - Receive Clear Validation and Error Feedback (Priority: P1)

As a user, I want invalid amounts and unavailable data to produce clear
messages so that I can correct my input or understand why a conversion cannot
be completed.

**Why this priority**: Clear validation and failure feedback prevent users from
mistaking missing or invalid results for valid financial information.

**Independent Test**: Try empty, negative, zero, and non-numeric amounts, then
simulate network, rate-availability, and cache-corruption failures. Verify
Russian-language feedback appears and the app remains usable.

**Acceptance Scenarios**:

1. **Given** an empty, negative, zero, or non-numeric amount, **When** the user
   requests a conversion, **Then** the app rejects the amount, shows a
   Russian-language validation message, and displays no conversion result.
2. **Given** a network failure and a valid cached rate set, **When** the user
   requests a conversion, **Then** the app uses the cache and clearly identifies
   it as the data source for the result.
3. **Given** the latest rate data is unavailable for a selected currency and no
   valid cached rate set can supply it, **When** the user requests a conversion,
   **Then** the app reports that the rate is unavailable and displays no
   conversion result.
4. **Given** the local cached data is corrupted, **When** the app tries to use
   it, **Then** the app does not crash or use partial data; it uses newly
   available valid BNM data if obtainable, otherwise it reports that no valid
   rate data is available.
5. **Given** a valid cached rate set and newly retrieved incomplete or invalid
   rate data, **When** the app refreshes rates, **Then** it keeps the valid
   cached set and does not use or save the incomplete data as a valid set.

### Edge Cases

- The amount is empty or contains only whitespace.
- The amount is negative, zero, non-numeric, or uses an unsupported number
  format.
- The source and target currencies are identical.
- BNM has not published a rate on the current weekend or public holiday.
- A required currency rate is missing from the latest available published data.
- The network fails before or during a rate refresh.
- No cached rate set exists, or the cached set cannot be read as valid data.
- A newly received rate set is incomplete or invalid; it must not replace the
  last valid cached set.
- The cached rate set is older than today; its publication date and cached
  status remain visible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST provide source and target currency selections for
  MDL, EUR, USD, RON, UAH, and GBP.
- **FR-002**: The app MUST allow the user to enter an amount and request a
  conversion for the selected currency pair.
- **FR-003**: The app MUST accept only valid amounts greater than zero. It MUST
  reject empty, negative, zero, and non-numeric values before displaying a
  conversion result.
- **FR-004**: The app MUST display the converted amount, the exchange rate
  expressed as target currency per one source currency, the rate publication
  date, and the data source for each conversion that uses an external rate.
- **FR-005**: The app MUST use official exchange rates published by the
  National Bank of Moldova (BNM) for supported currency conversions.
- **FR-006**: For a rate set expressed as MDL per unit of currency, the
  target amount MUST equal the source amount multiplied by the source
  currency's MDL rate and divided by the target currency's MDL rate. The
  calculation MUST use decimal arithmetic, without binary floating-point
  arithmetic for monetary values.
- **FR-007**: When no newer rate has been published, including on weekends and
  public holidays, the app MUST use the latest available published BNM rate set
  and display that set's actual publication date.
- **FR-008**: The app MUST allow the user to swap source and target currencies
  without changing the entered amount.
- **FR-009**: When source and target currencies are identical, the app MUST
  return the amount unchanged as a 1:1 conversion and MUST indicate that no
  external exchange rate was required.
- **FR-010**: The app MUST retain the last successfully downloaded, valid BNM
  rate set for use when current rates cannot be retrieved.
- **FR-011**: Whenever cached data is used, the app MUST clearly identify it as
  cached and display its actual publication date and BNM source.
- **FR-012**: If current rates cannot be retrieved or the latest available rate
  data is incomplete or unavailable for the selected currencies, the app MUST
  use a valid cached rate set when it contains rates required for the selected
  conversion. If no suitable valid data is available, the app MUST show a clear
  Russian-language error and MUST NOT present an invented result.
- **FR-013**: The app MUST NOT replace a valid cached rate set with incomplete
  or invalid rate data.
- **FR-014**: The app MUST handle network errors, unavailable required rates,
  and corrupted cached data without crashing. Corrupted or partial cache data
  MUST NOT be used for a conversion.
- **FR-015**: User-facing labels, validation messages, and error messages MUST
  be in Russian.
- **FR-016**: The app MUST keep monetary calculations exact until the final
  display rounding step. Converted amounts MUST be displayed to two decimal
  places, and the displayed exchange rate MUST show up to six decimal places.

### Key Entities *(include if feature involves data)*

- **Conversion Request**: The amount entered by the user and the selected
  source and target currencies.
- **Published Rate Set**: Official BNM rates for supported currencies, their
  publication date, and their source identity.
- **Cached Rate Set**: The last successfully downloaded valid published rate
  set available for offline use.
- **Conversion Result**: The converted amount, rate direction and displayed
  rate, rate publication date, source, and whether cached data was used.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a known valid rate set, all 36 supported source/target
  combinations produce the expected result to two decimal places, including
  all six same-currency 1:1 conversions.
- **SC-002**: 100% of conversions using external rates display the rate, actual
  publication date, and BNM as the data source; 100% of conversions using
  cached data are explicitly labeled as cached.
- **SC-003**: With a valid cached rate set and no network connection, all
  supported currency pairs remain convertible; with no suitable valid rates,
  the app shows an error and no conversion result.
- **SC-004**: Empty, negative, zero, and non-numeric amounts are rejected in
  100% of validation tests, with Russian-language feedback and no conversion
  result.
- **SC-005**: In a usability test, at least 9 out of 10 first-time users
  complete an online conversion and identify its rate publication date and
  source within 60 seconds without assistance.
- **SC-006**: Once a valid rate set is available, the app displays a calculated
  result within one second of the user's calculation request.

## Assumptions

- BNM publishes the supported currency rates against MDL, with MDL treated as
  one MDL per one MDL. A cross-currency rate is derived from the two
  currencies' MDL rates.
- Rate refresh uses the most recent rate set that BNM has actually published;
  no rate is inferred for an unpublished day.
- Any last successfully downloaded valid rate set remains eligible for offline
  use regardless of age. Its publication date and cached status must remain
  visible so the user can judge its age.
- Amount entry accepts a single decimal separator, either a period or a comma,
  and surrounding whitespace. Grouping separators are not accepted.
- Converted amounts are rounded only for display to two decimal places using
  the conventional half-up rule. The exchange rate is shown to at most six
  decimal places; calculations use the full available decimal precision.
- For a same-currency conversion, the displayed rate is 1:1, the result equals
  the entered amount, and the date/source fields indicate that no external rate
  was used.
- All user-facing content is in Russian. The specification and project
  documentation remain in English.
- The feature is for a desktop application. Specific operating systems and
  platform support are outside this specification.
