import {
  useProductionJobs,
  useProductionPackages,
  useEnqueueJob,
  useRunProductionJob,
} from "../hooks/useApi";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import {
  Play,
  RotateCw,
  Video,
  Image,
  FileAudio,
  Subtitles,
} from "lucide-react";

const kindIcons: Record<string, typeof Video> = {
  video: Video,
  thumbnail: Image,
  audio: FileAudio,
  subtitle: Subtitles,
};

export function ProductionPage() {
  const {
    data: jobs,
    isLoading,
    refetch,
  } = useProductionJobs();
  const { data: packages } = useProductionPackages();
  const enqueue = useEnqueueJob();
  const runJob = useRunProductionJob();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Production</h1>
          <p className="text-sm text-muted mt-1">
            Video rendering timeline and artifacts
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => refetch()}
            disabled={isLoading}
          >
            <RotateCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Button
            size="sm"
            onClick={() => enqueue.mutate(undefined)}
            disabled={enqueue.isPending}
          >
            <Play className="w-3.5 h-3.5" />
            Enqueue
          </Button>
        </div>
      </div>

      {jobs && jobs.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Job Queue ({jobs.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-glass-border">
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Job
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Status
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Stage
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Progress
                    </th>
                    <th className="text-right py-3 px-2 text-muted font-medium">
                      Render
                    </th>
                    <th className="text-right py-3 px-2 text-muted font-medium">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.map((job) => (
                    <tr
                      key={job.id}
                      className="border-b border-glass-border/50 hover:bg-glass-hover transition-colors"
                    >
                      <td className="py-3 px-2 text-white font-mono text-xs">
                        {job.id.slice(0, 8)}
                      </td>
                      <td className="py-3 px-2">
                        <Badge
                          variant={
                            job.status === "completed"
                              ? "success"
                              : job.status === "failed"
                              ? "danger"
                              : job.status === "running"
                              ? "info"
                              : "warning"
                          }
                        >
                          {job.status}
                        </Badge>
                      </td>
                      <td className="py-3 px-2 text-muted">{job.stage}</td>
                      <td className="py-3 px-2">
                        <div className="flex items-center gap-2">
                          <div className="flex-1 h-1.5 rounded-full bg-white/10 overflow-hidden max-w-[120px]">
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${job.progress}%`,
                                background:
                                  "linear-gradient(90deg, #818cf8, #6366f1)",
                              }}
                            />
                          </div>
                          <span className="text-xs text-muted min-w-[2ch]">
                            {Math.round(job.progress)}%
                          </span>
                        </div>
                      </td>
                      <td className="py-3 px-2 text-right text-muted text-xs">
                        {job.render_time_ms ? `${job.render_time_ms}ms` : "—"}
                      </td>
                      <td className="py-3 px-2 text-right">
                        {job.status === "queued" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => runJob.mutate(job.id)}
                            disabled={runJob.isPending}
                          >
                            Run
                          </Button>
                        )}
                        {job.error && (
                          <p className="text-xs text-danger mt-1">
                            {job.error}
                          </p>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {packages && packages.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-lg font-semibold text-white">
            Packages ({packages.length})
          </h2>
          {packages.map((pkg) => (
            <Card key={pkg.id}>
              <CardHeader>
                <CardTitle>{pkg.title}</CardTitle>
                <Badge variant="info">{pkg.renderer}</Badge>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted mb-3">
                  Duration: {pkg.duration_seconds}s
                </p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {pkg.artifacts.map((a, i) => {
                    const Icon = kindIcons[a.kind] ?? Video;
                    return (
                      <div
                        key={i}
                        className="p-3 rounded-lg bg-white/5 border border-glass-border"
                      >
                        <Icon className="w-5 h-5 text-accent mb-1" />
                        <p className="text-xs text-white font-medium capitalize">
                          {a.kind}
                        </p>
                        <p className="text-[10px] text-muted truncate">
                          {a.path}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {!isLoading && (!jobs || jobs.length === 0) && (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-sm text-muted">
              No production jobs yet. Enqueue a job to get started.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
