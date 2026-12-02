"""Composition root and conversion workflow orchestration for the BNM currency converter."""

from __future__ import annotations

import queue
import threading
import tkinter as tk

from cache import (
    CacheCorruptError,
    CacheError,
    CacheNotFoundError,
    CacheSchemaError,
    RateCache,
)
from converter import (
    ConversionRequest,
    ConversionResult,
    MissingRateError,
    ValidationError,
    build_conversion_request,
    convert_amount,
)
from rate_provider import (
    BnmRateProvider,
    RateNetworkError,
    RateProviderError,
)
from ui import CurrencyConverterUI


class WorkflowError(Exception):
    """User-facing recoverable workflow error with a Russian message."""


def _format_cache_fallback_failure(
    provider_error: Exception,
    cache_error: CacheError,
) -> str:
    if isinstance(provider_error, RateNetworkError):
        provider_reason = (
            "Не удалось получить актуальные курсы НБМ (ошибка сети или превышено время ожидания)"
        )
    else:
        provider_reason = "Получены некорректные или неполные данные от НБМ"

    if isinstance(cache_error, CacheNotFoundError):
        return (
            f"{provider_reason}, а локальный кэш курсов отсутствует. "
            "Проверьте подключение к интернету и повторите попытку."
        )
    if isinstance(cache_error, (CacheSchemaError, CacheCorruptError)):
        return (
            f"{provider_reason}, а сохранённый локальный кэш повреждён "
            "или имеет неподдерживаемый формат."
        )
    return f"{provider_reason}, и не удалось прочитать локальный кэш курсов."


class ConversionWorkflow:
    """Coordinate validation, live BNM retrieval, cache persistence, and offline fallback."""

    def __init__(
        self,
        provider: BnmRateProvider,
        cache: RateCache,
    ) -> None:
        self.provider = provider
        self.cache = cache

    def execute(
        self,
        raw_amount: str,
        source_currency: str,
        target_currency: str,
    ) -> ConversionResult:
        """Validate raw inputs and return a ConversionResult or raise ValidationError/WorkflowError."""
        request = build_conversion_request(raw_amount, source_currency, target_currency)
        return self.execute_request(request)

    def execute_request(self, request: ConversionRequest) -> ConversionResult:
        """Execute conversion for an already validated ConversionRequest."""
        if request.source_currency == request.target_currency:
            return convert_amount(request, rate_set=None, is_cached=False)

        try:
            live_rates = self.provider.get_rates()
            result = convert_amount(request, rate_set=live_rates, is_cached=False)
        except (RateProviderError, MissingRateError) as provider_exc:
            return self._convert_with_cache(request, provider_exc)

        try:
            self.cache.save(live_rates)
        except CacheError:
            # A cache write failure must not discard an already valid live conversion.
            pass
        return result

    def _convert_with_cache(
        self,
        request: ConversionRequest,
        provider_error: Exception,
    ) -> ConversionResult:
        try:
            cached_rates = self.cache.load()
        except CacheError as cache_exc:
            raise WorkflowError(
                _format_cache_fallback_failure(provider_error, cache_exc)
            ) from cache_exc

        try:
            return convert_amount(request, rate_set=cached_rates, is_cached=True)
        except MissingRateError as missing_exc:
            raise WorkflowError(
                "Необходимый курс валюты недоступен ни в текущих данных НБМ, "
                "ни в локальном кэше."
            ) from missing_exc


class CurrencyConverterApp:
    """Tkinter application controller running blocking I/O in a background worker thread."""

    def __init__(
        self,
        *,
        provider: BnmRateProvider | None = None,
        cache: RateCache | None = None,
        root: tk.Misc | None = None,
    ) -> None:
        self.workflow = ConversionWorkflow(
            provider=provider or BnmRateProvider(),
            cache=cache or RateCache(),
        )
        self.ui = CurrencyConverterUI(master=root, on_calculate=self.handle_calculate)
        self.root = self.ui.root
        self._result_queue: queue.Queue[
            tuple[int, ConversionRequest, ConversionResult | None, str | None]
        ] = queue.Queue()
        self._request_seq = 0
        self._polling = False

    def handle_calculate(
        self,
        raw_amount: str,
        source_currency: str,
        target_currency: str,
    ) -> None:
        """Validate synchronously on the UI thread, then run external rate lookup asynchronously."""
        try:
            request = build_conversion_request(raw_amount, source_currency, target_currency)
        except ValidationError as exc:
            self.ui.show_error(str(exc))
            return

        if request.source_currency == request.target_currency:
            result = convert_amount(request, rate_set=None, is_cached=False)
            self.ui.show_result(result, request)
            return

        self._request_seq += 1
        req_id = self._request_seq
        self.ui.set_loading(True)

        worker = threading.Thread(
            target=self._worker_execute,
            args=(req_id, request),
            daemon=True,
        )
        worker.start()

        if not self._polling:
            self._polling = True
            self.root.after(50, self._poll_queue)

    def _worker_execute(self, req_id: int, request: ConversionRequest) -> None:
        try:
            result = self.workflow.execute_request(request)
            self._result_queue.put((req_id, request, result, None))
        except WorkflowError as exc:
            self._result_queue.put((req_id, request, None, str(exc)))
        except Exception as exc:
            self._result_queue.put(
                (req_id, request, None, f"Непредвиденная ошибка при расчёте: {exc}")
            )

    def _poll_queue(self) -> None:
        processed_latest = False
        while True:
            try:
                req_id, request, result, error_message = self._result_queue.get_nowait()
            except queue.Empty:
                break

            if req_id != self._request_seq:
                continue

            processed_latest = True
            self.ui.set_loading(False)
            if error_message is not None:
                self.ui.show_error(error_message)
            elif result is not None:
                self.ui.show_result(result, request)

        if processed_latest and self._result_queue.empty():
            self._polling = False
        else:
            self.root.after(50, self._poll_queue)

    def run(self) -> None:
        """Start the desktop application event loop."""
        self.ui.run()


def main() -> None:
    """Application entry point."""
    app = CurrencyConverterApp()
    app.run()


if __name__ == "__main__":
    main()
