from __future__ import annotations

import os

from fastapi import FastAPI
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

DEFAULT_SERVICE_NAME = "unifi-toolkit"
INTERFERE_TRACES_URL = "https://api.interfere.com/drain/v1/traces"

_provider: TracerProvider | None = None


def setup_tracing(app: FastAPI) -> None:
    global _provider

    key = os.getenv("INTERFERE_TELEMETRY_KEY")
    if not key or _provider is not None:
        return

    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        exporter = OTLPSpanExporter()
    else:
        exporter = OTLPSpanExporter(
            endpoint=INTERFERE_TRACES_URL,
            headers={"Authorization": f"Bearer {key}"},
        )

    service_name = os.getenv("OTEL_SERVICE_NAME") or DEFAULT_SERVICE_NAME
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(BatchSpanProcessor(exporter))
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    _provider = provider


def shutdown_tracing() -> None:
    if _provider is not None:
        _provider.shutdown()
