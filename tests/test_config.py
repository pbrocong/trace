import os
from traceapp.config import Settings

def test_settings_reads_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost/db")
    monkeypatch.setenv("CLOVA_API_KEY", "test-key")
    s = Settings()
    assert s.database_url == "postgresql://u:p@localhost/db"
    assert s.clova_api_key == "test-key"
