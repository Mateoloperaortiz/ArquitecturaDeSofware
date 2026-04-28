from django.test import RequestFactory, TestCase

from shared.views import home

class HomeViewTests(TestCase):
    def test_home_renderiza_panel(self):
        request = RequestFactory().get("/")
        request.LANGUAGE_CODE = "es-co"
        response = home(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn("CargaYA", response.content.decode("utf-8"))
        self.assertIn("app-config", response.content.decode("utf-8"))
