import { useLatestScript, useRunScript } from "../hooks/useApi";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Play, RotateCw, FileText } from "lucide-react";

export function ScriptPage() {
  const { data: script, isLoading, refetch } = useLatestScript();
  const run = useRunScript();

  const wordCount = (text: string) =>
    (text ?? "").split(/\s+/).filter(Boolean).length;

  const totalWords = script
    ? wordCount(script.hook) +
      wordCount(script.intro) +
      wordCount(script.body) +
      wordCount(script.cta)
    : 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Script</h1>
          <p className="text-sm text-muted mt-1">
            Generated script editor and scene viewer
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
            Generate Script
          </Button>
        </div>
      </div>

      {run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <RotateCw className="w-8 h-8 text-accent animate-spin mx-auto mb-3" />
            <p className="text-sm text-muted">Generating script with Gemini...</p>
          </CardContent>
        </Card>
      )}

      {script && (
        <>
          {/* Provider info + stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card className="text-center">
              <FileText className="w-5 h-5 text-accent mx-auto mb-1" />
              <div className="text-lg font-bold text-white">{totalWords}</div>
              <div className="text-[11px] text-muted">Word Count</div>
            </Card>
            <Card className="text-center">
              <Badge variant="info" className="mx-auto mb-1 text-xs">
                {script.provider ?? "—"}
              </Badge>
              <div className="text-[11px] text-muted mt-1">Provider</div>
            </Card>
            <Card className="text-center">
              <div className="text-sm font-bold text-white truncate px-1">
                {script.model ?? "—"}
              </div>
              <div className="text-[11px] text-muted">Model</div>
            </Card>
            <Card className="text-center">
              <div className="text-lg font-bold text-white">
                {script.scenes.length}
              </div>
              <div className="text-[11px] text-muted">Scenes</div>
            </Card>
          </div>

          {/* Script content */}
          <Card>
            <CardHeader>
              <CardTitle>{script.title}</CardTitle>
              <Badge>{script.voice_style}</Badge>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-xs text-muted uppercase tracking-wider mb-1">
                  Hook
                </p>
                <p className="text-sm text-white bg-white/5 rounded-lg p-3">
                  {script.hook || "—"}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted uppercase tracking-wider mb-1">
                  Intro
                </p>
                <p className="text-sm text-white bg-white/5 rounded-lg p-3">
                  {script.intro || "—"}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted uppercase tracking-wider mb-1">
                  Body
                </p>
                <p className="text-sm text-white bg-white/5 rounded-lg p-3 whitespace-pre-wrap">
                  {script.body || "—"}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted uppercase tracking-wider mb-1">
                  Call to Action
                </p>
                <p className="text-sm text-white bg-white/5 rounded-lg p-3">
                  {script.cta || "—"}
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Scene viewer */}
          <Card>
            <CardHeader>
              <CardTitle>Scenes ({script.scenes.length})</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {script.scenes.map((scene) => (
                  <div
                    key={scene.scene}
                    className="p-4 rounded-lg bg-white/5 border border-glass-border"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <Badge>Scene {scene.scene}</Badge>
                      <span className="text-xs text-muted">
                        {scene.duration}s
                      </span>
                    </div>
                    <p className="text-sm text-white mb-1">{scene.voiceover}</p>
                    {scene.visual_prompt && (
                      <p className="text-xs text-muted">
                        Visual: {scene.visual_prompt}
                      </p>
                    )}
                    {scene.caption && (
                      <p className="text-xs text-muted">
                        Caption: {scene.caption}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Keywords & hashtags */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>Keywords</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {script.keywords.length > 0
                    ? script.keywords.map((k) => (
                        <Badge key={k}>{k}</Badge>
                      ))
                    : <span className="text-sm text-muted">None</span>}
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Hashtags</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {script.hashtags.length > 0
                    ? script.hashtags.map((h) => (
                        <Badge key={h} variant="info">
                          {h}
                        </Badge>
                      ))
                    : <span className="text-sm text-muted">None</span>}
                </div>
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {!isLoading && !script && !run.isPending && (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-sm text-muted">
              No script generated yet. Click "Generate Script" to start.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
