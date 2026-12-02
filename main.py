"""Application workflow and desktop application entry point."""

import logging
import queue
import threading
from typing import Callable

from cache import CacheError, RateCache
from converter import (
    ConversionError,
    ConversionRequest,
    ConversionResult,
    convert,
)
from rate_provider import ProviderError, RateSet, fetch_rate_set


class WorkflowError(RuntimeError):
    """Raised when no valid rate set is available for a conversion."""


class ConversionWorkflow:
    def __init__(self, provider=None, cache: RateCache | None = None):
        self.provider = provider or fetch_rate_set
        self.cache = cache or RateCache()

    def convert(self, request: ConversionRequest) -> ConversionResult:
        if request.source_currency == request.target_currency:
            return convert(request)
        try:
            rate_set = self.provider()
        except ProviderError as provider_error:
            try:
                cached = self.cache.load()
            except CacheError as cache_error:
                raise WorkflowError(
                    "Не удалось получить актуальные курсы, а локальный кеш повреждён."
                ) from cache_error
            if cached is None:
                raise WorkflowError(
                    "Курсы недоступны: нет подключения и сохранённых данных."
                ) from provider_error
            try:
                return convert(request, cached, is_cached=True)
            except ConversionError as error:
                raise WorkflowError("Нет подходящих сохранённых курсов.") from error
        if not isinstance(rate_set, RateSet):
            raise WorkflowError("Поставщик вернул некорректный набор курсов.")
        try:
            self.cache.save(rate_set)
        except CacheError as error:
            raise WorkflowError("Не удалось сохранить полученные курсы.") from error
        try:
            return convert(request, rate_set)
        except ConversionError as error:
            raise WorkflowError("Не удалось выполнить конвертацию.") from error


class ConversionController:
    """Run conversions off the Tk event loop and deliver results on its thread."""

    def __init__(self, workflow: ConversionWorkflow, on_result: Callable, on_error: Callable):
        self.workflow = workflow
        self.on_result = on_result
        self.on_error = on_error
        self._results: queue.Queue = queue.Queue()
        self._running = threading.Event()

    def submit(self, request: ConversionRequest) -> threading.Thread:
        self._running.set()
        worker = threading.Thread(
            target=self._run,
            args=(request,),
            daemon=True,
        )
        worker.start()
        return worker

    def _run(self, request: ConversionRequest) -> None:
        try:
            self._results.put((True, self.workflow.convert(request)))
        except (WorkflowError, ConversionError) as error:
            self._results.put((False, str(error)))
        except Exception:
            logging.exception("Unexpected conversion failure")
            self._results.put((False, "Произошла внутренняя ошибка. Повторите попытку."))
        finally:
            self._running.clear()

    @property
    def is_running(self) -> bool:
        return self._running.is_set()

    def deliver_pending(self) -> None:
        while True:
            try:
                succeeded, payload = self._results.get_nowait()
            except queue.Empty:
                return
            if succeeded:
                self.on_result(payload)
            else:
                self.on_error(payload)


def main() -> None:
    import tkinter as tk

    from ui import CurrencyConverterApp

    root = tk.Tk()
    root.title("Конвертер валют")
    root.resizable(False, False)
    CurrencyConverterApp(root, ConversionWorkflow())
    root.mainloop()


if __name__ == "__main__":
    main()
