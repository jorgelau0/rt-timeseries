# Simulator

Simulates tank T-101 (pump, inlet valve, level and flow PID loops) and
publishes its instrument readings to MQTT in real time.

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- A running MQTT broker (see the root `docker-compose.yml`)

## Run

    uv sync
    uv run simulator

## Configuration

| Variable    | Default     | Description        |
| ----------- | ----------- | ------------------ |
| `MQTT_HOST` | `localhost` | MQTT broker host   |
| `MQTT_PORT` | `1883`      | MQTT broker port   |

## Output

Topic: `demo/plant1/tanks/T101/<TAG>`

    {"ts": 1764625000123, "value": 60.0, "unit": "%", "quality": "good"}

## Structure

- `clock.py`: simulated time and speed-up factor
- `process.py`: tank, valve and pump physics
- `control.py`: PID controllers
- `instruments.py`: real value → measured value (noise, quality, faults)
- `publisher.py`: MQTT publishing

See `docs/planta.md` for the plant design.