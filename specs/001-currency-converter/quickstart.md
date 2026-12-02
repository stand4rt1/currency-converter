# Quickstart: Desktop Currency Converter

This guide describes the planned setup and validation commands. The
application modules are not implemented yet, so the commands become runnable
after implementation.

## Prerequisites

- Windows desktop.
- Python 3.14 with the Python launcher and Tcl/Tk support installed.
- Network access to the official BNM website for fresh rates. Offline
  conversion requires a previously saved valid cache.
- No third-party Python packages are required.

Verify the Python version and Tk support from PowerShell:

```powershell
py -3.14 --version
py -3.14 -m tkinter
```

The second command opens the Tkinter demonstration window. Close it before
continuing. If Tkinter is unavailable, install/repair a Python 3.14
distribution that includes Tcl/Tk.

## Run Automated Tests

From the repository root:

```powershell
py -3.14 -m unittest discover -s tests -v
```

Expected outcome: all unit and workflow tests pass without network access.
Provider tests use BNM XML fixtures and mocked HTTP responses; cache tests use
temporary files.

## Launch the Desktop Application

```powershell
py -3.14 main.py
```

Expected outcome: a Russian-language desktop window opens with amount entry,
source and target currency selectors for MDL, EUR, USD, RON, UAH, and GBP, a
swap action, and a calculate action.

## Manual Validation Scenarios

1. With network access, convert between two different currencies. Confirm the
   amount, target-per-source rate, BNM rate date, and BNM source are shown.
2. Swap the selected currencies and calculate again. Confirm the amount input
   remains unchanged and the direction/rate reverse.
3. Enter empty, whitespace-only, negative, zero, and non-numeric values.
   Confirm Russian validation feedback appears and no result is shown.
4. After a successful rate retrieval, simulate network unavailability and
   convert again. Confirm the result uses cached rates and is clearly marked
   as cached with the rate date.
5. Test with no usable cache and with a deliberately invalid cache in an
   isolated test profile. Confirm the app remains open, reports the problem in
   Russian, and does not display a fabricated result.
6. On a weekend or public holiday, confirm that the displayed date comes from
   BNM's returned XML rate date, not the local retrieval timestamp.
