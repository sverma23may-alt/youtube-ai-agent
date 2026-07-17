import { useResearchResults, useRunResearch } from "../hooks/useApi";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { RotateCw, Play } from "lucide-react";

export function ResearchPage() {
  const { data, isLoading, refetch } = useResearchResults();
  const run = useRunResearch();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Research</h1>
          <p className="text-sm text-muted mt-1">
            Trending topics and research results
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
            onClick={() => run.mutate()}
            disabled={run.isPending}
          >
            <Play className="w-3.5 h-3.5" />
            Run Research
          </Button>
        </div>
      </div>

      {run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <RotateCw className="w-8 h-8 text-accent animate-spin mx-auto mb-3" />
            <p className="text-sm text-muted">Running research pipeline...</p>
          </CardContent>
        </Card>
      )}

      {run.isError && (
        <Card className="border-danger/30">
          <CardContent>
            <p className="text-sm text-danger">
              Error: {(run.error as Error)?.message ?? "Unknown error"}
            </p>
          </CardContent>
        </Card>
      )}

      {data && data.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Results ({data.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-glass-border">
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Title
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Source
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Category
                    </th>
                    <th className="text-right py-3 px-2 text-muted font-medium">
                      Trend
                    </th>
                    <th className="text-right py-3 px-2 text-muted font-medium">
                      Competition
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {data.map((r, i) => (
                    <tr
                      key={r.id ?? i}
                      className="border-b border-glass-border/50 hover:bg-glass-hover transition-colors"
                    >
                      <td className="py-3 px-2 text-white max-w-[300px] truncate">
                        {r.title}
                      </td>
                      <td className="py-3 px-2 text-muted">{r.source}</td>
                      <td className="py-3 px-2">
                        <Badge>{r.category}</Badge>
                      </td>
                      <td className="py-3 px-2 text-right">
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
                      </td>
                      <td className="py-3 px-2 text-right text-muted">
                        {r.competition}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {!isLoading && (!data || data.length === 0) && !run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-sm text-muted">
              No research results yet. Click "Run Research" to start.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
