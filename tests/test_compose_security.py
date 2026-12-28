from pathlib import Path

COMPOSE = Path(__file__).resolve().parents[1] / "docker-compose.yml"


def test_infrastructure_ports_bind_to_localhost_only():
    text = COMPOSE.read_text(encoding="utf-8")
    for port in ("5432", "6379", "9000", "9001"):
        assert f'"127.0.0.1:{port}:{port}"' in text
        assert f'"{port}:{port}"' not in text


def test_credentials_come_from_environment():
    text = COMPOSE.read_text(encoding="utf-8")
    assert "${POSTGRES_PASSWORD:-" in text
    assert "${MINIO_ROOT_PASSWORD:-" in text
    assert "--requirepass" in text
    assert "${REDIS_PASSWORD:-" in text
