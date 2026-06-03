import csv
import io
import json
import logging
import threading

from django.http import JsonResponse
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import EvalDataset, EvalDatasetItem, EvalRun, EvalRunItem
from .serializers import (
    EvalDatasetSerializer,
    EvalDatasetItemSerializer,
    EvalRunSerializer,
    EvalRunItemSerializer,
)
from .engine import execute_eval_run, run_langfuse_experiment, run_sdk_experiment
from .comparison import compare_runs, detect_regressions
from .rerun import rerun_traces

logger = logging.getLogger(__name__)


class EvalDatasetViewSet(viewsets.ModelViewSet):
    queryset = EvalDataset.objects.all()
    serializer_class = EvalDatasetSerializer

    @action(detail=True, methods=["get", "post"])
    def items(self, request, pk=None):
        dataset = self.get_object()
        if request.method == "GET":
            items = dataset.items.all()
            return Response(EvalDatasetItemSerializer(items, many=True).data)
        elif request.method == "POST":
            serializer = EvalDatasetItemSerializer(data={**request.data, "dataset_id": str(dataset.id)})
            if serializer.is_valid():
                serializer.save(dataset=dataset)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request, pk=None):
        """Upload CSV/JSON file to populate dataset items."""
        dataset = self.get_object()
        file = request.FILES.get("file")
        if not file:
            return Response({"error": "No file provided"}, status=status.HTTP_400_BAD_REQUEST)

        filename = file.name.lower()
        items_created = 0

        try:
            if filename.endswith(".csv"):
                content = file.read().decode("utf-8")
                reader = csv.DictReader(io.StringIO(content))
                for row in reader:
                    EvalDatasetItem.objects.create(
                        dataset=dataset,
                        input=row.get("input", ""),
                        expected_output=row.get("expected_output", ""),
                        metadata=json.loads(row.get("metadata", "{}")),
                        tags=json.loads(row.get("tags", "[]")),
                    )
                    items_created += 1

            elif filename.endswith(".json"):
                data = json.loads(file.read().decode("utf-8"))
                items_list = data if isinstance(data, list) else data.get("items", [])
                for item in items_list:
                    EvalDatasetItem.objects.create(
                        dataset=dataset,
                        input=item.get("input", ""),
                        expected_output=item.get("expected_output", ""),
                        metadata=item.get("metadata", {}),
                        tags=item.get("tags", []),
                    )
                    items_created += 1
            else:
                return Response({"error": "Unsupported file format. Use CSV or JSON."}, status=400)

        except Exception as e:
            return Response({"error": f"Failed to parse file: {str(e)}"}, status=400)

        return Response({"items_created": items_created, "total_items": dataset.items.count()})

    @action(detail=True, methods=["post"])
    def sync_to_langfuse(self, request, pk=None):
        """Sync dataset to Langfuse for centralized management."""
        from tracing.langfuse_client import get_langfuse

        dataset = self.get_object()
        langfuse = get_langfuse()
        if not langfuse:
            return Response({"error": "Langfuse not configured"}, status=400)

        try:
            lf_dataset = langfuse.create_dataset(name=dataset.name, description=dataset.description)
            dataset.langfuse_dataset_id = lf_dataset.id
            dataset.save()

            for item in dataset.items.all():
                langfuse.create_dataset_item(
                    dataset_name=dataset.name,
                    input=item.input,
                    expected_output=item.expected_output or None,
                    metadata=item.metadata,
                )

            langfuse.flush()
            return Response({
                "langfuse_dataset_id": lf_dataset.id,
                "items_synced": dataset.items.count(),
            })
        except Exception as e:
            return Response({"error": str(e)}, status=500)


