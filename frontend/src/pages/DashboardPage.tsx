import {
  Search,
  FileText,
  Sparkles,
  Video,
  Upload,
  Activity,
  CheckCircle2,
  XCircle,
  Clock,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Progress } from "../components/ui/progress";
import {
  useResearchResults,
  useLatestPlan,
  useLatestScript,
  useProductionJobs,
  useProductionPackages,
  useUploadJobs,
} from "../hooks/useApi";

const stageCards = [
  { label: "Research", icon: Search, color: "text-accent", path: "/research" },
  {
    label: "Planning",
    icon: FileText,
    color: "text-success",
    path: "/planning",
  },
  { label: "Script", icon: Sparkles, color: "text-warning", path: "/script" },
  { label: "Production", icon: Video, color: "text-danger", path: "/production" },
  { label: "Upload", icon: Upload, color: "text-accent", path: "/upload" },
];

export function DashboardPage() {
  const { data: results } = useResearchResults();
  const { data: plan } = useLatestPlan();
  const { data: script } = useLatestScript();
  const { data: jobs } = useProductionJobs();
  const { data: packages } = useProductionPackages();
  const { data: uploads } = useUploadJobs();

  const activeJobs =
    jobs?.filter((j) => j.status === "queued" || j.status === "running")
      .length ?? 0;
  const completedJobs =
    jobs?.filter((j) => j.status === "completed").length ?? 0;
  const failedJobs =
    jobs?.filter((j) => j.status === "failed").length ?? 0;

  const lastUpload = uploads?.find((u) => u.status === "completed");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-sm text-muted mt-1">
          Overview of your YouTube AI Agent pipeline
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <Card className="text-center">
          <Activity className="w-5 h-5 text-accent mx-auto mb-1" />
          <div className="text-2xl font-bold text-white">{activeJobs}</div>
          <div className="text-[11px] text-muted">Active Jobs</div>
        </Card>
        <Card className="text-center">
          <CheckCircle2 className="w-5 h-5 text-success mx-auto mb-1" />
          <div className="text-2xl font-bold text-white">{completedJobs}</div>
          <div className="text-[11px] text-muted">Completed</div>
        </Card>
        <Card className="text-center">
          <XCircle className="w-5 h-5 text-danger mx-auto mb-1" />
          <div className="text-2xl font-bold text-white">{failedJobs}</div>
          <div className="text-[11px] text-muted">Failed</div>
        </Card>
        <Card className="text-center">
          <Clock className="w-5 h-5 text-warning mx-auto mb-1" />
          <div className="text-2xl font-bold text-white">
            {jobs?.length ?? 0}
          </div>
          <div className="text-[11px] text-muted">Queue</div>
        </Card>
        <Card className="text-center">
          <Sparkles className="w-5 h-5 text-accent mx-auto mb-1" />
          <div className="text-sm font-bold text-white truncate">
            {script?.provider ?? "—"}
          </div>
          <div className="text-[11px] text-muted">Provider</div>
        </Card>
        <Card className="text-center">
          <Video className="w-5 h-5 text-accent mx-auto mb-1" />
          <div className="text-sm font-bold text-white truncate">
            {packages?.[0]?.renderer ?? "—"}
          </div>
          <div className="text-[11px] text-muted">Renderer</div>
        </Card>
      </div>

      {/* Stage cards */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        {stageCards.map((s) => (
          <Card key={s.label} className="text-center">
            <s.icon className={`w-6 h-6 ${s.color} mx-auto mb-2`} />
            <div className="text-sm font-semibold text-white">{s.label}</div>
          </Card>
        ))}
      </div>

      {/* Status details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>Latest Script</CardTitle>
          </CardHeader>
          <CardContent>
            {script ? (
              <div className="space-y-2 text-sm">
                <p className="text-white font-medium truncate">
                  {script.title}
                </p>
                <p className="text-muted">
                  {script.scenes.length} scenes ·{" "}
                  {script.keywords.length} keywords
                </p>
                <div className="flex gap-2 flex-wrap">
                  <Badge variant="info">{script.provider ?? "—"}</Badge>
                  <Badge>{script.model ?? "—"}</Badge>
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted">No script generated yet</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Content Plan</CardTitle>
          </CardHeader>
          <CardContent>
            {plan ? (
              <div className="space-y-2 text-sm">
                <p className="text-white font-medium truncate">{plan.topic}</p>
                <div className="flex items-center gap-2">
                  <span className="text-muted">Priority:</span>
                  <Progress value={plan.priority} className="flex-1" />
                </div>
                <p className="text-muted">
                  {plan.video_type} · {plan.estimated_duration}s ·{" "}
                  {plan.audience}
                </p>
              </div>
            ) : (
              <p className="text-sm text-muted">No plan yet</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Latest Upload</CardTitle>
          </CardHeader>
          <CardContent>
            {lastUpload ? (
              <div className="space-y-2 text-sm">
                <p className="text-white font-medium truncate">
                  {lastUpload.metadata.title}
                </p>
                <div className="flex items-center gap-2">
                  <Badge variant="success">Completed</Badge>
                  {lastUpload.result?.url && (
                    <a
                      href={lastUpload.result.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent hover:underline text-xs"
                    >
                      View on YouTube
                    </a>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted">No uploads yet</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Research results preview */}
      {results && results.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Research Results ({results.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {results.slice(0, 6).map((r, i) => (
                <div
                  key={r.id ?? i}
                  className="flex items-center justify-between p-3 rounded-lg bg-white/5"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-white truncate">{r.title}</p>
                    <p className="text-xs text-muted">{r.source}</p>
                  </div>
                  <Badge
                    variant={
                      r.trend_score >= 80
                        ? "success"
                        : r.trend_score >= 50
                        ? "warning"
                        : "default"
                    }
                  >
                    {r.trend_score}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
