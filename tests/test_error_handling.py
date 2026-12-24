"""Tests that failures are reported and reflected in the exit code."""

import socket
import urllib.error

import pytest

import file_taxes
from http_client import HTTPClient

NO_PROFILE_CHANGES = {'informacionControlesPerfil': '{"debeActualizar": false}'}


@pytest.fixture
def run_main(monkeypatch, capsys, test_config):
    """Run main() in mockup mode with some responses replaced."""
    load_mockup_file = HTTPClient._load_mockup_file

    def run(responses):
        def load(self, url):
            for part, response in responses.items():
                if part in url:
                    if isinstance(response, Exception):
                        raise response
                    return response
            return load_mockup_file(self, url)

        monkeypatch.setattr(HTTPClient, '_load_mockup_file', load)
        monkeypatch.setattr(file_taxes, 'parse_args', lambda: None)
        monkeypatch.setattr(file_taxes, 'load_config', lambda args: test_config)
        return file_taxes.main(), capsys.readouterr().out

    return run


def test_success_returns_zero(run_main):
    code, _ = run_main({})
    assert code == 0


def test_rejected_form_returns_nonzero(run_main):
    code, output = run_main({**NO_PROFILE_CHANGES, '/presentar': '{"exito": false}'})
    assert code == 1
    assert 'Receipts for period' in output  # The other form is still processed


def test_invalid_pending_forms_is_an_error(run_main):
    code, output = run_main({**NO_PROFILE_CHANGES, 'vencimientos': '<html>error</html>'})
    assert code == 1
    assert 'Could not parse pending forms' in output
    assert 'No pending actions' not in output


def test_invalid_profile_info_is_an_error(run_main):
    code, output = run_main({'informacionControlesPerfil': '<html>error</html>'})
    assert code == 1
    assert 'Could not parse profile info changes' in output


@pytest.mark.parametrize('error', [urllib.error.URLError('down'), socket.timeout('timed out')])
def test_network_error_is_reported(run_main, error):
    code, output = run_main({**NO_PROFILE_CHANGES, 'vencimientos': error})
    assert code == 1
    assert 'Request failed' in output


@pytest.mark.parametrize('response', ['<html>error</html>', '{}'])
def test_unconfirmed_registro_is_not_a_success(run_main, response):
    code, output = run_main({'aceptarDocumento': response})
    assert code == 1
    assert 'Tax payer info updated successfully' not in output


def test_unresponsive_server_times_out(monkeypatch, tmp_path):
    monkeypatch.setattr(HTTPClient, 'TIMEOUT', 0.2, raising=False)
    with socket.socket() as server:
        server.bind(('127.0.0.1', 0))
        server.listen()
        client = HTTPClient(tmp_path / 'cookies.txt', tmp_path / 'agents.txt')
        with pytest.raises(OSError):
            client.get(f'http://127.0.0.1:{server.getsockname()[1]}/')