class EvalRunViewSet(viewsets.ModelViewSet):
    queryset = EvalRun.objects.all()
    serializer_class = EvalRunSerializer

    def create(self, request, *args, **kwargs):
        """Create and launch an eval run."""
        data = request.data
        model_config = data.get("model_config", {})

        try:
            dataset = EvalDataset.objects.get(id=data["dataset_id"])
        except EvalDataset.DoesNotExist:
            return Response({"error": "Dataset not found"}, status=404)

        run = EvalRun.objects.create(
            name=data.get("name", "Eval Run"),
            dataset=dataset,
            agent_id=data.get("agent_id", "general_chat"),
            provider=model_config.get("provider", "openai"),
            model=model_config.get("model", "gpt-4o"),
            temperature=model_config.get("temperature", 0.7),
            prompt_version=data.get("prompt_version", ""),
            code_version=data.get("code_version", ""),
        )

        # Run evaluation in background thread
        thread = threading.Thread(target=execute_eval_run, args=(run,), daemon=True)
        thread.start()

        return Response(EvalRunSerializer(run).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def items(self, request, pk=None):
        run = self.get_object()
        items = run.items.all()
        return Response(EvalRunItemSerializer(items, many=True).data)


@api_view(["POST"])
def compare_eval_runs(request):
    """Compare multiple eval runs side-by-side."""
    run_ids = request.data.get("run_ids", [])
    if len(run_ids) < 2:
        return Response({"error": "Need at least 2 run IDs"}, status=400)

    result = compare_runs(run_ids)
    return Response(result)


@api_view(["POST"])
def rerun_eval_traces(request):
    """Re-run existing Langfuse traces with new config."""
    data = request.data
    trace_ids = data.get("trace_ids", [])
    agent_id = data.get("agent_id", "general_chat")
    model_config = data.get("model_config", {})
    prompt_version = data.get("prompt_version", "")
    run_name = data.get("run_name", "re-run")

    if not trace_ids:
        return Response({"error": "trace_ids required"}, status=400)

    try:
        run = rerun_traces(
            trace_ids=trace_ids,
            agent_id=agent_id,
            provider=model_config.get("provider", "openai"),
            model=model_config.get("model", "gpt-4o"),
            temperature=model_config.get("temperature", 0.7),
            prompt_version=prompt_version,
            run_name=run_name,
        )
        return Response(EvalRunSerializer(run).data, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=500)


@api_view(["POST"])
def regression_check(request):
    """Check for regressions between a baseline and candidate run."""
    baseline_id = request.data.get("baseline_run_id")
    candidate_id = request.data.get("candidate_run_id")
    threshold = float(request.data.get("threshold", 0.05))

    if not baseline_id or not candidate_id:
        return Response({"error": "baseline_run_id and candidate_run_id required"}, status=400)

    result = detect_regressions(baseline_id, candidate_id, threshold)
    return Response(result)


@api_view(["POST"])
def run_experiment_from_langfuse(request):
    """
    Run experiment using the Langfuse SDK experiment runner.

    Request body:
    {
        "dataset_name": "my-dataset",
        "run_name": "experiment-v1",      # optional — SDK auto-generates if omitted
        "agent_id": "general_chat",
        "model": "gpt-4.1",
        "evaluators": ["contains", "length"]  # optional
    }
    """
    data = request.data
    dataset_name = data.get("dataset_name")
    run_name = data.get("run_name")
    agent_id = data.get("agent_id", "general_chat")
    model = data.get("model", "gpt-4.1")
    evaluator_names = data.get("evaluators")

    if not dataset_name:
        return Response({"error": "dataset_name required"}, status=400)

    def run_in_background():
        try:
            run_sdk_experiment(
                dataset_name=dataset_name,
                run_name=run_name,
                agent_id=agent_id,
                model=model,
                evaluator_names=evaluator_names,
            )
        except Exception as e:
            logger.exception("Langfuse SDK experiment failed: %s", e)

    thread = threading.Thread(target=run_in_background, daemon=True)
    thread.start()

    return Response({
        "status": "started",
        "dataset_name": dataset_name,
        "run_name": run_name,
        "message": "Experiment running via SDK. Check Langfuse Datasets → Runs for results.",
    }, status=status.HTTP_202_ACCEPTED)


@api_view(["POST"])
def langfuse_webhook_experiment(request):
    """
    Webhook endpoint for Langfuse UI "Custom Experiment" trigger.

    Configure this URL in Langfuse:
      Datasets → your dataset → Start Experiment → ⚡ Custom Experiment
      URL: http://<your-backend>:8000/api/eval/webhook/experiment/

    Langfuse sends:
    {
        "projectId": "...",
        "datasetId": "...",
        "datasetName": "...",
        "payload": "{\"agent_id\": \"general_chat\", \"model\": \"gpt-4.1\"}"
    }

    The payload field is the custom config JSON string you set in the Langfuse UI.
    """
    data = request.data
    dataset_name = data.get("datasetName")
    dataset_id = data.get("datasetId")
    project_id = data.get("projectId")

    if not dataset_name:
        return Response({"error": "datasetName required"}, status=400)

    # Parse the custom config payload
    payload = data.get("payload", "{}")
    if isinstance(payload, str):
        try:
            config = json.loads(payload) if payload else {}
        except json.JSONDecodeError:
            config = {}
    else:
        config = payload if isinstance(payload, dict) else {}

    agent_id = config.get("agent_id", "general_chat")
    model = config.get("model", "gpt-4.1")
    run_name = config.get("run_name")
    evaluator_names = config.get("evaluators")

    logger.info(
        "Langfuse UI webhook trigger: dataset=%s, agent=%s, model=%s, project=%s",
        dataset_name, agent_id, model, project_id,
    )

    def run_in_background():
        try:
            run_sdk_experiment(
                dataset_name=dataset_name,
                run_name=run_name,
                agent_id=agent_id,
                model=model,
                evaluator_names=evaluator_names,
            )
        except Exception as e:
            logger.exception(
                "Langfuse webhook experiment failed (dataset=%s): %s",
                dataset_name, e,
            )

    thread = threading.Thread(target=run_in_background, daemon=True)
    thread.start()

    return Response({
        "status": "started",
        "dataset_name": dataset_name,
        "dataset_id": dataset_id,
        "agent_id": agent_id,
        "model": model,
    }, status=status.HTTP_200_OK)
