# rt-timeseries

Planta industrial simulada que genera datos en tiempo real para practicar
análisis de series temporales e inteligencia artificial aplicada a procesos.

## Qué hace

- Simula un depósito (T-101) con bomba, válvula, dos lazos de control y
  sensores con rangos de operación típicos.
- Publica las medidas por MQTT, las almacena en una base de datos de series
  temporales y las visualiza en dashboards.
- Inyecta fallos realistas (sensores, actuadores, proceso y datos) para
  entrenar y evaluar modelos de detección de anomalías y predicción.

## Tecnologías

Python · MQTT (Mosquitto) · TimescaleDB · Grafana · Docker Compose

## Documentación

- [Diseño de la planta](docs/planta.md): física, tags y catálogo de fallos.

## Estado

En desarrollo: montando la infraestructura del MVP.