import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

import paho.mqtt.client as mqtt
import psycopg

from telemetry import COLLECTORS, MQTT_HOST, MQTT_PORT, TOPIC_PREFIX

READY = Path("/tmp/mqtt-subscribed")
INSERT_READING = """
    INSERT INTO collector_readings
        (message_id, run_id, collector_id, measured_at, fill_level, cycle, event_type)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (message_id) DO NOTHING
"""


def parse_reading(topic, payload):
    reading = json.loads(payload)
    if not isinstance(reading, dict):
        raise ValueError("the message must be a JSON object")

    message_id = UUID(reading["reading_id"])
    run_id = UUID(reading["run_id"])
    collector = reading["collector_id"]
    measured_at = datetime.fromisoformat(reading["measured_at"])
    level = reading["fill_level"]
    cycle = reading["cycle"]
    event = reading["event_type"]

    if collector not in COLLECTORS or topic != f"{TOPIC_PREFIX}/{collector}":
        raise ValueError("invalid collector for this topic")
    if measured_at.utcoffset() is None:
        raise ValueError("the reading timestamp must include a time zone")
    if type(level) not in (int, float) or not 0 <= level <= 100:
        raise ValueError("fill level must be between 0 and 100")
    if type(cycle) is not int or not 1 <= cycle <= 2_147_483_647:
        raise ValueError("invalid cycle number")
    if event not in ("measurement", "emptying"):
        raise ValueError("invalid event type")
    if event == "emptying" and (level != 0 or cycle < 2):
        raise ValueError("an emptying event must start a new cycle at zero percent")

    return message_id, run_id, collector, measured_at, level, cycle, event


def on_connect(client, database, flags, reason_code, properties):
    if reason_code.is_failure:
        raise RuntimeError(f"MQTT connection refused: {reason_code}")
    result, _ = client.subscribe(f"{TOPIC_PREFIX}/+", qos=1)
    if result != mqtt.MQTT_ERR_SUCCESS:
        raise RuntimeError(f"Failed to request an MQTT subscription: {result}")


def on_subscribe(client, database, mid, reason_codes, properties):
    if not reason_codes or any(code.is_failure for code in reason_codes):
        raise RuntimeError(f"MQTT subscription refused: {reason_codes}")
    READY.touch()
    print("Consumer subscribed to collector topics")


def on_disconnect(client, database, flags, reason_code, properties):
    READY.unlink(missing_ok=True)


def on_message(client, database, message):
    try:
        reading = parse_reading(message.topic, message.payload)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError) as error:
        print(f"Discarded invalid message on {message.topic}: {error}")
    else:
        with database.transaction():
            inserted = database.execute(INSERT_READING, reading).rowcount
        if inserted:
            print(f"Stored {reading[2]} {reading[3].isoformat()} {reading[6]}")
        else:
            print(f"Ignored duplicate reading: {reading[0]}")
    client.ack(message.mid, message.qos)


def main():
    READY.unlink(missing_ok=True)
    try:
        with psycopg.connect(connect_timeout=5) as database:
            with database.transaction():
                database.execute(Path("db/telemetry.sql").read_text(encoding="utf-8"))

            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2,
                client_id="school-recycling-consumer",
                clean_session=False,
                userdata=database,
                manual_ack=True,
            )
            client.on_connect = on_connect
            client.on_subscribe = on_subscribe
            client.on_disconnect = on_disconnect
            client.on_message = on_message
            client.connect(MQTT_HOST, MQTT_PORT)
            client.loop_forever()
    finally:
        READY.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
