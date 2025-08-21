from rest_framework import serializers
from .models import Process


class ProcessSerializer(serializers.ModelSerializer):
    pid = serializers.IntegerField(source='p_id')

    class Meta:
        model = Process
        fields = [
            'id',
            'process_name',
            'pid',
            'cpu_usage',
            'memory_usage',
            'parent_pid',
            'timestamp',
            'hostname',
        ]

