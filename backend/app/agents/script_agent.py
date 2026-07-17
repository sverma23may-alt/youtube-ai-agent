"""Script Agent.

Responsibility: convert a ``ContentPlan`` into a complete ``ScriptDocument``.

The agent owns the *script pipeline* business logic and is deliberately free of
any AI-vendor coupling. All language-model interaction goes through an injected
``ScriptProvider``; the agent renders prompts, calls the provider, and parses
the returned text into structured fields. This keeps the provider swappable
(Nemotron today, Gemini/OpenAI/Claude/HY3 tomorrow) without touching the agent.

Pipeline stages (each a separate method, per spec):
    1. Hook Generation
    2. Story Planning
    3. CTA Generation
    4. Scene Breakdown
    5. Caption Generation
    6. Keyword Generation
    7. Hashtag Generation

The agent is pure business logic plus a provider dependency, so it is
independently unit-testable with a fake provider.
"""

from __future__ import annotations

from typing import Any

from ..models.script_document import (
    ScriptDocument,
    ScriptScene,
    VoiceStyle,
)
from ..schemas import ContentPlan
from ..providers.script_provider import ProviderUnavailable, ScriptProvider
from ..logging import ExecutionLogger


class ScriptAgent:
    """Turn a ContentPlan into a production-ready ScriptDocument."""

    def __init__(
        self,
        provider: ScriptProvider,
        config: dict[str, Any] | None = None,
        logger: ExecutionLogger | None = None,
    ) -> None:
        self._provider = provider
        self._config = config or {}
        self._logger = logger

    def generate(self, plan: ContentPlan) -> ScriptDocument:
        """Run the full script pipeline and return a ScriptDocument."""
        if self._logger is not None:
            self._logger.add_metadata("script_topic", plan.topic)
            self._logger.add_metadata("provider", self._provider.name)
            self._logger.add_metadata("model", self._provider.model)

        hook = self.generate_hook(plan)
        structure = self.plan_story(plan)
        intro = structure.get("intro", "")
        body = structure.get("body", "")
        cta = self.generate_cta(plan)
        scenes = self.generate_scenes(plan, hook, intro, body, cta)
        captions = self.generate_captions(scenes)
        keywords = self.generate_keywords(plan)
        hashtags = self.generate_hashtags(plan)
        voice_style = self._voice_style_for(plan)

        total_duration = sum(scene.duration for scene in scenes) or plan.estimated_duration

        return ScriptDocument(
            plan_id=plan.id,
            title=self._title_for(plan),
            hook=hook,
            intro=intro,
            body=body,
            cta=cta,
            voice_style=voice_style,
            estimated_duration=total_duration,
            scenes=self._apply_captions(scenes, captions),
            keywords=keywords,
            hashtags=hashtags,
            provider=self._provider.name,
            model=self._provider.model,
        )

    # --- pipeline stages -------------------------------------------------

    def generate_hook(self, plan: ContentPlan) -> str:
        """Stage 1: produce an attention-grabbing opening line."""
        prompt = self._render(
            "You write viral YouTube hooks.",
            f"Write ONE punchy hook (max 20 words) for a {plan.video_type.value} "
            f"video titled '{plan.topic}' aimed at {plan.audience}. No quotes, no emoji.",
        )
        return self._safe_text(prompt, self._default_hook(plan)).strip().strip('"')

    def plan_story(self, plan: ContentPlan) -> dict[str, str]:
        """Stage 2: outline intro + body structure."""
        prompt = self._render(
            "You are a YouTube script structuredr.",
            f"For a {plan.video_type.value} video on '{plan.topic}' ({plan.estimated_duration}s) "
            f"for {plan.audience}, return JSON with keys 'intro' and 'body'. "
            f"Keep it concise and factual.",
        )
        try:
            data = self._safe_json(prompt, {"intro": "", "body": ""})
            return {
                "intro": str(data.get("intro", "")),
                "body": str(data.get("body", "")),
            }
        except Exception:
            return {"intro": "", "body": ""}

    def generate_cta(self, plan: ContentPlan) -> str:
        """Stage 3: produce the call-to-action closing."""
        prompt = self._render(
            "You write high-converting YouTube CTAs.",
            f"Write ONE call-to-action (max 25 words) for a {plan.video_type.value} "
            f"video on '{plan.topic}'. Ask viewers to like/subscribe. No emoji.",
        )
        return self._safe_text(prompt, self._default_cta(plan)).strip().strip('"')

    def generate_scenes(
        self,
        plan: ContentPlan,
        hook: str,
        intro: str,
        body: str,
        cta: str,
    ) -> list[ScriptScene]:
        """Stage 4: break the script into timed scenes."""
        scene_count = self._scene_count_for(plan)
        per_scene = max(1, plan.estimated_duration // scene_count)
        prompt = self._render(
            "You split scripts into timed scenes.",
            f"For a {plan.video_type.value} video on '{plan.topic}' ({plan.estimated_duration}s, "
            f"{scene_count} scenes), return JSON: a list 'scenes' where each item has "
            f"'voiceover' and 'visual_prompt' (string). Keep each voiceover under 30 words.",
        )
        try:
            data = self._safe_json(prompt, {})
            raw_scenes = data.get("scenes", []) if isinstance(data, dict) else []
        except Exception:
            raw_scenes = []
        scenes = self._build_scenes(raw_scenes, scene_count, per_scene, hook, intro, body, cta)
        return scenes

    def generate_captions(self, scenes: list[ScriptScene]) -> list[str]:
        """Stage 5: generate an on-screen caption per scene."""
        captions: list[str] = []
        for scene in scenes:
            prompt = self._render(
                "You write short on-screen captions.",
                f"Write ONE short caption (max 8 words) summarizing: '{scene.voiceover}'. No emoji.",
            )
            captions.append(self._safe_text(prompt, scene.voiceover[:40]).strip().strip('"'))
        return captions

    def generate_keywords(self, plan: ContentPlan) -> list[str]:
        """Stage 6: produce SEO keywords."""
        prompt = self._render(
            "You are an SEO specialist for YouTube.",
            f"Return a JSON list of 8 SEO keywords for a video titled '{plan.topic}'. "
            f"Each keyword a short string.",
        )
        try:
            data = self._safe_json(prompt, [])
            if isinstance(data, list):
                return [str(k).strip() for k in data if str(k).strip()][:8]
        except Exception:
            pass
        return self._default_keywords(plan)

    def generate_hashtags(self, plan: ContentPlan) -> list[str]:
        """Stage 7: produce hashtags."""
        prompt = self._render(
            "You write YouTube hashtags.",
            f"Return a JSON list of 6 hashtags (include #) for '{plan.topic}'.",
        )
        try:
            data = self._safe_json(prompt, [])
            if isinstance(data, list):
                return [self._normalize_hashtag(str(h)) for h in data if str(h).strip()][:6]
        except Exception:
            pass
        return self._default_hashtags(plan)

    # --- provider helpers ------------------------------------------------

    def _render(self, role: str, instruction: str) -> str:
        return f"Role: {role}\n\nTask: {instruction}"

    def _safe_text(self, prompt: str, fallback: str) -> str:
        try:
            return self._provider.complete(prompt)
        except ProviderUnavailable as exc:
            if self._logger is not None:
                self._logger.warning(f"provider unavailable, using fallback: {exc.reason}")
            return fallback
        except Exception as exc:  # pragma: no cover - defensive
            if self._logger is not None:
                self._logger.warning(f"provider error, using fallback: {exc}")
            return fallback

    def _safe_json(self, prompt: str, fallback: Any) -> Any:
        text = self._safe_text(prompt, "")
        if not text:
            return fallback
        return self._parse_json(text, fallback)

    @staticmethod
    def _parse_json(text: str, fallback: Any) -> Any:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:]
            cleaned = cleaned.strip()
        try:
            return __import__("json").loads(cleaned)
        except Exception:
            # Try to extract the first balanced {...} or [...] block.
            for opener, closer in (("{", "}"), ("[", "]")):
                start = cleaned.find(opener)
                end = cleaned.rfind(closer)
                if start != -1 and end > start:
                    try:
                        return __import__("json").loads(cleaned[start : end + 1])
                    except Exception:
                        continue
        return fallback

    # --- assembly helpers ------------------------------------------------

    def _build_scenes(
        self,
        raw: list[Any],
        scene_count: int,
        per_scene: int,
        hook: str,
        intro: str,
        body: str,
        cta: str,
    ) -> list[ScriptScene]:
        scenes: list[ScriptScene] = []
        for index in range(scene_count):
            if index < len(raw) and isinstance(raw[index], dict):
                voiceover = str(raw[index].get("voiceover", ""))
                visual = str(raw[index].get("visual_prompt", ""))
            else:
                voiceover = ""
                visual = ""
            # Ensure the narrative anchors (hook/intro/cta) always lead their
            # respective scenes. When the model already supplied a voiceover we
            # prepend the anchor so the hook/cta are guaranteed on screen.
            if index == 0 and hook:
                voiceover = f"{hook} {voiceover}".strip() if voiceover else hook
            elif index == 1 and intro:
                voiceover = f"{intro} {voiceover}".strip() if voiceover else intro
            elif index == scene_count - 1 and cta:
                voiceover = f"{voiceover} {cta}".strip() if voiceover else cta
            elif not voiceover:
                voiceover = body[:120]
            scenes.append(
                ScriptScene(
                    scene=index + 1,
                    duration=per_scene,
                    voiceover=voiceover.strip(),
                    visual_prompt=visual.strip(),
                    caption="",
                )
            )
        return scenes

    def _apply_captions(self, scenes: list[ScriptScene], captions: list[str]) -> list[ScriptScene]:
        for scene, caption in zip(scenes, captions):
            scene.caption = caption
        return scenes

    # --- deterministic fallbacks -----------------------------------------

    def _scene_count_for(self, plan: ContentPlan) -> int:
        if plan.video_type.value == "Short":
            return max(3, min(6, plan.estimated_duration // 10))
        return max(4, min(10, plan.estimated_duration // 60))

    def _voice_style_for(self, plan: ContentPlan) -> VoiceStyle:
        preferred = str(self._config.get("script.voice_style", "")).strip()
        if preferred:
            try:
                return VoiceStyle(preferred)
            except ValueError:
                pass
        if plan.video_type.value == "Short":
            return VoiceStyle.ENERGETIC
        return VoiceStyle.AUTHORITATIVE

    def _title_for(self, plan: ContentPlan) -> str:
        return plan.topic

    def _default_hook(self, plan: ContentPlan) -> str:
        return f"Did you know {plan.topic} is changing everything in 2026?"

    def _default_cta(self, plan: ContentPlan) -> str:
        return "If you found this useful, smash like and subscribe for more!"

    def _default_keywords(self, plan: ContentPlan) -> list[str]:
        base = [plan.topic, plan.audience, "tutorial", "2026"]
        return [k for k in base if k]

    def _default_hashtags(self, plan: ContentPlan) -> list[str]:
        topic_tag = self._normalize_hashtag(plan.topic)
        return [topic_tag, "#YouTube", "#AI", "#Shorts", "#Trending", "#HowTo"][:6]

    @staticmethod
    def _normalize_hashtag(value: str) -> str:
        value = value.strip().replace(" ", "")
        if not value:
            return "#video"
        return value if value.startswith("#") else f"#{value}"
