export interface ResearchResult {
  id?: string;
  title: string;
  source: string;
  category: string;
  trend_score: number;
  competition: string;
  published_at?: string;
  url?: string;
  summary?: string;
}

export interface ContentPlan {
  id?: string;
  topic: string;
  priority: number;
  reason: string;
  video_type: string;
  estimated_duration: number;
  audience: string;
  recommended_upload_time: string;
  source?: string;
  url?: string;
  created_at?: string;
}

export interface ScriptScene {
  scene: number;
  duration: number;
  voiceover: string;
  visual_prompt: string;
  caption: string;
}

export interface ScriptDocument {
  id: string;
  title: string;
  hook: string;
  intro: string;
  body: string;
  cta: string;
  voice_style: string;
  estimated_duration: number;
  scenes: ScriptScene[];
  keywords: string[];
  hashtags: string[];
  provider?: string;
  model?: string;
  created_at?: string;
}

export interface Artifact {
  kind: string;
  path: string;
  url: string;
  content_type: string;
}

export interface VideoJob {
  id: string;
  script_id: string;
  status: string;
  stage: string;
  current_scene: number;
  progress: number;
  worker_id: string | null;
  attempts: number;
  render_time_ms: number | null;
  config: Record<string, unknown>;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface VideoPackage {
  id: string;
  job_id: string;
  script_id: string;
  renderer: string;
  title: string;
  duration_seconds: number;
  artifacts: Artifact[];
  created_at: string;
}

export interface UploadMetadata {
  title: string;
  description: string;
  tags: string[];
  privacy_status: string;
  category_id: string;
  playlist_id?: string;
  notify_subscribers: boolean;
  made_for_kids: boolean;
}

export interface UploadResult {
  platform: string;
  video_id: string;
  url: string;
  uploaded_at: string;
  raw_response: Record<string, unknown>;
}

export interface UploadJob {
  id: string;
  package_id: string;
  status: string;
  provider: string;
  metadata: UploadMetadata;
  result?: UploadResult | null;
  error: string | null;
  progress: number;
  attempts: number;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface UploadRecord {
  id: string;
  job_id: string;
  package_id: string;
  provider: string;
  status: string;
  video_id: string | null;
  url: string | null;
  metadata: UploadMetadata;
  error: string | null;
  duration_seconds: number | null;
  created_at: string;
}
