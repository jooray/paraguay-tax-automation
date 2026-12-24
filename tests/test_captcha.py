"""Tests for captcha handling."""

from unittest.mock import MagicMock

import file_taxes


def test_username_is_not_sent_to_captcha_solver(monkeypatch, test_config):
    solver = MagicMock()
    solver.solve_recaptcha_v2.return_value = None
    monkeypatch.setattr(file_taxes, 'get_captcha_client', lambda **kwargs: solver)
    http = MagicMock()
    http.get.return_value = '<div class="g-recaptcha" data-sitekey="key"></div>'

    file_taxes.attempt_captcha_solve(test_config, http, 'https://host/eset', 'https://host', {}, MagicMock())

    solver.solve_recaptcha_v2.assert_called_once_with(website_url='https://host/eset/login', website_key='key')
