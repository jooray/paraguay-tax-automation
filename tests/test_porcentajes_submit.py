"""Porcentajes must actually submit the request, not only save a draft."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from contextlib import contextmanager
from unittest.mock import patch

from forms.base import FormHandler
from forms.porcentajes import PorcentajesHandler


@contextmanager
def _no_wait(*args, **kwargs):
    yield


REDIRECT_HTML = (
    '<html><body>Enviar Solicitud'
    '<div data-ng-controller="DocumentoArchivosController as vm" '
    "data-ng-init=\"vm.init('998877,PORCENTAJES_ACTIVIDAD', true)\"></div>"
    '</body></html>'
)

RECOVER = {
    'generales': {
        'operacionesFechaInicio': '01/01/2020',
        'operacionesMesCierreHistorico': 12,
        'nombreCompleto': 'TEST',
        'generalesNombreCompleto': 'TEST',
        'edicionPorcentajes': 'N',
    }
}


class TestPorcentajesSubmit(unittest.TestCase):
    def _handler(self, http):
        config = SimpleNamespace(
            is_verbose=False,
            is_debug=False,
            mockup_mode=False,
            message_prefix='',
        )
        notifier = MagicMock()
        return PorcentajesHandler(
            http_client=http,
            config=config,
            notifier=notifier,
            profile={'rucActivo': '1234567', 'dvActivo': '1', 'nombre': 'TEST'},
            menu=[],
        )

    def test_document_id_strips_comma_suffix_like_bash(self):
        ng_init = "vm.init('998877,PORCENTAJES_ACTIVIDAD', true)"
        self.assertEqual(FormHandler.parse_document_id(ng_init), '998877')

    def test_marks_percentages_as_edited_and_sends_document_id_only(self):
        posted = []

        http = SimpleNamespace(
            URL_BASE='https://marangatu.set.gov.py/eset',
            URL_HOST='https://marangatu.set.gov.py',
            get=MagicMock(side_effect=[
                '<html>Porcentajes de Ingreso por Actividades Económicas</html>',
                json.dumps(RECOVER),
                REDIRECT_HTML,
                '<html>ok</html>',
            ]),
            post_json=MagicMock(side_effect=lambda url, data: posted.append((url, data)) or (
                json.dumps({'exito': True, 'url': 'ru/documento/archivos'})
                if 'guardar' in url else
                json.dumps({'url': 'ru/documento/archivos/finalizado'})
            )),
        )

        with patch('forms.porcentajes.AnimatedWaitContext', _no_wait), \
                patch('forms.porcentajes.paraguay_previous_year', return_value='2025'):
            result = self._handler(http).process('/eset/actualizacion/porcentajes')
        self.assertTrue(result)

        save_payload = next(data for url, data in posted if 'guardar' in url)
        self.assertEqual(save_payload['captura']['edicionPorcentajes'], 'S')
        self.assertEqual(save_payload['captura']['generalesPorcentajesActividadesAnho'], '2025')
        self.assertEqual(save_payload['captura']['porcentajeActividad.1'], 'C4_96099')

        accept_payload = next(data for url, data in posted if 'aceptarDocumento' in url)
        self.assertEqual(accept_payload['id'], '998877')

    def test_accept_html_is_failure(self):
        http = SimpleNamespace(
            URL_BASE='https://marangatu.set.gov.py/eset',
            URL_HOST='https://marangatu.set.gov.py',
            get=MagicMock(side_effect=[
                '<html>Porcentajes de Ingreso por Actividades Económicas</html>',
                json.dumps(RECOVER),
                REDIRECT_HTML,
            ]),
            post_json=MagicMock(side_effect=lambda url, data: (
                json.dumps({'exito': True, 'url': 'ru/documento/archivos'})
                if 'guardar' in url else
                '<html>login</html>'
            )),
        )

        with patch('forms.porcentajes.AnimatedWaitContext', _no_wait):
            self.assertFalse(self._handler(http).process('/eset/actualizacion/porcentajes'))


if __name__ == '__main__':
    unittest.main()
