import secrets

from django.db import migrations, models

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def backfill_references(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    used = set()
    for order in Order.objects.all():
        while True:
            ref = "GH-" + "".join(secrets.choice(ALPHABET) for _ in range(8))
            if ref not in used:
                used.add(ref)
                break
        order.reference = ref
        order.save(update_fields=["reference"])


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0004_alter_order_status_alter_orderitem_product"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="reference",
            field=models.CharField(blank=True, editable=False, max_length=12, null=True),
        ),
        migrations.RunPython(backfill_references, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order",
            name="reference",
            field=models.CharField(blank=True, editable=False, max_length=12, unique=True),
        ),
    ]
