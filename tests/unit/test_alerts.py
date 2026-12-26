from unittest.mock import patch
import json
import pytest
from cityflow.alerts import alert


@pytest.mark.parametrize("status", [204, 302, 500])
def test_no_redirects_or_secret_logs(status, monkeypatch, capsys):
    monkeypatch.setenv("CITYFLOW_ALERT_URL", "https://example.invalid/hook?key=secret")
    with patch("cityflow.alerts.http.client.HTTPSConnection") as factory:
        connection = factory.return_value
        connection.getresponse.return_value.status = status
        assert alert("test") == (status == 204)
        connection.request.assert_called_once()
        method, path, body, _ = connection.request.call_args.args
        assert method == "POST" and path == "/hook?key=secret"
        assert json.loads(body)["text"].endswith("test")
        assert "secret" not in capsys.readouterr().err


def test_insecure_url(monkeypatch):
    monkeypatch.setenv("CITYFLOW_ALERT_URL", "http://example.invalid")
    with patch("cityflow.alerts.http.client.HTTPSConnection") as factory:
        assert not alert("test")
        factory.assert_not_called()
