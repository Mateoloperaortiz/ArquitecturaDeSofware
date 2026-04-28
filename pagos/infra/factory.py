"""Factory de pasarela segun configuracion de entorno."""

from django.conf import settings
from django.utils.translation import gettext as _

from pagos.infra.mock_pasarela import MockPasarelaPago
from pagos.infra.pasarela import PasarelaPago
from pagos.infra.real_pasarela import RealPasarelaPago
from shared.domain.exceptions import ValidationError


class PaymentGatewayFactory:
    @staticmethod
    def crear() -> PasarelaPago:
        backend = settings.PAYMENT_BACKEND
        if backend == "MOCK":
            return MockPasarelaPago()
        if backend == "REAL":
            return RealPasarelaPago()
        raise ValidationError(_("PAYMENT_BACKEND no soportado: %(backend)s") % {"backend": backend})
