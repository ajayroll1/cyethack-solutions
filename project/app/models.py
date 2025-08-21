from django.db import models


class Process(models.Model):
	process_name = models.CharField(max_length=255)
	p_id = models.IntegerField(db_column='pid')
	cpu_usage = models.FloatField(help_text='CPU usage percentage')
	memory_usage = models.FloatField(help_text='Memory usage in MB')
	parent_pid = models.IntegerField(null=True, blank=True)
	timestamp = models.DateTimeField()
	hostname = models.CharField(max_length=255)

	class Meta:
		indexes = [
			models.Index(fields=['hostname', 'timestamp']),
			models.Index(fields=['p_id']),
		]
		ordering = ['hostname', '-timestamp', 'p_id']

	def __str__(self) -> str:
		return f"{self.hostname}:{self.p_id} {self.process_name}"
