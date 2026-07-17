import { useAllPlans, useRunPlanning } from "../hooks/useApi";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Progress } from "../components/ui/progress";
import { Play, RotateCw } from "lucide-react";

export function PlanningPage() {
  const { data: plans, isLoading, refetch } = useAllPlans();
  const run = useRunPlanning();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Planning</h1>
          <p className="text-sm text-muted mt-1">
            Content plans and priority scores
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
            Run Planning
          </Button>
        </div>
      </div>

      {run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <RotateCw className="w-8 h-8 text-accent animate-spin mx-auto mb-3" />
            <p className="text-sm text-muted">
              Running research + planning pipeline...
            </p>
          </CardContent>
        </Card>
      )}

      {plans && plans.length > 0 && (
        <div className="space-y-4">
          {plans.map((plan) => (
            <Card key={plan.id}>
              <CardHeader>
                <CardTitle className="text-white">{plan.topic}</CardTitle>
                <Badge
                  variant={
                    plan.priority >= 80
                      ? "success"
                      : plan.priority >= 50
                      ? "warning"
                      : "default"
                  }
                >
                  Priority {plan.priority}
                </Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <span className="text-muted">Type</span>
                    <p className="text-white font-medium">{plan.video_type}</p>
                  </div>
                  <div>
                    <span className="text-muted">Duration</span>
                    <p className="text-white font-medium">
                      {plan.estimated_duration}s
                    </p>
                  </div>
                  <div>
                    <span className="text-muted">Audience</span>
                    <p className="text-white font-medium truncate">
                      {plan.audience}
                    </p>
                  </div>
                  <div>
                    <span className="text-muted">Upload Time</span>
                    <p className="text-white font-medium">
                      {plan.recommended_upload_time}
                    </p>
                  </div>
                </div>
                <div className="mt-3">
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-muted">Priority</span>
                    <Progress value={plan.priority} className="flex-1" />
                  </div>
                </div>
                <p className="text-xs text-muted mt-3">{plan.reason}</p>
                {plan.source && (
                  <p className="text-xs text-muted mt-1">Source: {plan.source}</p>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {!isLoading && (!plans || plans.length === 0) && !run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-sm text-muted">
              No content plans yet. Click "Run Planning" to start.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
