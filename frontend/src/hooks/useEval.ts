import { useState, useCallback } from "react";
import type {
  EvalDataset,
  EvalRun,
  EvalRunItem,
  EvalComparison,
  EvalComparisonSummary,
} from "../types/eval";
import {
  getDatasets,
  getEvalRuns,
  getEvalRunItems,
  compareRuns,
  createEvalRun,
  rerunTraces,
} from "../services/api";
import type { ModelConfig } from "../types/chat";

export function useEval() {
  const [datasets, setDatasets] = useState<EvalDataset[]>([]);
  const [runs, setRuns] = useState<EvalRun[]>([]);
  const [selectedRunItems, setSelectedRunItems] = useState<EvalRunItem[]>([]);
  const [comparison, setComparison] = useState<{
    items: EvalComparison[];
    summary: EvalComparisonSummary[];
  } | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchDatasets = useCallback(async () => {
    setLoading(true);
    try {
      setDatasets(await getDatasets());
    } catch {
      setDatasets([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchRuns = useCallback(async () => {
    setLoading(true);
    try {
      setRuns(await getEvalRuns());
    } catch {
      setRuns([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchRunItems = useCallback(async (runId: string) => {
    setLoading(true);
    try {
      setSelectedRunItems(await getEvalRunItems(runId));
    } catch {
      setSelectedRunItems([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const doCompare = useCallback(async (runIds: string[]) => {
    setLoading(true);
    try {
      setComparison(await compareRuns(runIds));
    } catch {
      setComparison(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const launchRun = useCallback(
    async (data: {
      name: string;
      dataset_id: string;
      agent_id: string;
      model_config: ModelConfig;
      prompt_version?: string;
    }) => {
      const run = await createEvalRun(data);
      setRuns((prev) => [run, ...prev]);
      return run;
    },
    []
  );

  const doRerun = useCallback(
    async (data: Parameters<typeof rerunTraces>[0]) => {
      const run = await rerunTraces(data);
      setRuns((prev) => [run, ...prev]);
      return run;
    },
    []
  );

  return {
    datasets,
    runs,
    selectedRunItems,
    comparison,
    loading,
    fetchDatasets,
    fetchRuns,
    fetchRunItems,
    doCompare,
    launchRun,
    doRerun,
  };
}
