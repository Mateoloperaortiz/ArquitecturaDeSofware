"""Comando para procesar reservas no-show."""

from django.core.management.base import BaseCommand

from api.dependencies import get_reserva_service


class Command(BaseCommand):
    help = "Procesa reservas confirmadas vencidas y aplica penalidad por no-show"

    def handle(self, *args, **options):
        service = get_reserva_service()
        procesadas = service.marcar_no_show_vencidas()
        self.stdout.write(self.style.SUCCESS(f"Reservas no-show procesadas: {procesadas}"))
