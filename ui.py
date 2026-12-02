"""Russian-language Tkinter interface."""

import tkinter as tk
from tkinter import ttk

from converter import (
    ConversionError,
    ConversionRequest,
    ConversionResult,
    SUPPORTED_CURRENCIES,
    parse_amount,
)
from main import ConversionController, ConversionWorkflow


def swap_currencies(source: str, target: str) -> tuple[str, str]:
    return target, source


class CurrencyConverterApp(ttk.Frame):
    def __init__(self, master, workflow: ConversionWorkflow):
        super().__init__(master, padding=16)
        self.master = master
        self.controller = ConversionController(
            workflow, self._show_result, self._show_error
        )
        self.amount_var = tk.StringVar(value="1")
        self.source_var = tk.StringVar(value="EUR")
        self.target_var = tk.StringVar(value="MDL")
        self.result_var = tk.StringVar()
        self.rate_var = tk.StringVar()
        self.date_var = tk.StringVar()
        self.source_info_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self._build()
        self.pack(fill="both", expand=True)
        self.after(50, self._poll)

    def _build(self) -> None:
        currencies = list(SUPPORTED_CURRENCIES)
        ttk.Label(self, text="Сумма").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(self, textvariable=self.amount_var, width=24).grid(
            row=0, column=1, columnspan=2, sticky="ew", pady=4
        )
        ttk.Label(self, text="Из валюты").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(
            self, textvariable=self.source_var, values=currencies, state="readonly"
        ).grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Label(self, text="В валюту").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(
            self, textvariable=self.target_var, values=currencies, state="readonly"
        ).grid(row=2, column=1, sticky="ew", pady=4)
        self.swap_button = ttk.Button(self, text="Поменять", command=self._swap)
        self.swap_button.grid(row=1, column=2, rowspan=2, padx=(8, 0), sticky="ns")
        self.calculate_button = ttk.Button(
            self, text="Конвертировать", command=self._calculate
        )
        self.calculate_button.grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=(10, 8)
        )
        for row, variable in enumerate(
            (self.result_var, self.rate_var, self.date_var, self.source_info_var, self.status_var),
            start=4,
        ):
            ttk.Label(self, textvariable=variable, wraplength=360).grid(
                row=row, column=0, columnspan=3, sticky="w", pady=2
            )
        self.columnconfigure(1, weight=1)

    def _swap(self) -> None:
        source, target = swap_currencies(self.source_var.get(), self.target_var.get())
        self.source_var.set(source)
        self.target_var.set(target)

    def _calculate(self) -> None:
        self._clear_result()
        try:
            amount = parse_amount(self.amount_var.get())
            request = ConversionRequest(
                amount, self.source_var.get(), self.target_var.get()
            )
            if request.source_currency not in SUPPORTED_CURRENCIES:
                raise ConversionError("Выберите исходную валюту.")
            if request.target_currency not in SUPPORTED_CURRENCIES:
                raise ConversionError("Выберите целевую валюту.")
        except ConversionError as error:
            self._show_error(str(error))
            return
        self.calculate_button.configure(state="disabled")
        self.status_var.set("Получение курса...")
        self.controller.submit(request)

    def _poll(self) -> None:
        self.controller.deliver_pending()
        if not self.controller.is_running and str(self.calculate_button["state"]) == "disabled":
            self.calculate_button.configure(state="normal")
        self.after(50, self._poll)

    def _clear_result(self) -> None:
        self.result_var.set("")
        self.rate_var.set("")
        self.date_var.set("")
        self.source_info_var.set("")
        self.status_var.set("")

    def _show_result(self, result: ConversionResult) -> None:
        self.result_var.set(
            f"Результат: {result.display_amount} {result.target_currency}"
        )
        self.rate_var.set(
            f"Курс {result.source_currency} -> {result.target_currency}: "
            f"{result.display_rate}"
        )
        self.date_var.set(
            f"Дата курса: {result.rate_date.isoformat()}"
            if result.rate_date is not None
            else "Дата курса: не применимо"
        )
        self.source_info_var.set(f"Источник: {result.source}")
        self.status_var.set(
            "Используются сохранённые данные" if result.is_cached else ""
        )

    def _show_error(self, message: str) -> None:
        self._clear_result()
        self.status_var.set(message)
