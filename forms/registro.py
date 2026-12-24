"""Taxpayer registration update handler."""

import json

from forms.base import FormHandler
from utils import AnimatedWaitContext, paraguay_today


class RegistroHandler(FormHandler):
    """Handler for taxpayer registration (registro_de_contribuyentes) updates."""

    METHOD_VERIFICATION = 'actualizacion/verificar'
    METHOD_RECOVER = 'actualizacion/recuperar'
    METHOD_CHECK_STEP = 'actualizacion/verificarPaso'
    METHOD_SAVE = 'actualizacion/guardar?'
    METHOD_ACCEPT_DOCUMENT = 'ru/documento/archivos/aceptarDocumento'

    def process(self, period_or_link: str) -> bool:
        """
        Process taxpayer registration update.

        Args:
            period_or_link: The URL link to the update form

        Returns:
            True if successful, False otherwise
        """
        link = period_or_link
        with AnimatedWaitContext('Retrieving taxpayer data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            taxpayer_page = self.http.get(f'{self.url_host}{link}')

        if not self.contains_text(taxpayer_page, 'Actualización de Contribuyente'):
            self.send_message('Error', 'No profile available')
            return False

        # Recover existing data
        recover_data = {'ruc': self.cedula, 'categoria': 'EDICION'}
        token_recover = self.encrypt_token(recover_data)

        with AnimatedWaitContext('Retrieving form data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            recover_response = self.http.get(f'{self.url_base}/{self.METHOD_RECOVER}?t3={token_recover}')

        try:
            recover = json.loads(recover_response)
        except json.JSONDecodeError as e:
            self.debug_error_detail('Invalid JSON when recovering taxpayer data', e, recover_response)
            self.send_message('Error', 'Invalid response when recovering data')
            return False

        # Extract general data
        general = recover.get('generales', {})
        domicil = recover.get('domicilio', {})

        current_date = paraguay_today()

        # Build sub_data dictionary
        sub_data = {
            'formaJuridica': 'FISICO',
            'ruc': self.cedula,
            'categoria': 'EDICION',
            'generalesFormaJuridica': 'FISICO',
            'generalesFechaSolicitud': current_date,
            'generalesTipoInscripcion': 'SOLICITADA',
            'categoriaContribuyente': 'PEQUENO',
            'generalesTipoDocumento': general.get('generalesTipoDocumento', ''),
            'operacionesMesCierreVigente': general.get('operacionesMesCierreHistorico'),
            'nombreCompleto': general.get('nombreCompleto', ''),
            'generalesPaisDocumento': 'PY',
            'operacionesMesCierre': general.get('operacionesMesCierreHistorico'),
            'ley285': general.get('ley285', ''),
            'generalesPaisDocumento_': 'Paraguay',
            'generalesDv': self.dv,
            'generalesNumeroDocumento': self.cedula,
            'declaraInternet': general.get('declaraInternet', ''),
            'operacionesImportador': general.get('operacionesImportador', ''),
            'generalesNombres': general.get('generalesNombres', ''),
            'generalesCorreo01': general.get('generalesCorreo01', ''),
            'operacionesFechaInicio': general.get('operacionesFechaInicio', ''),
            'operacionesExportador': general.get('operacionesExportador', ''),
            'tipoInscripcion': 'SOLICITADA',
            'generalesApellido01': general.get('generalesApellido01', ''),
            'operacionesFuncionarios': general.get('operacionesFuncionarios'),
            'generalesEstado': general.get('generalesEstado', ''),
            'generalesRuc': self.cedula,
            'generalesRegionalTexto': general.get('generalesRegionalTexto', ''),
            'fechaInicioActividad': general.get('operacionesFechaInicio', ''),
            'generalesRegional': general.get('generalesRegional'),
            'generalesTipoDocumento_': general.get('generalesTipoDocumento', ''),
            'operacionesMesCierre_': 'DICIEMBRE',
            'generalesCiudadanoActualizado': general.get('generalesCiudadanoActualizado', ''),
            'operacionesMesCierreHistorico': general.get('operacionesMesCierreHistorico'),
            'generalesNombreCompleto': general.get('generalesNombreCompleto', ''),
            'generalesFechaNacimiento': general.get('generalesFechaNacimiento', ''),
            # Domicilio fields
            'domicilioTipoVia': domicil.get('domicilioTipoVia', ''),
            'domicilioCelular01Sufijo': domicil.get('domicilioCelular01Sufijo', ''),
            'domicilioReferencias': domicil.get('domicilioReferencias', ''),
            'domicilioCelular01Prefijo': domicil.get('domicilioCelular01Prefijo', ''),
            'domicilioCelular01': f"({domicil.get('domicilioCelular01Prefijo', '')}){domicil.get('domicilioCelular01Sufijo', '')}",
            'domicilioDistrito_': domicil.get('domicilioDistrito_', ''),
            'domicilioLatitud': domicil.get('domicilioLatitud', ''),
            'domicilioDepartamento_': domicil.get('domicilioDepartamento_', ''),
            'domicilioBarrio_': domicil.get('domicilioBarrio_', ''),
            'domicilioTipoVia_': domicil.get('domicilioTipoVia', ''),
            'domicilioNombreVia': domicil.get('domicilioNombreVia', ''),
            'domicilioTipoInmueble': domicil.get('domicilioTipoInmueble', ''),
            'domicilioNumeroPuerta': domicil.get('domicilioNumeroPuerta', ''),
            'domicilioTipoInmueble_': domicil.get('domicilioTipoInmueble', ''),
            'domicilioLongitud': domicil.get('domicilioLongitud', ''),
            'domicilioLocalidad': domicil.get('domicilioLocalidad'),
            'domicilioLocalidad_': domicil.get('domicilioDistrito_', ''),
            'domicilioDepartamento': 1,
            'domicilioBarrio': domicil.get('domicilioBarrio'),
            'domicilioDistrito': domicil.get('domicilioLocalidad'),
        }

        # Check step
        check_data = {
            'ruc': self.cedula,
            'categoria': 'EDICION',
            'paso': 'generales',
            'captura': sub_data
        }

        with AnimatedWaitContext('Checking step', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            check_response = self.http.post_json(f'{self.url_base}/{self.METHOD_CHECK_STEP}', check_data)

        if check_response.strip() != '[]':
            self.send_message('Error', check_response)
            return False

        # Add additional fields for verification
        sub_data.update({
            'domicilioTelefono02Prefijo': '',
            'domicilioCelular02Prefijo': '',
            'domicilioCelular02': '',
            'domicilioTelefono02': '',
            'domicilioCelular02Sufijo': '',
            'domicilioTelefono02Sufijo': '',
            'domicilioFechaModificacion': current_date,
            'edicionDomicilio': 'S',
            'domicilioLat': domicil.get('domicilioLatitud'),
            'domicilioLng': domicil.get('domicilioLongitud'),
        })

        verify_data = {
            'ruc': self.cedula,
            'categoria': 'EDICION',
            'captura': sub_data
        }

        with AnimatedWaitContext('Verifying data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            verify_response = self.http.post_json(f'{self.url_base}/{self.METHOD_VERIFICATION}', verify_data)

        if verify_response.strip() != '[]':
            self.send_message('Error', verify_response)
            return False

        # Save data
        with AnimatedWaitContext('Saving tax payer data', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            save_response = self.http.post_json(f'{self.url_base}/{self.METHOD_SAVE}', verify_data)

        try:
            save_result = json.loads(save_response)
        except json.JSONDecodeError as e:
            self.debug_error_detail('Invalid JSON when saving taxpayer data', e, save_response)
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

        # Follow final redirect
        final_url = accept_result.get('url', '')
        if not final_url:
            self.send_message('Error', 'Document confirmation did not return a redirect')
            return False

        with AnimatedWaitContext('Finalizing document', self.config.is_verbose, self.config.is_debug, self.config.mockup_mode):
            self.http.get(f'{self.url_base}/{final_url}')

        self.send_message('Success!', 'Tax payer info updated successfully!')
        return True
