import { Card, CardHeader, CardTitle, CardContent } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Key, Shield, Sparkles, Globe } from "lucide-react";

const sections = [
  {
    title: "Gemini API",
    icon: Sparkles,
    fields: [
      { label: "API Key", key: "script.gemini.api_key", value: "••••••••" },
      { label: "Model", key: "script.gemini.model", value: "gemini-2.5-flash-lite" },
    ],
  },
  {
    title: "Nemotron API",
    icon: Globe,
    fields: [
      { label: "API Key", key: "script.nemotron.api_key", value: "••••••••" },
      { label: "Endpoint", key: "script.nemotron.endpoint", value: "https://api.nemotron.example.com" },
      { label: "Model", key: "script.nemotron.model", value: "nemotron-1" },
    ],
  },
  {
    title: "YouTube Upload",
    icon: Shield,
    fields: [
      { label: "Client ID", key: "youtube.client_id", value: "••••••••" },
      { label: "Privacy Default", key: "upload.privacy", value: "unlisted" },
      { label: "Category ID", key: "youtube.category_id", value: "22 (People & Blogs)" },
    ],
  },
];

export function SettingsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-sm text-muted mt-1">
          Provider configuration and API keys
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Provider Configuration</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {sections.map((section) => (
              <div key={section.title}>
                <div className="flex items-center gap-2 mb-3">
                  <section.icon className="w-4 h-4 text-accent" />
                  <h3 className="text-sm font-semibold text-white">
                    {section.title}
                  </h3>
                </div>
                <div className="space-y-2">
                  {section.fields.map((field) => (
                    <div
                      key={field.key}
                      className="flex items-center justify-between p-3 rounded-lg bg-white/5"
                    >
                      <div>
                        <p className="text-sm text-white">{field.label}</p>
                        <p className="text-xs text-muted font-mono">
                          {field.key}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-muted font-mono">
                          {field.value}
                        </span>
                        <Badge variant="default">configured</Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Active Provider</CardTitle>
            </CardHeader>
            <CardContent className="text-center py-6">
              <Sparkles className="w-10 h-10 text-accent mx-auto mb-3" />
              <p className="text-lg font-bold text-white">Gemini</p>
              <Badge variant="info" className="mt-2">
                gemini-2.5-flash-lite
              </Badge>
              <p className="text-xs text-muted mt-4">
                Current script generation provider configured in{" "}
                <code className="text-accent">SCRIPT_PROVIDER</code>
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Future Providers</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {["OpenAI", "Claude", "HY3"].map((name) => (
                <div
                  key={name}
                  className="flex items-center justify-between p-3 rounded-lg bg-white/5"
                >
                  <div className="flex items-center gap-2">
                    <Key className="w-3.5 h-3.5 text-muted" />
                    <span className="text-sm text-white">{name}</span>
                  </div>
                  <Badge variant="default">Coming Soon</Badge>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
