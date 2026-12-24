"""Regression tests for profile-form JSON posts and Paraguay dates."""

import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from http_client import HTTPClient
from utils import paraguay_today, paraguay_year, paraguay_previous_year


class _FakeResponse:
    status = 200

    def read(self):
        return b'{"exito":true}'

    def geturl(self):
        return 'https://example.com/eset/actualizacion/guardar?'

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _client(tmp_path: Path, **kwargs) -> HTTPClient:
    cookies = tmp_path / 'cookies.txt'
    agents = tmp_path / 'user-agents.txt'
    agents.write_text('Mozilla/5.0 test\n')
    return HTTPClient(
        cookies_file=cookies,
        user_agents_file=agents,
        verify_ssl=False,
        **kwargs,
    )


class TestHttpJsonAndDates(unittest.TestCase):
    def test_post_json_prefers_json_accept_and_compact_body(self):
        """guardar returns HTML if Accept is text/html; bash wget uses */* and compact JSON."""
        captured = {}

        def fake_open(req, timeout=None):
            captured['accept'] = req.get_header('Accept')
            captured['content_type'] = req.get_header('Content-type')
            captured['body'] = req.data
            return _FakeResponse()

        tmp = Path(self._tmp)
        client = _client(tmp)
        client.opener.open = fake_open
        client.post_json('https://example.com/eset/actualizacion/guardar?', {'ruc': '1', 'n': 12})

        self.assertIn('application/json', captured['accept'])
        self.assertNotIn('text/html', captured['accept'])
        self.assertEqual(captured['content_type'], 'application/json')
        self.assertEqual(captured['body'], b'{"ruc":"1","n":12}')

    def test_paraguay_today_follows_asuncion_not_utc_plus_two(self):
        """Fecha de Cambio cannot be later than Marangatu system date (Paraguay)."""
        utc_morning_next_day = datetime(2026, 8, 26, 1, 0, 0, tzinfo=timezone.utc)

        class _Frozen(datetime):
            @classmethod
            def now(cls, tz=None):
                if tz is None:
                    return utc_morning_next_day.replace(tzinfo=None)
                return utc_morning_next_day.astimezone(tz)

        with patch('utils.datetime', _Frozen):
            self.assertEqual(paraguay_today(), '25/08/2026')
            self.assertEqual(paraguay_year(), '2026')
            self.assertEqual(paraguay_previous_year(), '2025')

    def setUp(self):
        self._tmp = self._testMethodName + '_tmp'
        Path(self._tmp).mkdir(exist_ok=True)
        (Path(self._tmp) / 'user-agents.txt').write_text('Mozilla/5.0 test\n')

    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
