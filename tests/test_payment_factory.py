from django.test import SimpleTestCase, override_settings

from pagos.infra.factory import PaymentGatewayFactory
from pagos.infra.mock_pasarela import MockPasarelaPago
from pagos.infra.real_pasarela import RealPasarelaPago


class PaymentGatewayFactoryTests(SimpleTestCase):
    @override_settings(PAYMENT_BACKEND="MOCK")
    def test_crea_pasarela_mock(self):
        pasarela = PaymentGatewayFactory.crear()

        self.assertIsInstance(pasarela, MockPasarelaPago)
        transaccion_id = pasarela.autorizar(123.0, "reserva:1:NO_SHOW")
        self.assertTrue(transaccion_id.startswith("mock-"))

    @override_settings(PAYMENT_BACKEND="REAL")
    def test_crea_pasarela_real(self):
        pasarela = PaymentGatewayFactory.crear()

        self.assertIsInstance(pasarela, RealPasarelaPago)
        transaccion_id = pasarela.autorizar(123.0, "reserva:1:NO_SHOW")
        self.assertTrue(transaccion_id.startswith("real-"))
