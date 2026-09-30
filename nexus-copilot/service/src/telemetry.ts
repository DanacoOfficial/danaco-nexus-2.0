import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { OTLPMetricExporter } from '@opentelemetry/exporter-metrics-otlp-http';
import { PeriodicExportingMetricReader } from '@opentelemetry/sdk-metrics';
import { resourceFromAttributes } from '@opentelemetry/resources';
import type { AppConfig } from './config/config.js';

/** Śledzenie i metryki OTLP, gdy wskazano kolektor (OTEL_EXPORTER_OTLP_ENDPOINT); bez niego telemetria jest wyłączona. */
export function startTelemetry(config: AppConfig): NodeSDK | undefined {
  if (config.OTEL_EXPORTER_OTLP_ENDPOINT === undefined) return undefined;
  const sdk = new NodeSDK({
    resource: resourceFromAttributes({
      'service.name': 'nexus-assistant',
      'deployment.environment': config.NODE_ENV,
      'cloud.region': config.NEXUS_REGION,
    }),
    traceExporter: new OTLPTraceExporter({
      url: `${config.OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces`,
    }),
    metricReaders: [
      new PeriodicExportingMetricReader({
        exporter: new OTLPMetricExporter({
          url: `${config.OTEL_EXPORTER_OTLP_ENDPOINT}/v1/metrics`,
        }),
      }),
    ],
    instrumentations: [
      getNodeAutoInstrumentations({ '@opentelemetry/instrumentation-fs': { enabled: false } }),
    ],
  });
  sdk.start();
  return sdk;
}
