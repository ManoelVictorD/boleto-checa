import pytest
from fastapi.testclient import TestClient

from boleto_checa.app import create_app
from boleto_checa.config import Config


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app(Config()), raise_server_exceptions=False)
