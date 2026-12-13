import pytest


@pytest.fixture(autouse=True)
def dil_modeli_kapali(monkeypatch):
    """Bilgisayarda .env olsa bile testler gerçek modele istek göndermez."""
    monkeypatch.setenv("DIL_MODELI", "kapali")
