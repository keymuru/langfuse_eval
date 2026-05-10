import uuid
from django.db import models


class EvalDataset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    langfuse_dataset_id = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name

    @property
    def item_count(self):
        return self.items.count()


class EvalDatasetItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(EvalDataset, on_delete=models.CASCADE, related_name="items")
    input = models.TextField()
    expected_output = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    source_trace_id = models.CharField(max_length=255, blank=True, default="")
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.input[:50]}"


class EvalRun(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    dataset = models.ForeignKey(EvalDataset, on_delete=models.CASCADE, related_name="runs")
    agent_id = models.CharField(max_length=100)
    provider = models.CharField(max_length=50, default="openai")
    model = models.CharField(max_length=100, default="gpt-4o")
    temperature = models.FloatField(default=0.7)
    prompt_version = models.CharField(max_length=100, blank=True, default="")
    code_version = models.CharField(max_length=100, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    total_items = models.IntegerField(default=0)
    completed_items = models.IntegerField(default=0)
    avg_score = models.FloatField(null=True, blank=True)
    avg_latency_ms = models.FloatField(null=True, blank=True)
    total_cost = models.FloatField(default=0)
    langfuse_experiment_id = models.CharField(max_length=255, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.status})"


class EvalRunItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(EvalRun, on_delete=models.CASCADE, related_name="items")
    dataset_item = models.ForeignKey(EvalDatasetItem, on_delete=models.CASCADE)
    input = models.TextField()
    expected_output = models.TextField(blank=True, default="")
    actual_output = models.TextField(blank=True, default="")
    trace_id = models.CharField(max_length=255, blank=True, default="")
    scores = models.JSONField(default=dict, blank=True)
    latency_ms = models.FloatField(default=0)
    cost = models.FloatField(default=0)
    tokens_used = models.IntegerField(default=0)
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Run item: {self.input[:30]}"
