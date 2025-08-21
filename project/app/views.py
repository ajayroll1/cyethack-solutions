from django.shortcuts import render
from django.db import transaction
from django.utils.dateparse import parse_datetime
from django.utils.timezone import make_aware
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Process
from .serializers import ProcessSerializer
from .permissions import HasAgentApiKey


def dashboard(request):
    return render(request, 'index.html')


class ProcessDataView(APIView):
    """GET: Return latest processes (optionally filtered by hostname).
    POST: Ingest processes from agent (API key required).
    """

    def get_permissions(self):
        # Only require API key for POST (agent ingestion). Public GET for frontend.
        if getattr(self.request, 'method', '') == 'POST':
            return [HasAgentApiKey()]
        return []

    def get(self, request):
        hostname = request.query_params.get('hostname')
        limit = request.query_params.get('limit')
        try:
            limit = int(limit) if limit else None
        except ValueError:
            limit = None

        # For each hostname, pick the latest timestamp
        qs = Process.objects.all()
        if hostname:
            qs = qs.filter(hostname=hostname)
        latest_ts = qs.order_by('-timestamp').values('hostname', 'timestamp').first()
        if not latest_ts:
            return Response({'hostname': hostname, 'timestamp': None, 'processes': []})
        selected_hostname = latest_ts['hostname']
        selected_timestamp = latest_ts['timestamp']
        data_qs = Process.objects.filter(hostname=selected_hostname, timestamp=selected_timestamp).order_by('p_id')
        if limit:
            data_qs = data_qs[:limit]
        serializer = ProcessSerializer(data_qs, many=True)
        return Response({
            'hostname': selected_hostname,
            'timestamp': selected_timestamp,
            'processes': serializer.data,
        })

    def post(self, request):
        payload = request.data

        # Accept either { processes: [...] , hostname, timestamp } or a list of process items
        processes = None
        default_hostname = payload.get('hostname') if isinstance(payload, dict) else None
        default_timestamp = payload.get('timestamp') if isinstance(payload, dict) else None

        if isinstance(payload, dict) and isinstance(payload.get('processes'), list):
            processes = payload['processes']
        elif isinstance(payload, list):
            processes = payload
        else:
            return Response({'detail': 'Invalid payload format'}, status=status.HTTP_400_BAD_REQUEST)

        records = []
        for item in processes:
            try:
                process_name = item.get('process_name') or item.get('name')
                pid = item.get('pid')
                cpu_usage = float(item.get('cpu_usage', 0.0))
                memory_usage = float(item.get('memory_usage', 0.0))
                parent_pid = item.get('parent_pid')
                hostname = item.get('hostname', default_hostname)
                ts_raw = item.get('timestamp', default_timestamp)

                if not hostname or ts_raw is None:
                    return Response({'detail': 'hostname and timestamp are required'}, status=status.HTTP_400_BAD_REQUEST)

                ts_parsed = parse_datetime(ts_raw) if isinstance(ts_raw, str) else ts_raw
                if ts_parsed and ts_parsed.tzinfo is None:
                    ts_parsed = make_aware(ts_parsed)

                records.append(Process(
                    process_name=process_name or 'unknown',
                    p_id=int(pid),
                    cpu_usage=cpu_usage,
                    memory_usage=memory_usage,
                    parent_pid=int(parent_pid) if parent_pid is not None else None,
                    timestamp=ts_parsed,
                    hostname=str(hostname),
                ))
            except Exception as exc:
                return Response({'detail': f'Invalid item: {exc}'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            Process.objects.bulk_create(records, ignore_conflicts=True)

        return Response({'inserted': len(records)}, status=status.HTTP_201_CREATED)
