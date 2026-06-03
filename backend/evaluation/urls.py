from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r"datasets", views.EvalDatasetViewSet)
router.register(r"runs", views.EvalRunViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("compare/", views.compare_eval_runs, name="compare-runs"),
    path("rerun/", views.rerun_eval_traces, name="rerun-traces"),
    path("regression/", views.regression_check, name="regression-check"),
    path("experiment/", views.run_experiment_from_langfuse, name="run-experiment"),
    path("webhook/experiment/", views.langfuse_webhook_experiment, name="langfuse-webhook-experiment"),
]
