from rest_framework import serializers
from .models import EvalDataset, EvalDatasetItem, EvalRun, EvalRunItem


class EvalDatasetItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvalDatasetItem
        fields = [
            "id", "dataset_id", "input", "expected_output",
            "metadata", "source_trace_id", "tags", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class EvalDatasetSerializer(serializers.ModelSerializer):
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = EvalDataset
        fields = [
            "id", "name", "description", "item_count",
            "langfuse_dataset_id", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EvalRunItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvalRunItem
        fields = [
            "id", "run_id", "dataset_item_id", "input", "expected_output",
            "actual_output", "trace_id", "scores", "latency_ms",
            "cost", "tokens_used", "error", "created_at",
        ]


class EvalRunSerializer(serializers.ModelSerializer):
    dataset_name = serializers.CharField(source="dataset.name", read_only=True)
    model_config = serializers.SerializerMethodField()

    class Meta:
        model = EvalRun
        fields = [
            "id", "name", "dataset_id", "dataset_name", "agent_id",
            "model_config", "prompt_version", "code_version", "status",
            "total_items", "completed_items", "avg_score", "avg_latency_ms",
            "total_cost", "langfuse_experiment_id", "metadata",
            "created_at", "completed_at",
        ]
        read_only_fields = ["id", "created_at", "completed_at"]

    def get_model_config(self, obj):
        return {
            "provider": obj.provider,
            "model": obj.model,
            "temperature": obj.temperature,
        }
