from __future__ import annotations

import json
import ssl
from dataclasses import dataclass
from unittest.mock import Mock, patch

import paho.mqtt.client as mqtt

from frigate_media_backup.config import MqttConfig
from frigate_media_backup.events import ClipEvent
from frigate_media_backup.mqtt_runner import MqttRunner


class FakeService:
    def __init__(self) -> None:
        self.events: list[ClipEvent] = []
        self.retry_checks = 0

    def handle_event(self, event: ClipEvent) -> None:
        self.events.append(event)

    def process_due_retries(self) -> int:
        self.retry_checks += 1
        return 0


@dataclass(frozen=True)
class FakeMqttMessage:
    topic: str
    payload: bytes


def test_mqtt_defaults_to_plaintext() -> None:
    with patch.object(mqtt.Client, "tls_set") as tls_set:
        MqttRunner(MqttConfig(host="mosquitto"), Mock())

    tls_set.assert_not_called()


def test_mqtt_tls_verifies_broker_with_system_trust() -> None:
    with patch.object(ssl.SSLContext, "load_default_certs", autospec=True) as load_defaults:
        MqttRunner(MqttConfig(host="mosquitto", tls_enabled=True), Mock())

    load_defaults.assert_called_once()
    context = load_defaults.call_args.args[0]
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_mqtt_tls_passes_ca_and_client_credentials_to_paho() -> None:
    config = MqttConfig(
        host="mosquitto",
        tls_enabled=True,
        tls_ca_certs="ca.pem",
        tls_certfile="client.pem",
        tls_keyfile="client.key",
    )
    with patch.object(mqtt.Client, "tls_set") as tls_set:
        MqttRunner(config, Mock())

    tls_set.assert_called_once_with(
        ca_certs="ca.pem",
        certfile="client.pem",
        keyfile="client.key",
        cert_reqs=ssl.CERT_REQUIRED,
        tls_version=ssl.PROTOCOL_TLS_CLIENT,
    )


def test_mqtt_message_is_queued_without_processing_immediately() -> None:
    service = FakeService()
    runner = MqttRunner(MqttConfig(host="mosquitto"), service)  # type: ignore[arg-type]

    runner.on_message(None, None, review_message("review-live"))  # type: ignore[arg-type]

    assert service.events == []
    assert runner.event_queue.qsize() == 1

    runner.start_worker()
    runner.event_queue.join()
    runner.stop_worker()

    assert [event.event_id for event in service.events] == ["review-live"]


def test_live_mqtt_events_are_prioritised_over_startup_backfill() -> None:
    service = FakeService()
    runner = MqttRunner(
        MqttConfig(host="mosquitto"),
        service,  # type: ignore[arg-type]
        startup_events=[ClipEvent("startup-1", "front", 10.0, 20.0)],
    )

    runner.enqueue_startup_events()
    runner.on_message(None, None, review_message("live-1"))  # type: ignore[arg-type]

    runner.start_worker()
    runner.event_queue.join()
    runner.stop_worker()

    assert [event.event_id for event in service.events] == ["live-1", "startup-1"]


def test_worker_checks_deferred_retries_between_queued_events() -> None:
    service = FakeService()
    runner = MqttRunner(
        MqttConfig(host="mosquitto"),
        service,  # type: ignore[arg-type]
        startup_events=[
            ClipEvent("startup-1", "front", 10.0, 20.0),
            ClipEvent("startup-2", "front", 20.0, 30.0),
        ],
        retry_poll_interval_seconds=60,
    )

    runner.enqueue_startup_events()
    runner.start_worker()
    runner.event_queue.join()
    runner.stop_worker()

    assert [event.event_id for event in service.events] == ["startup-1", "startup-2"]
    assert service.retry_checks == 2


def test_stop_worker_drains_already_queued_events() -> None:
    service = FakeService()
    runner = MqttRunner(
        MqttConfig(host="mosquitto"),
        service,  # type: ignore[arg-type]
        startup_events=[
            ClipEvent("startup-1", "front", 10.0, 20.0),
            ClipEvent("startup-2", "front", 20.0, 30.0),
            ClipEvent("startup-3", "front", 30.0, 40.0),
        ],
        retry_poll_interval_seconds=60,
    )

    runner.enqueue_startup_events()
    runner.start_worker()
    runner.stop_worker()

    assert [event.event_id for event in service.events] == [
        "startup-1",
        "startup-2",
        "startup-3",
    ]
    assert runner.event_queue.empty()


def review_message(review_id: str) -> FakeMqttMessage:
    payload = {
        "type": "end",
        "after": {
            "id": review_id,
            "camera": "front",
            "start_time": 100.0,
            "end_time": 110.0,
        },
    }
    return FakeMqttMessage("frigate/reviews", json.dumps(payload).encode())
