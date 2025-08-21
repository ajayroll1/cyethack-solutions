from django.contrib import admin
from .models import Process


@admin.register(Process)
class ProcessAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'hostname', 'timestamp', 'process_name', 'p_id', 'cpu_usage', 'memory_usage', 'parent_pid'
    )
    list_filter = ('hostname', 'timestamp')
    search_fields = ('process_name', 'hostname')
