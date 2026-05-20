from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("operacion", "0003_estacion_coordenadas"),
    ]

    operations = [
        migrations.AddField(
            model_name="estacion",
            name="origen",
            field=models.CharField(
                choices=[("cargaya", "CargaYA"), ("open_charge_map", "Open Charge Map")],
                db_index=True,
                default="cargaya",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="estacion",
            name="externo_id",
            field=models.CharField(blank=True, max_length=64, null=True, unique=True),
        ),
    ]
