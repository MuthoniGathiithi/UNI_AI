import pytest

from scripts.load_data import QuestionLoader


@pytest.fixture(scope="session")
def loader():
    return QuestionLoader()


@pytest.fixture(autouse=True)
def no_settings(monkeypatch):
    """Tests must not depend on the model settings of the computer they run on."""
    for name in ("UNI_AI_MODEL_URL", "UNI_AI_MODEL", "UNI_AI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
