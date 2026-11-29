# Smart Recycling Collection in Public Schools

School staff have limited time to check recycling bins. A bin that fills quickly can overflow before a fuller bin with a slower fill rate. This IoT prototype simulates paper, plastic, and metal bins and recommends which one to empty first. The expected social benefit is to help staff plan collection rounds and keep shared spaces cleaner. The prototype uses virtual sensors and has been evaluated in simulation.

## Architecture

![Architecture diagram showing the Python simulator, Mosquitto, Python consumer, PostgreSQL, and Streamlit dashboard](docs/diagrama-arquitetura.svg)

The simulator publishes timestamped readings over MQTT. The consumer validates messages and stores them in PostgreSQL, deduplicating by reading ID. The dashboard uses up to three readings from the current fill cycle to estimate the time until each bin reaches 100%. It ranks full bins first, then bins with the shortest forecast time. If no forecast is available, it uses the highest current fill level. The standalone evaluation reuses the same forecast and priority rules.

## Run locally

Install Docker with Docker Compose and `make`. From the repository directory, run:

```sh
make up
```

Open the Portuguese-language dashboard at [http://localhost:8501](http://localhost:8501). Docker installs the Python dependencies and initializes PostgreSQL automatically.

| Command | Purpose |
| --- | --- |
| `make up` | Build the image, start the services, and wait for readiness. |
| `make logs` | Follow the service logs. |
| `make evaluate` | Compare both strategies in three repeatable simulated scenarios. |
| `make down` | Stop the services and preserve the PostgreSQL volume. |

## Replay the demo

![Streamlit dashboard showing plastic ranked first despite being less full than paper](docs/painel-demonstracao.png)

The demo advances two simulated minutes per real second. New readings arrive
about every five seconds, and the sequence takes about 35 seconds.

1. Leave the dashboard open and run `docker compose restart simulator`. Each replay has its own run ID, and the dashboard selects the latest run.
2. Watch plastic move ahead of paper in the collection order. Plastic is **64%** full and paper is **80%** full, but plastic is predicted to fill first.
3. In the history chart, look for the plastic level dropping to zero. Paper takes priority after the bin is emptied. The next plastic reading lets the dashboard forecast its fill time for the new cycle.

Use `docker compose logs simulator consumer` to review the sequence after it finishes.

## Evaluation results

The metric is the total discarded volume above bin capacity, measured in simulated capacity units before sensor readings are capped at 100%. Each strategy served three rounds in each scenario, with one bin emptied per round.

| Scenario | Highest fill level | Shortest forecast time |
| --- | ---: | ---: |
| Steady rate | 0 | 0 |
| Post-recess peak | 29 | 7 |
| Slowdown after the peak | 0 | 7 |

The forecast helped during the post-recess peak, tied at a steady rate, and performed worse after the slowdown. These results describe the three simulated sequences.
