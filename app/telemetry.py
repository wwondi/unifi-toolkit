import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

INTERFERE_ENDPOINT = "https://api.interfere.com/drain/v1/traces"

_provider = None


def init_tracing(app):
    global _provider
    if _provider is not None:
        return

    key = os.getenv("INTERFERE_TELEMETRY_KEY")
    if not key:
        return

    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        exporter = OTLPSpanExporter()
    else:
        exporter = OTLPSpanExporter(
            endpoint=INTERFERE_ENDPOINT,
            headers={"Authorization": f"Bearer {key}"},
        )

    resource = Resource.create(
        {"service.name": os.getenv("OTEL_SERVICE_NAME", "unifi-toolkit")}
    )
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    _provider = provider


def shutdown_tracing():
    global _provider
    if _provider is None:
        return
    _provider.shutdown()
    _provider = None
