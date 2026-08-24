"""Income percentages by activity update handler."""

import json

from forms.base import FormHandler
from utils import AnimatedWaitContext, paraguay_today, paraguay_previous_year


class PorcentajesHandler(FormHandler):
    """Handler for income percentages (porcentajes_actividades) updates."""

    METHOD_VERIFICATION = 'actualizacion/verificar'
    METHOD_RECOVER = 'actualizacion/recuperar'
    METHOD_SAVE = 'actualizacion/guardar?'
    METHOD_ACCEPT_DOCUMENT = 'ru/documento/archivos/aceptarDocumento'

    def process(self, period_or_link: str) -> bool:
        """
        Process income percentages update.

        Args:
            period_or_link: The URL link to the update form

        Returns:
            True if successful, False otherwise
        """
        link = period_or_link
        with AnimatedWaitContext('Retrieving taxpayer data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            taxpayer_page = self.http.get(f'{self.url_host}{link}')

        if not self.contains_text(taxpayer_page, 'Porcentajes de Ingreso por Actividades Económicas'):
            self.send_message('Error', 'No profile available')
            return False

        # Recover existing data
        recover_data = {'ruc': self.cedula, 'categoria': 'PORCENTAJES_ACTIVIDAD'}
        token_recover = self.encrypt_token(recover_data)

        with AnimatedWaitContext('Retrieving form data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            recover_response = self.http.get(f'{self.url_base}/{self.METHOD_RECOVER}?t3={token_recover}')

        try:
            recover = json.loads(recover_response)
        except json.JSONDecodeError as e:
            self.debug_error_detail('Invalid JSON when recovering percentage data', e, recover_response)
            self.send_message('Error', 'Invalid response when recovering data')
            return False

        # Extract general data
        general = recover.get('generales', {})

        current_date = paraguay_today()
        # DNIT asks for income split in the previous calendar year.
        year = paraguay_previous_year()

        # Build data dictionary
        captura = {
            'formaJuridica': 'FISICO',
            'ruc': self.cedula,
            'categoria': 'PORCENTAJES_ACTIVIDAD',
            'generalesFechaSolicitud': current_date,
            'generalesTipoInscripcion': 'SOLICITADA',
            'operacionesFechaInicio': general.get('operacionesFechaInicio', ''),
            'operacionesMesCierreHistorico': general.get('operacionesMesCierreHistorico'),
            'nombreCompleto': general.get('nombreCompleto', ''),
            'generalesNombreCompleto': general.get('generalesNombreCompleto', ''),
            # Registro sets edicionDomicilio='S' so the change is applied.
            # Recovered edicionPorcentajes is often 'N', which saves a no-op.
            'edicionPorcentajes': 'S',
            'generalesPorcentajesActividadesAnho': year,
            'generalesPorcentajesActividadesAnho_': year,
            # Empty phone fields
            'domicilioTelefono01': '',
            'domicilioTelefono02': '',
            'domicilioCelular01': '',
            'domicilioCelular02': '',
            # Default activity percentage - this should ideally come from the recovered data
            # but the Bash version has it hardcoded
            'porcentajeActividadNombre.1': '96099 - OTRAS ACTIVIDADES DE SERVICIOS PERSONALES N.C.P.',
            'porcentajeActividad.1': 'C4_96099',
            'porcentajeActividadValor.1': 100,
        }

        save_data = {
            'ruc': self.cedula,
            'categoria': 'PORCENTAJES_ACTIVIDAD',
            'captura': captura
        }

        # Note: The Bash version has a commented-out verification step
        # Uncomment and implement if needed:
        # print('Verifying data...')
        # self.http.random_sleep()
        # verify_response = self.http.post_json(f'{self.url_base}/{self.METHOD_VERIFICATION}', save_data)
        # if verify_response.strip() != '[]':
        #     self.notifier.send('Error', verify_response)
        #     return False

        # Save data
        with AnimatedWaitContext('Saving percentage data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            save_response = self.http.post_json(f'{self.url_base}/{self.METHOD_SAVE}', save_data)

        try:
            save_result = json.loads(save_response)
        except json.JSONDecodeError as e:
            self.debug_error_detail('Invalid JSON when saving percentage data', e, save_response)
            self.send_message('Error', 'Invalid response when saving data')
            return False

        if save_result.get('exito') is False:
            error = ''
            try:
                errors = save_result.get('operacion', {}).get('errores', [])
                if errors:
                    error = errors[0].get('descripcion', '')
            except (KeyError, IndexError, TypeError):
                pass
            self.send_message('Error', error or 'Unknown error saving data')
            return False

        # Follow redirect to document
        redirect_url = save_result.get('url', '')
        with AnimatedWaitContext('Redirecting to document', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            redirect_page = self.http.get(f'{self.url_base}/{redirect_url}')

        if not self.contains_text(redirect_page, 'Enviar Solicitud'):
            self.send_message('Error', "Can't update percentages")
            return False

        # Extract document ID from ng-init
        ng_init = self.extract_div_ng_init(redirect_page, 'DocumentoArchivosController')
        if not ng_init:
            self.send_message('Error', 'Could not find document controller')
            return False

        document_id = self.parse_document_id(ng_init)
        if not document_id:
            self.send_message('Error', 'Could not parse document ID')
            return False

        # Accept document
        accept_data = {'id': document_id}
        with AnimatedWaitContext('Confirming document', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            accept_response = self.http.post_json(
                f'{self.url_base}/{self.METHOD_ACCEPT_DOCUMENT}',
                accept_data
            )

        try:
            accept_result = json.loads(accept_response)
        except json.JSONDecodeError:
            self.send_message('Error', 'Invalid response when confirming document')
            return False

        final_url = accept_result.get('url', '')
        if not final_url:
            self.send_message('Error', 'Document confirmation did not return a redirect')
            return False

        with AnimatedWaitContext('Finalizing document', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            self.http.get(f'{self.url_base}/{final_url}')

        self.send_message('Success!', 'Info on the percentage of income from economic activity updated successfully!')
        return True
