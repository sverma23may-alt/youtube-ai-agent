import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import type {
  ResearchResult,
  ContentPlan,
  ScriptDocument,
  VideoJob,
  VideoPackage,
  UploadJob,
  UploadRecord,
} from "../types";

// --- Research ---
export function useResearchResults() {
  return useQuery({
    queryKey: ["research"],
    queryFn: () => api.get<ResearchResult[]>("/research").then((r) => r.data),
  });
}

export function useRunResearch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post("/research/run").then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["research"] }),
  });
}

// --- Planning ---
export function useLatestPlan() {
  return useQuery({
    queryKey: ["planning", "latest"],
    queryFn: () => api.get<ContentPlan | null>("/planning/latest").then((r) => r.data),
  });
}

export function useAllPlans() {
  return useQuery({
    queryKey: ["planning"],
    queryFn: () => api.get<ContentPlan[]>("/planning").then((r) => r.data),
  });
}

export function useRunPlanning() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post("/planning/run").then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["planning"] });
      qc.invalidateQueries({ queryKey: ["research"] });
    },
  });
}

// --- Script ---
export function useLatestScript() {
  return useQuery({
    queryKey: ["script", "latest"],
    queryFn: () =>
      api.get<ScriptDocument | null>("/script/latest").then((r) => r.data),
  });
}

export function useScript(id: string | undefined) {
  return useQuery({
    queryKey: ["script", id],
    queryFn: () => api.get<ScriptDocument>(`/script/${id}`).then((r) => r.data),
    enabled: !!id,
  });
}

export function useRunScript() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post("/script/run").then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["script"] }),
  });
}

// --- Production ---
export function useProductionJobs() {
  return useQuery({
    queryKey: ["production", "jobs"],
    queryFn: () => api.get<VideoJob[]>("/production/jobs").then((r) => r.data),
  });
}

export function useProductionPackages() {
  return useQuery({
    queryKey: ["production", "packages"],
    queryFn: () =>
      api.get<VideoPackage[]>("/production/packages").then((r) => r.data),
  });
}

export function useEnqueueJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (script_id?: string) =>
      api.post("/production/jobs", script_id ? { script_id } : {}).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["production"] }),
  });
}

export function useRunProductionJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobId: string) =>
      api.post(`/production/jobs/${jobId}/run`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["production"] }),
  });
}

// --- Upload ---
export function useUploadJobs() {
  return useQuery({
    queryKey: ["upload", "jobs"],
    queryFn: () => api.get<UploadJob[]>("/upload/jobs").then((r) => r.data),
  });
}

export function useUploadRecords() {
  return useQuery({
    queryKey: ["upload", "records"],
    queryFn: () =>
      api.get<UploadRecord[]>("/upload/records").then((r) => r.data),
  });
}

export function useEnqueueUpload() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api.post("/upload/youtube", payload).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["upload"] }),
  });
}

export function useRunUploadJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobId: string) =>
      api.post(`/upload/jobs/${jobId}/run`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["upload"] }),
  });
}
