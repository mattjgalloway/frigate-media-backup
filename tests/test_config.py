from pathlib import Path

import pytest

from frigate_media_backup.config import ConfigError, load_config, parse_config


def base_config(tmp_path: Path) -> dict[str, object]:
    return {
        "frigate": {"base_url": "http://frigate:5000/"},
        "mqtt": {"host": "mosquitto"},
        "state": {
            "path": str(tmp_path / "state.sqlite"),
            "tmp_dir": str(tmp_path / "tmp"),
        },
        "destinations": [{"type": "filesystem", "name": "local", "path": str(tmp_path)}],
    }


def test_parse_config_trims_frigate_base_url(tmp_path: Path) -> None:
    config = parse_config(base_config(tmp_path))

    assert config.frigate.base_url == "http://frigate:5000"
    assert config.mqtt.topic_prefix == "frigate"
    assert config.mqtt.tls_enabled is False
    assert config.mqtt.port == 1883
    assert config.destinations[0].name == "local"


@pytest.mark.parametrize("value", ['"false"', '"true"', "1", "null"])
def test_mqtt_tls_requires_yaml_boolean(tmp_path: Path, value: str) -> None:
    example = Path("examples/config.yaml").read_text(encoding="utf-8")
    config = tmp_path / "config.yaml"
    config.write_text(example.replace("tls_enabled: false", f"tls_enabled: {value}"))

    with pytest.raises(ConfigError, match="tls_enabled"):
        load_config(config)


@pytest.mark.parametrize("field", ["tls_ca_certs", "tls_certfile", "tls_keyfile"])
def test_mqtt_tls_files_require_tls(tmp_path: Path, field: str) -> None:
    raw = base_config(tmp_path)
    raw["mqtt"] = {"host": "mosquitto", field: "/run/secrets/file.pem"}

    with pytest.raises(ConfigError, match="tls_enabled"):
        parse_config(raw)


@pytest.mark.parametrize("value", ["", 1])
def test_mqtt_tls_rejects_invalid_ca_path(tmp_path: Path, value: object) -> None:
    raw = base_config(tmp_path)
    raw["mqtt"] = {"host": "mosquitto", "tls_enabled": True, "tls_ca_certs": value}

    with pytest.raises(ConfigError, match="tls_ca_certs"):
        parse_config(raw)


def test_mqtt_tls_key_requires_certificate(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["mqtt"] = {"host": "mosquitto", "tls_enabled": True, "tls_keyfile": "client.key"}

    with pytest.raises(ConfigError, match="tls_certfile"):
        parse_config(raw)


def test_mqtt_tls_files_and_port(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["mqtt"] = {
        "host": "mosquitto",
        "port": 8883,
        "tls_enabled": True,
        "tls_ca_certs": "/run/secrets/ca.pem",
        "tls_certfile": "/run/secrets/client.pem",
        "tls_keyfile": "/run/secrets/client.key",
    }

    mqtt = parse_config(raw).mqtt

    assert mqtt.tls_enabled is True
    assert mqtt.port == 8883
    assert mqtt.tls_ca_certs == "/run/secrets/ca.pem"
    assert mqtt.tls_certfile == "/run/secrets/client.pem"
    assert mqtt.tls_keyfile == "/run/secrets/client.key"


def test_frigate_auth_requires_username_and_password(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["frigate"] = {"base_url": "https://frigate:8971", "username": "backup"}

    with pytest.raises(ConfigError, match="Frigate auth requires"):
        parse_config(raw)


def test_password_file_is_loaded(tmp_path: Path) -> None:
    password_file = tmp_path / "password"
    password_file.write_text("secret\n", encoding="utf-8")
    raw = base_config(tmp_path)
    raw["frigate"] = {
        "base_url": "https://frigate:8971",
        "username": "backup",
        "password_file": str(password_file),
    }

    config = parse_config(raw)

    assert config.frigate.password_value == "secret"


def test_nested_upload_controls_are_parsed(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["uploads"] = {
        "snapshots": {
            "enabled": True,
            "cameras": ["front"],
            "objects": ["person"],
            "min_interval_seconds": 30,
        },
        "clips": {
            "enabled": True,
            "cameras": ["garden"],
            "padding_before_seconds": 10,
            "padding_after_seconds": 15,
            "max_retry_age_hours": 48,
        },
    }

    config = parse_config(raw)

    assert config.uploads.snapshots.enabled is True
    assert config.uploads.snapshots.cameras == ("front",)
    assert config.uploads.snapshots.objects == ("person",)
    assert config.uploads.snapshots.min_interval_seconds == 30
    assert config.uploads.clips.cameras == ("garden",)
    assert config.uploads.clips.padding_before_seconds == 10
    assert config.uploads.clips.padding_after_seconds == 15
    assert config.uploads.clips.max_retry_age_hours == 48


def test_startup_backfill_controls_are_parsed(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["backfill"] = {
        "on_start": {
            "enabled": True,
            "since_hours": 6,
            "limit": 50,
        }
    }

    config = parse_config(raw)

    assert config.backfill.on_start.enabled is True
    assert config.backfill.on_start.since_hours == 6
    assert config.backfill.on_start.limit == 50


def test_clip_retry_age_must_not_be_negative(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["uploads"] = {"clips": {"max_retry_age_hours": -1}}

    with pytest.raises(ConfigError, match="max_retry_age_hours"):
        parse_config(raw)


def test_destination_names_must_be_unique(tmp_path: Path) -> None:
    raw = base_config(tmp_path)
    raw["destinations"] = [
        {"type": "filesystem", "name": "local", "path": str(tmp_path / "a")},
        {"type": "filesystem", "name": "local", "path": str(tmp_path / "b")},
    ]

    with pytest.raises(ConfigError, match="unique"):
        parse_config(raw)


def test_example_config_loads() -> None:
    config = load_config(Path("examples/config.yaml"))

    assert config.destinations[0].type == "filesystem"
