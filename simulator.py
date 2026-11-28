import json
import time
from datetime import datetime, timedelta, timezone
from threading import Event
from uuid import uuid4, uuid5

import paho.mqtt.client as mqtt

from telemetry import COLLECTORS, MQTT_HOST, MQTT_PORT, TOPIC_PREFIX

START = datetime(2026, 11, 27, 9, 40, tzinfo=timezone(timedelta(hours=-3)))

SIMULATED_MINUTES_PER_SECOND = 10

SCENARIO = (
    (0, (70, 20, 25)),
    (10, (72, 24, 26)),
    (20, (78, 44, 30)),
    (30, (80, 64, 31)),
    (40, (82, 84, 32)),
    (50, (84, 0, 33)),
    (60, (86, 20, 34)),
    (70, (88, 40, 35)),
)

EMPTY_MINUTE = 50


def main():
    run_id = uuid4()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_start()

    try:
        start = time.monotonic()

        for minute, levels in SCENARIO:
            deadline = start + minute / SIMULATED_MINUTES_PER_SECOND
            time.sleep(max(0, deadline - time.monotonic()))
            measured_at = (START + timedelta(minutes=minute)).isoformat()

            for collector, level in zip(COLLECTORS, levels, strict=True):
                emptied = collector == "plastico" and minute == EMPTY_MINUTE
                cycle = 2 if collector == "plastico" and minute >= EMPTY_MINUTE else 1
                payload = {
                    "reading_id": str(uuid5(run_id, f"{collector}/{minute}")),
                    "run_id": str(run_id),
                    "collector_id": collector,
                    "measured_at": measured_at,
                    "fill_level": level,
                    "cycle": cycle,
                    "event_type": "emptying" if emptied else "measurement",
                }
                publication = client.publish(
                    f"{TOPIC_PREFIX}/{collector}", json.dumps(payload), qos=1
                )
                publication.wait_for_publish(timeout=10)

                if not publication.is_published():
                    raise TimeoutError("The broker did not acknowledge the message")

                print(f"Published {json.dumps(payload)}")
        print(f"Simulation complete. Run ID: {run_id}")
    finally:
        client.disconnect()
        client.loop_stop()

    Event().wait()


if __name__ == "__main__":
    main()
