from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]
    operations = [
        migrations.AlterModelOptions(name='membership', options={}),
        migrations.RemoveIndex(model_name='membership', name='core_member_company_7a'),
        migrations.AddIndex(model_name='membership', index=models.Index(fields=['company', 'is_active'], name='core_member_company_active_idx')),
    ]
