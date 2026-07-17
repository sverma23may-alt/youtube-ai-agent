import { useState, useMemo } from "react";
import {
  useProductionJobs,
  useUploadJobs,
  useResearchResults,
  useAllPlans,
} from "../hooks/useApi";
import { Card, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Search, Clock } from "lucide-react";
import { Progress } from "../components/ui/progress";

type Tab = "all" | "production" | "upload" | "research" | "planning";

export function HistoryPage() {
  const [tab, setTab] = useState<Tab>("all");
  const [search, setSearch] = useState("");

  const { data: jobs } = useProductionJobs();
  const { data: uploads } = useUploadJobs();
  const { data: results } = useResearchResults();
  const { data: plans } = useAllPlans();

  const tabs: { key: Tab; label: string }[] = [
    { key: "all", label: "All" },
    { key: "research", label: "Research" },
    { key: "planning", label: "Planning" },
    { key: "production", label: "Production" },
    { key: "upload", label: "Upload" },
  ];

  const filteredSearch = <T extends { id?: string }>(
    items: T[] | undefined,
    fields: (keyof T)[]
  ): T[] => {
    if (!items) return [];
    if (!search) return items;
    const q = search.toLowerCase();
    return items.filter((item) =>
      fields.some((f) => {
        const val = item[f];
        return typeof val === "string" && val.toLowerCase().includes(q);
      })
    );
  };

  const shownJobs = useMemo(
    () =>
      tab === "all" || tab === "production"
        ? filteredSearch(jobs, ["id", "status", "stage"])
        : [],
    [tab, jobs, search]
  );
  const shownUploads = useMemo(
    () =>
      tab === "all" || tab === "upload"
        ? filteredSearch(uploads, ["id", "status"])
        : [],
    [tab, uploads, search]
  );
  const shownResults = useMemo(
    () =>
      tab === "all" || tab === "research"
        ? filteredSearch(results, ["title", "source", "category"])
        : [],
    [tab, results, search]
  );
  const shownPlans = useMemo(
    () =>
      tab === "all" || tab === "planning"
        ? filteredSearch(plans, ["topic", "audience", "source"])
        : [],
    [tab, plans, search]
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">History</h1>
        <p className="text-sm text-muted mt-1">
          Search and filter all past pipeline activity
        </p>
      </div>

      {/* Search + tabs */}
      <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search across all items..."
            className="w-full pl-10 pr-4 py-2 rounded-lg bg-white/5 border border-glass-border text-sm text-white placeholder:text-muted focus:outline-none focus:border-accent transition-colors"
          />
        </div>
        <div className="flex gap-1 bg-white/5 rounded-lg p-1">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                tab === t.key
                  ? "bg-accent text-white"
                  : "text-muted hover:text-white"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Research */}
      {shownResults.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-accent" />
            Research Results ({shownResults.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {shownResults.map((r, i) => (
              <div
                key={r.id ?? i}
                className="p-3 rounded-lg bg-white/5 border border-glass-border"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm text-white truncate">{r.title}</p>
                    <p className="text-xs text-muted">
                      {r.source} · {r.category}
                    </p>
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
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Planning */}
      {shownPlans.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-success" />
            Content Plans ({shownPlans.length})
          </h2>
          <div className="space-y-3">
            {shownPlans.map((p) => (
              <div
                key={p.id}
                className="p-4 rounded-lg bg-white/5 border border-glass-border"
              >
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm text-white font-medium truncate">
                    {p.topic}
                  </p>
                  <Badge
                    variant={
                      p.priority >= 80 ? "success" : p.priority >= 50 ? "warning" : "default"
                    }
                  >
                    {p.priority}
                  </Badge>
                </div>
                <div className="flex items-center gap-4 text-xs text-muted">
                  <span>{p.video_type}</span>
                  <span>{p.estimated_duration}s</span>
                  <span>{p.audience}</span>
                  <span>@{p.recommended_upload_time}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Production jobs */}
      {shownJobs.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-warning" />
            Production Jobs ({shownJobs.length})
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-glass-border">
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    ID
                  </th>
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    Status
                  </th>
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    Stage
                  </th>
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    Progress
                  </th>
                  <th className="text-right py-2 px-2 text-muted font-medium">
                    Render
                  </th>
                  <th className="text-right py-2 px-2 text-muted font-medium">
                    Created
                  </th>
                </tr>
              </thead>
              <tbody>
                {shownJobs.map((job) => (
                  <tr
                    key={job.id}
                    className="border-b border-glass-border/50 hover:bg-glass-hover transition-colors"
                  >
                    <td className="py-2 px-2 font-mono text-xs text-white">
                      {job.id.slice(0, 8)}
                    </td>
                    <td className="py-2 px-2">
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
                    <td className="py-2 px-2 text-muted text-xs">{job.stage}</td>
                    <td className="py-2 px-2">
                      <Progress value={job.progress} className="max-w-[120px]" />
                    </td>
                    <td className="py-2 px-2 text-right text-muted text-xs">
                      {job.render_time_ms ? `${job.render_time_ms}ms` : "—"}
                    </td>
                    <td className="py-2 px-2 text-right text-muted text-xs">
                      {new Date(job.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Upload jobs */}
      {shownUploads.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-accent" />
            Upload Jobs ({shownUploads.length})
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-glass-border">
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    ID
                  </th>
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    Status
                  </th>
                  <th className="text-left py-2 px-2 text-muted font-medium">
                    Title
                  </th>
                  <th className="text-right py-2 px-2 text-muted font-medium">
                    Created
                  </th>
                </tr>
              </thead>
              <tbody>
                {shownUploads.map((u) => (
                  <tr
                    key={u.id}
                    className="border-b border-glass-border/50 hover:bg-glass-hover transition-colors"
                  >
                    <td className="py-2 px-2 font-mono text-xs text-white">
                      {u.id.slice(0, 8)}
                    </td>
                    <td className="py-2 px-2">
                      <Badge
                        variant={
                          u.status === "completed"
                            ? "success"
                            : u.status === "failed"
                            ? "danger"
                            : "warning"
                        }
                      >
                        {u.status}
                      </Badge>
                    </td>
                    <td className="py-2 px-2 text-white text-xs truncate max-w-[200px]">
                      {String(u.metadata.title)}
                    </td>
                    <td className="py-2 px-2 text-right text-muted text-xs">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Empty state */}
      {!shownResults.length &&
        !shownPlans.length &&
        !shownJobs.length &&
        !shownUploads.length && (
          <Card>
            <CardContent className="py-8 text-center">
              <Clock className="w-8 h-8 text-muted mx-auto mb-3" />
              <p className="text-sm text-muted">
                {search
                  ? "No results match your search."
                  : "No history yet. Run the pipeline to populate data."}
              </p>
            </CardContent>
          </Card>
        )}
    </div>
  );
}
