import { useState } from "react";
import {
  useUploadJobs,
  useUploadRecords,
  useEnqueueUpload,
  useRunUploadJob,
} from "../hooks/useApi";
import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Progress } from "../components/ui/progress";
import { Upload, RefreshCw, ExternalLink } from "lucide-react";

export function UploadPage() {
  const { data: jobs, isLoading, refetch } = useUploadJobs();
  const { data: records } = useUploadRecords();
  const enqueue = useEnqueueUpload();
  const runJob = useRunUploadJob();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [tags, setTags] = useState("");
  const [privacy, setPrivacy] = useState("unlisted");

  const handleEnqueue = () => {
    const tagsArray = tags
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    enqueue.mutate({
      metadata: {
        title,
        description,
        tags: tagsArray,
        privacy_status: privacy,
        notify_subscribers: true,
        made_for_kids: false,
      },
    });
    setTitle("");
    setDescription("");
    setTags("");
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Upload</h1>
          <p className="text-sm text-muted mt-1">
            YouTube upload queue and management
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => refetch()}
          disabled={isLoading}
        >
          <RefreshCw
            className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`}
          />
          Refresh
        </Button>
      </div>

      {/* Enqueue form */}
      <Card>
        <CardHeader>
          <CardTitle>Enqueue New Upload</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-muted mb-1">Title</label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Video title"
                className="w-full px-3 py-2 rounded-lg bg-white/5 border border-glass-border text-sm text-white placeholder:text-muted focus:outline-none focus:border-accent transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-muted mb-1">Privacy</label>
              <select
                value={privacy}
                onChange={(e) => setPrivacy(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-white/5 border border-glass-border text-sm text-white focus:outline-none focus:border-accent transition-colors"
              >
                <option value="private">Private</option>
                <option value="unlisted">Unlisted</option>
                <option value="public">Public</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs text-muted mb-1">
                Description
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Video description"
                rows={3}
                className="w-full px-3 py-2 rounded-lg bg-white/5 border border-glass-border text-sm text-white placeholder:text-muted focus:outline-none focus:border-accent transition-colors resize-none"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs text-muted mb-1">
                Tags (comma-separated)
              </label>
              <input
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="AI, technology, tutorial"
                className="w-full px-3 py-2 rounded-lg bg-white/5 border border-glass-border text-sm text-white placeholder:text-muted focus:outline-none focus:border-accent transition-colors"
              />
            </div>
          </div>
          <Button
            className="mt-4"
            size="sm"
            onClick={handleEnqueue}
            disabled={enqueue.isPending || !title}
          >
            <Upload className="w-3.5 h-3.5" />
            Enqueue Upload
          </Button>
        </CardContent>
      </Card>

      {/* Upload jobs */}
      {jobs && jobs.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Upload Queue ({jobs.length})</CardTitle>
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
                      Progress
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Created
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
                      <td className="py-3 px-2 font-mono text-xs text-white">
                        {job.id.slice(0, 8)}
                      </td>
                      <td className="py-3 px-2">
                        <Badge
                          variant={
                            job.status === "completed"
                              ? "success"
                              : job.status === "failed"
                              ? "danger"
                              : job.status === "uploading"
                              ? "info"
                              : "warning"
                          }
                        >
                          {job.status}
                        </Badge>
                      </td>
                      <td className="py-3 px-2">
                        <div className="flex items-center gap-2 max-w-[150px]">
                          <Progress value={job.progress} label={false} />
                        </div>
                      </td>
                      <td className="py-3 px-2 text-muted text-xs">
                        {new Date(job.created_at).toLocaleString()}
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
                        {job.status === "completed" && job.result && (
                          <a
                            href={job.result.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs text-accent hover:underline"
                          >
                            <ExternalLink className="w-3 h-3" />
                            View
                          </a>
                        )}
                        {job.status === "failed" && job.error && (
                          <p className="text-xs text-danger">{job.error}</p>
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

      {/* Upload history */}
      {records && records.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Upload History ({records.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-glass-border">
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Video ID
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      URL
                    </th>
                    <th className="text-left py-3 px-2 text-muted font-medium">
                      Created
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((rec) => (
                    <tr
                      key={rec.id}
                      className="border-b border-glass-border/50 hover:bg-glass-hover transition-colors"
                    >
                      <td className="py-3 px-2 font-mono text-xs text-white">
                        {rec.video_id ?? "—"}
                      </td>
                      <td className="py-3 px-2">
                        {rec.url && (
                          <a
                            href={rec.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs text-accent hover:underline"
                          >
                            {rec.url}
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </td>
                      <td className="py-3 px-2 text-muted text-xs">
                        {new Date(rec.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {!isLoading && (!jobs || jobs.length === 0) && (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-sm text-muted">
              No uploads yet. Enqueue a video to get started.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
