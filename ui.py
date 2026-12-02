"""Russian-language Tkinter/ttk graphical user interface for the currency converter."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from converter import (
    CURRENCY_BY_CODE,
    SUPPORTED_CURRENCIES,
    ConversionRequest,
    ConversionResult,
    format_amount,
    format_rate,
)


CalculateCallback = Callable[[str, str, str], None]

_PLACEHOLDER = "—"


def format_currency_option(code: str) -> str:
    """Format a currency code and its Russian display name for combobox selection."""
    currency = CURRENCY_BY_CODE[code]
    return f"{currency.code} — {currency.display_name_ru}"


def extract_currency_code(option_text: str) -> str:
    """Extract the 3-letter ISO code from a combobox display option."""
    code = option_text.split("—", 1)[0].strip()
    return code


class CurrencyConverterUI:
    """Tkinter desktop view with Russian labels, currency swap, and result metadata."""

    def __init__(
        self,
        master: tk.Misc | None = None,
        on_calculate: CalculateCallback | None = None,
    ) -> None:
        self._owns_root = master is None
        self.root = tk.Tk() if master is None else master
        self._on_calculate = on_calculate
        self._is_loading = False

        if isinstance(self.root, (tk.Tk, tk.Toplevel)):
            self.root.title("Конвертер валют (НБМ)")
            self.root.minsize(520, 420)
            self.root.resizable(False, False)

        self._currency_options = [format_currency_option(c.code) for c in SUPPORTED_CURRENCIES]
        self._option_by_code = {c.code: format_currency_option(c.code) for c in SUPPORTED_CURRENCIES}

        self.amount_var = tk.StringVar(master=self.root, value="")
        self.source_var = tk.StringVar(master=self.root, value=self._option_by_code["EUR"])
        self.target_var = tk.StringVar(master=self.root, value=self._option_by_code["MDL"])

        self.result_amount_var = tk.StringVar(master=self.root, value=_PLACEHOLDER)
        self.rate_var = tk.StringVar(master=self.root, value=_PLACEHOLDER)
        self.date_var = tk.StringVar(master=self.root, value=_PLACEHOLDER)
        self.source_info_var = tk.StringVar(master=self.root, value=_PLACEHOLDER)
        self.cache_status_var = tk.StringVar(master=self.root, value=_PLACEHOLDER)
        self.status_var = tk.StringVar(master=self.root, value="")
        self.error_var = tk.StringVar(master=self.root, value="")

        self._build_widgets()

    def _build_widgets(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        container = ttk.Frame(self.root, padding=16)
        container.grid(row=0, column=0, sticky="nsew")

        title_label = ttk.Label(
            container,
            text="Конвертер валют по официальному курсу НБМ",
            font=("Segoe UI", 12, "bold"),
        )
        title_label.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

        # Amount row
        ttk.Label(container, text="Сумма:", font=("Segoe UI", 10)).grid(
            row=1, column=0, sticky="w", pady=(0, 8)
        )
        self.amount_entry = ttk.Entry(
            container,
            textvariable=self.amount_var,
            font=("Segoe UI", 10),
            width=28,
        )
        self.amount_entry.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, 8))
        self.amount_entry.bind("<Return>", lambda _event: self.submit_conversion())

        # Source currency row
        ttk.Label(container, text="Из валюты:", font=("Segoe UI", 10)).grid(
            row=2, column=0, sticky="w", pady=(0, 8)
        )
        self.source_combo = ttk.Combobox(
            container,
            textvariable=self.source_var,
            values=self._currency_options,
            state="readonly",
            font=("Segoe UI", 10),
            width=30,
        )
        self.source_combo.grid(row=2, column=1, sticky="ew", pady=(0, 8))

        # Swap button spanning source/target rows
        self.swap_button = ttk.Button(
            container,
            text="⇄ Поменять",
            command=self.swap_currencies,
            width=14,
        )
        self.swap_button.grid(row=2, column=2, rowspan=2, padx=(10, 0), pady=(0, 8), sticky="ns")

        # Target currency row
        ttk.Label(container, text="В валюту:", font=("Segoe UI", 10)).grid(
            row=3, column=0, sticky="w", pady=(0, 12)
        )
        self.target_combo = ttk.Combobox(
            container,
            textvariable=self.target_var,
            values=self._currency_options,
            state="readonly",
            font=("Segoe UI", 10),
            width=30,
        )
        self.target_combo.grid(row=3, column=1, sticky="ew", pady=(0, 12))

        # Action row
        self.calculate_button = ttk.Button(
            container,
            text="Рассчитать",
            command=self.submit_conversion,
        )
        self.calculate_button.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        self.status_label = ttk.Label(
            container,
            textvariable=self.status_var,
            foreground="#1f4e79",
            font=("Segoe UI", 9),
        )
        self.status_label.grid(row=5, column=0, columnspan=3, sticky="w", pady=(0, 4))

        self.error_label = ttk.Label(
            container,
            textvariable=self.error_var,
            foreground="#b00020",
            font=("Segoe UI", 9, "bold"),
            wraplength=470,
            justify="left",
        )
        self.error_label.grid(row=6, column=0, columnspan=3, sticky="w", pady=(0, 8))

        # Result frame
        result_frame = ttk.LabelFrame(container, text="Результат конвертации", padding=12)
        result_frame.grid(row=7, column=0, columnspan=3, sticky="ew")
        result_frame.columnconfigure(1, weight=1)

        ttk.Label(result_frame, text="Итого:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=3
        )
        self.result_amount_label = ttk.Label(
            result_frame,
            textvariable=self.result_amount_var,
            font=("Segoe UI", 12, "bold"),
            foreground="#0b5345",
        )
        self.result_amount_label.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=3)

        ttk.Label(result_frame, text="Курс:", font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="w", pady=3
        )
        self.rate_label = ttk.Label(result_frame, textvariable=self.rate_var, font=("Segoe UI", 9))
        self.rate_label.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=3)

        ttk.Label(result_frame, text="Дата курса:", font=("Segoe UI", 9)).grid(
            row=2, column=0, sticky="w", pady=3
        )
        self.date_label = ttk.Label(result_frame, textvariable=self.date_var, font=("Segoe UI", 9))
        self.date_label.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=3)

        ttk.Label(result_frame, text="Источник:", font=("Segoe UI", 9)).grid(
            row=3, column=0, sticky="w", pady=3
        )
        self.source_info_label = ttk.Label(
            result_frame,
            textvariable=self.source_info_var,
            font=("Segoe UI", 9),
        )
        self.source_info_label.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=3)

        ttk.Label(result_frame, text="Состояние данных:", font=("Segoe UI", 9)).grid(
            row=4, column=0, sticky="w", pady=3
        )
        self.cache_status_label = ttk.Label(
            result_frame,
            textvariable=self.cache_status_var,
            font=("Segoe UI", 9, "bold"),
        )
        self.cache_status_label.grid(row=4, column=1, sticky="w", padx=(10, 0), pady=3)

        container.columnconfigure(1, weight=1)
        self.amount_entry.focus_set()

    def set_on_calculate(self, callback: CalculateCallback) -> None:
        """Set or replace the calculation callback."""
        self._on_calculate = callback

    def get_amount_text(self) -> str:
        """Return the raw text entered into the amount input."""
        return self.amount_var.get()

    def get_source_currency_code(self) -> str:
        """Return the selected source currency ISO code."""
        return extract_currency_code(self.source_var.get())

    def get_target_currency_code(self) -> str:
        """Return the selected target currency ISO code."""
        return extract_currency_code(self.target_var.get())

    def set_source_currency_code(self, code: str) -> None:
        """Select a source currency by ISO code."""
        self.source_var.set(self._option_by_code[code])

    def set_target_currency_code(self, code: str) -> None:
        """Select a target currency by ISO code."""
        self.target_var.set(self._option_by_code[code])

    def swap_currencies(self) -> None:
        """Exchange source and target currency selections while keeping the entered amount."""
        current_source = self.source_var.get()
        current_target = self.target_var.get()
        self.source_var.set(current_target)
        self.target_var.set(current_source)

    def submit_conversion(self) -> None:
        """Forward the current user inputs to the injected calculation callback."""
        if self._is_loading or self._on_calculate is None:
            return
        self._on_calculate(
            self.get_amount_text(),
            self.get_source_currency_code(),
            self.get_target_currency_code(),
        )

    def set_loading(self, is_loading: bool) -> None:
        """Update busy state while background rate retrieval runs."""
        self._is_loading = is_loading
        if is_loading:
            self.error_var.set("")
            self.status_var.set("Загрузка официальных курсов НБМ...")
            self.calculate_button.configure(state="disabled")
        else:
            self.status_var.set("")
            self.calculate_button.configure(state="normal")

    def clear_result(self) -> None:
        """Clear displayed conversion output and metadata."""
        self.result_amount_var.set(_PLACEHOLDER)
        self.rate_var.set(_PLACEHOLDER)
        self.date_var.set(_PLACEHOLDER)
        self.source_info_var.set(_PLACEHOLDER)
        self.cache_status_var.set(_PLACEHOLDER)
        self.cache_status_label.configure(foreground="#333333")

    def show_result(self, result: ConversionResult, request: ConversionRequest) -> None:
        """Display the conversion result, rate, date, source, and cache indicator."""
        self.error_var.set("")
        self.status_var.set("")

        formatted_amount = format_amount(result.display_amount)
        self.result_amount_var.set(f"{formatted_amount} {request.target_currency}")

        if request.source_currency == request.target_currency:
            self.rate_var.set(f"1:1 (1 {request.source_currency} = 1 {request.target_currency})")
            self.date_var.set("Не требуется (одинаковые валюты)")
            self.source_info_var.set(result.source)
            self.cache_status_var.set("Прямой пересчёт 1:1 без внешнего курса")
            self.cache_status_label.configure(foreground="#1f4e79")
            return

        formatted_rate = format_rate(result.display_rate)
        self.rate_var.set(
            f"1 {request.source_currency} = {formatted_rate} {request.target_currency}"
        )
        self.date_var.set(
            result.rate_date.strftime("%d.%m.%Y") if result.rate_date is not None else _PLACEHOLDER
        )
        self.source_info_var.set(
            "Национальный банк Молдовы (BNM)" if result.source == "BNM" else result.source
        )

        if result.is_cached:
            self.cache_status_var.set("Кэшированные данные (офлайн-режим)")
            self.cache_status_label.configure(foreground="#b45309")
        else:
            self.cache_status_var.set("Актуальные данные НБМ")
            self.cache_status_label.configure(foreground="#0b5345")

    def show_error(self, message: str) -> None:
        """Display a Russian error message and clear stale conversion results."""
        self.status_var.set("")
        self.clear_result()
        self.error_var.set(message)

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()
