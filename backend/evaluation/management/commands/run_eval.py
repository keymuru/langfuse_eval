"""
Django management command for running evaluations.
Designed for CI/CD integration with pass/fail exit codes.

Usage:
    python manage.py run_eval --dataset <name> --agent <agent_id> --model <model>
    python manage.py run_eval --dataset <name> --agent <agent_id> --baseline <run_id> --threshold 0.05
"""

import json
import sys
from django.core.management.base import BaseCommand, CommandError
from evaluation.models import EvalDataset, EvalRun
from evaluation.engine import execute_eval_run
from evaluation.comparison import detect_regressions


class Command(BaseCommand):
    help = "Run evaluations on a dataset. Exits with code 1 if regression is detected."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", required=True, help="Dataset name or ID")
        parser.add_argument("--agent", default="general_chat", help="Agent ID to use")
        parser.add_argument("--provider", default="openai", help="LLM provider")
        parser.add_argument("--model", default="gpt-4o", help="Model name")
        parser.add_argument("--temperature", type=float, default=0.7, help="Temperature")
        parser.add_argument("--prompt-version", default="", help="Prompt version label")
        parser.add_argument("--run-name", default="ci-eval", help="Name for this eval run")
        parser.add_argument("--baseline", default="", help="Baseline run ID for regression check")
        parser.add_argument("--threshold", type=float, default=0.05, help="Regression threshold")
        parser.add_argument("--evaluators", nargs="*", help="Evaluator names to use")
        parser.add_argument("--output-format", choices=["json", "text"], default="text", help="Output format")

    def handle(self, *args, **options):
        # Find dataset
        dataset_name = options["dataset"]
        try:
            dataset = EvalDataset.objects.get(name=dataset_name)
        except EvalDataset.DoesNotExist:
            try:
                dataset = EvalDataset.objects.get(id=dataset_name)
            except (EvalDataset.DoesNotExist, ValueError):
                raise CommandError(f"Dataset '{dataset_name}' not found")

        if dataset.items.count() == 0:
            raise CommandError(f"Dataset '{dataset_name}' has no items")

        # Create eval run
        run = EvalRun.objects.create(
            name=options["run_name"],
            dataset=dataset,
            agent_id=options["agent"],
            provider=options["provider"],
            model=options["model"],
            temperature=options["temperature"],
            prompt_version=options["prompt_version"],
        )

        self.stdout.write(f"Starting eval run: {run.name}")
        self.stdout.write(f"  Dataset: {dataset.name} ({dataset.items.count()} items)")
        self.stdout.write(f"  Agent: {run.agent_id}")
        self.stdout.write(f"  Model: {run.provider}/{run.model}")
        self.stdout.write("")

        # Execute
        execute_eval_run(run, evaluator_names=options.get("evaluators"))

        # Output results
        run.refresh_from_db()

        if options["output_format"] == "json":
            result = {
                "run_id": str(run.id),
                "run_name": run.name,
                "status": run.status,
                "total_items": run.total_items,
                "completed_items": run.completed_items,
                "avg_score": run.avg_score,
                "avg_latency_ms": run.avg_latency_ms,
                "total_cost": run.total_cost,
            }
            self.stdout.write(json.dumps(result, indent=2))
        else:
            self.stdout.write(self.style.SUCCESS(f"\n{'='*50}"))
            self.stdout.write(self.style.SUCCESS(f"  EVAL RUN COMPLETE: {run.name}"))
            self.stdout.write(self.style.SUCCESS(f"{'='*50}"))
            self.stdout.write(f"  Status: {run.status}")
            self.stdout.write(f"  Items: {run.completed_items}/{run.total_items}")
            self.stdout.write(f"  Avg Score: {run.avg_score:.4f}" if run.avg_score else "  Avg Score: N/A")
            self.stdout.write(f"  Avg Latency: {run.avg_latency_ms:.1f}ms" if run.avg_latency_ms else "  Avg Latency: N/A")
            self.stdout.write(f"  Total Cost: ${run.total_cost:.6f}")
            self.stdout.write("")

        # Regression check
        if options["baseline"]:
            self.stdout.write("Running regression check...")
            result = detect_regressions(
                baseline_run_id=options["baseline"],
                candidate_run_id=str(run.id),
                threshold=options["threshold"],
            )

            if result.get("has_regression"):
                self.stdout.write(self.style.ERROR("\n⚠️  REGRESSION DETECTED"))
                for reg in result["regressions"]:
                    self.stdout.write(
                        self.style.ERROR(
                            f"  {reg['metric']}: {reg['baseline']:.4f} → {reg['candidate']:.4f} "
                            f"(Δ{reg['delta']:+.4f})"
                        )
                    )
                sys.exit(1)
            else:
                self.stdout.write(self.style.SUCCESS("\n✅ No regressions detected — PASS"))

        self.stdout.write(self.style.SUCCESS(f"\nRun ID: {run.id}"))
