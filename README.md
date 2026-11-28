# school-recycling-iot

An IoT prototype for public schools that simulates fill levels for paper, plastic,
and metal recycling bins. The readings support forecasts of which bin will fill
first.

## Run locally

Install Docker, Docker Compose, and `make`. From the project directory, run:

```sh
make up
```

Open the [Streamlit dashboard](http://localhost:8501).

- `make logs` follows the service logs.
- `make down` stops the services and preserves the database.
- `make evaluate` compares the two collection strategies in three simulated scenarios.
