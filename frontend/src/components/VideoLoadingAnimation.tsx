import React, { useEffect, useMemo, useRef, useState } from "react";
import { CheckCircle2, Loader2, Circle, AlertCircle } from "lucide-react";
import { useVideoProgressPolling, VideoProgressScene } from "../hooks/useVideoProgressPolling";
import { useChatStore } from "../store/chat-store";

type VideoLoadingAnimationProps = {
  onComplete: () => void;
  videoUrl?: string;
  sessionId?: string;
  demoMode?: boolean;
};

interface SceneDisplay {
  index: number;
  title: string;
  status: string;
  script?: string;
  code?: string;
  error?: string;
}

function normalizeStatus(status?: string): string {
  if (!status) return "pending";
  const lower = status.toLowerCase();
  if (["rendering", "script", "code"].includes(lower)) return "rendering";
  if (["rendered"].includes(lower)) return "rendered";
  if (["mux", "muxing"].includes(lower)) return "muxing";
  if (["complete", "completed", "done"].includes(lower)) return "complete";
  if (["error", "failed"].includes(lower)) return "error";
  if (["pending", "queued", "queue"].includes(lower)) return "pending";
  return lower;
}

function getStatusLabel(status: string): string {
  switch (status) {
    case "rendering":
      return "Rendering";
    case "rendered":
      return "Rendered";
    case "muxing":
      return "Muxing";
    case "complete":
      return "Complete";
    case "error":
      return "Needs attention";
    default:
      return "Queued";
  }
}

function getStatusIcon(status: string) {
  switch (status) {
    case "rendering":
      return <Loader2 className="w-4 h-4 text-gray-700 dark:text-white/70 animate-spin" />;
    case "rendered":
      return <CheckCircle2 className="w-4 h-4 text-gray-700 dark:text-white/70" />;
    case "muxing":
      return <Loader2 className="w-4 h-4 text-gray-700 dark:text-white/70 animate-spin" />;
    case "complete":
      return <CheckCircle2 className="w-4 h-4 text-gray-800 dark:text-white/80" />;
    case "error":
      return <AlertCircle className="w-4 h-4 text-red-600 dark:text-red-300" />;
    default:
      return <Circle className="w-4 h-4 text-gray-400 dark:text-white/25" />;
  }
}

function mergeScenes(
  progressScenes: VideoProgressScene[] | undefined,
  planned: { index: number; scene_title?: string; title?: string; duration?: number }[] | undefined
): SceneDisplay[] {
  const map = new Map<number, VideoProgressScene>();
  (progressScenes || []).forEach((scene) => {
    map.set(scene.scene_index, scene);
  });

  if (planned && planned.length > 0) {
    return planned.map((plan, idx) => {
      const index = plan.index ?? idx + 1;
      const scene = map.get(index);
      const title = (scene?.scene_title || plan.scene_title || plan.title || `Scene ${index}`).toString();
      const status = normalizeStatus(scene?.status as string | undefined);
      return {
        index,
        title,
        status,
        script: typeof scene?.script === "string" ? scene?.script : undefined,
        code: typeof scene?.code === "string" ? scene?.code : undefined,
        error: typeof scene?.error === "string" ? scene?.error : undefined,
      } as SceneDisplay;
    });
  }

  if (map.size > 0) {
    return Array.from(map.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([index, scene]) => ({
        index,
        title: (scene.scene_title || `Scene ${index}`).toString(),
        status: normalizeStatus(scene.status as string | undefined),
        script: typeof scene.script === "string" ? scene.script : undefined,
        code: typeof scene.code === "string" ? scene.code : undefined,
        error: typeof scene.error === "string" ? scene.error : undefined,
      }));
  }

  return [];
}

type PipelineStage = "queued" | "rendering" | "muxing" | "complete" | "error";

function derivePipelineStage(isComplete: boolean, scenes: SceneDisplay[], pollError?: string | null): PipelineStage {
  if (pollError) return "error";
  if (scenes.some((s) => s.status === "error")) return "error";
  if (isComplete) return "complete";
  if (scenes.some((s) => s.status === "muxing")) return "muxing";
  if (scenes.some((s) => s.status === "rendering" || s.status === "rendered")) return "rendering";
  return "queued";
}

function stageCopy(stage: PipelineStage) {
  switch (stage) {
    case "queued":
      return { label: "Queued", sub: "Waiting for the renderer to pick up your job" };
    case "rendering":
      return { label: "Rendering", sub: "Generating each scene frame-by-frame" };
    case "muxing":
      return { label: "Muxing", sub: "Stitching audio + video into the final file" };
    case "complete":
      return { label: "Complete", sub: "Video is ready" };
    case "error":
      return { label: "Needs attention", sub: "Something went wrong in the pipeline" };
  }
}

function PipelineStepper({ stage }: { stage: PipelineStage }) {
  const steps: { key: PipelineStage | "rendering2"; label: string }[] = [
    { key: "queued", label: "Queued" },
    { key: "rendering", label: "Rendering" },
    { key: "muxing", label: "Muxing" },
    { key: "complete", label: "Done" },
  ];

  const isDone = (key: string) => {
    const order: Record<PipelineStage, number> = {
      queued: 0,
      rendering: 1,
      muxing: 2,
      complete: 3,
      error: 1, // keep it “in progress” visually, but we’ll color it red separately
    };
    const idx = steps.findIndex((s) => s.key === key);
    const current = order[stage];
    return idx <= current && stage !== "error";
  };

  const isActive = (key: string) => {
    if (stage === "error") return false;
    const order: Record<PipelineStage, number> = { queued: 0, rendering: 1, muxing: 2, complete: 3, error: 1 };
    const idx = steps.findIndex((s) => s.key === key);
    return idx === order[stage];
  };

  return (
    <div className="flex items-center gap-2">
      {steps.map((s, i) => {
        const done = isDone(s.key);
        const active = isActive(s.key);
        const dotClass =
          stage === "error"
            ? "bg-red-500/70 dark:bg-red-300/70 ring-red-500/30 dark:ring-red-300/30"
            : done
              ? "bg-gray-900/80 dark:bg-white/80 ring-gray-900/20 dark:ring-white/20"
              : active
                ? "bg-gray-900/60 dark:bg-white/60 ring-gray-900/25 dark:ring-white/25"
                : "bg-gray-900/20 dark:bg-white/20 ring-gray-900/10 dark:ring-white/10";

        const textClass =
          stage === "error"
            ? "text-red-600 dark:text-red-200"
            : active
              ? "text-gray-900 dark:text-white/80"
              : done
                ? "text-gray-700 dark:text-white/60"
                : "text-gray-500 dark:text-white/35";

        return (
          <React.Fragment key={s.key}>
            <div className="flex items-center gap-2">
              <span className={`h-2 w-2 rounded-full ring-4 ${dotClass}`} />
              <span className={`text-[11px] tracking-wide ${textClass}`}>{s.label}</span>
            </div>
            {i < steps.length - 1 && <span className="h-px w-5 bg-gray-300 dark:bg-white/10" />}
          </React.Fragment>
        );
      })}
    </div>
  );
}

// Code block (no auto-scroll in demo mode)
function CodeBlock({ code, disableAutoScroll }: { code: string; disableAutoScroll?: boolean }) {
  const scrollRef = useRef<HTMLPreElement>(null);

  useEffect(() => {
    if (disableAutoScroll) return;

    const el = scrollRef.current;
    if (!el) return;

    let animationFrameId: number;
    let scrollTop = 0;
    const speed = 0.5; // pixels per frame

    const animate = () => {
      if (!el) return;
      if (el.scrollHeight <= el.clientHeight) return;

      scrollTop += speed;
      // Loop code scroll
      if (scrollTop >= el.scrollHeight - el.clientHeight) {
        if (scrollTop > el.scrollHeight - el.clientHeight + 50) { // small pause
          scrollTop = 0;
        }
      }

      el.scrollTop = scrollTop;
      animationFrameId = requestAnimationFrame(animate);
    };

    animationFrameId = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(animationFrameId);
  }, [code, disableAutoScroll]);

  return (
    <pre
      ref={scrollRef}
      className="mt-2 text-[10px] leading-relaxed text-gray-700 dark:text-white/60 bg-gray-100 dark:bg-black/20 rounded-lg px-3 py-2 font-mono whitespace-pre-wrap border border-gray-200 dark:border-white/5 h-32 overflow-hidden"
    >
      {code}
    </pre>
  );
}

function SceneRow({ scene, isActive, showCode, disableAutoScroll }: { scene: SceneDisplay; isActive: boolean; showCode?: boolean; disableAutoScroll?: boolean }) {
  const containerRef = useRef<HTMLDivElement>(null);

  // Scroll into view when active (disabled in demo mode)
  useEffect(() => {
    if (disableAutoScroll) return;
    if (isActive && containerRef.current) {
      containerRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [isActive, disableAutoScroll]);

  const pillClass = (() => {
    switch (scene.status) {
      case "complete":
        return "bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70 border-gray-200 dark:border-white/15";
      case "rendering":
        return "bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70 border-gray-200 dark:border-white/15";
      case "rendered":
        return "bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70 border-gray-200 dark:border-white/15";
      case "muxing":
        return "bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70 border-gray-200 dark:border-white/15";
      case "error":
        return "bg-red-50 dark:bg-red-500/10 text-red-600 dark:text-red-200 border-red-200 dark:border-red-500/25";
      default:
        return "bg-gray-50 dark:bg-white/5 text-gray-500 dark:text-white/50 border-gray-200 dark:border-white/10";
    }
  })();

  const containerClass = isActive
    ? "border border-gray-300 dark:border-white/15 bg-gray-100/50 dark:bg-white/10"
    : "border border-gray-200 dark:border-white/10 bg-gray-50/30 dark:bg-white/[0.04] opacity-60";

  return (
    <div ref={containerRef} className={`rounded-xl px-4 py-3 transition-all duration-300 ${containerClass}`}>
      <div className="flex items-start gap-3">
        <div className="mt-1">{getStatusIcon(scene.status)}</div>
        <div className="flex-1 space-y-1.5 min-w-0">
          <div className="flex items-center justify-between gap-3">
            <h4 className="text-sm font-medium text-gray-900 dark:text-white/90 truncate">
              {scene.index}. {scene.title}
            </h4>
            <span className={`text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded border ${pillClass}`}>
              {getStatusLabel(scene.status)}
            </span>
          </div>

          {scene.script && (
            <p className="text-xs text-gray-600 dark:text-white/50 leading-relaxed line-clamp-2">
              {scene.script}
            </p>
          )}

          {/* Show code if present (show all in demo mode, or only active in normal mode) */}
          {scene.code && (showCode || isActive) && (
            <CodeBlock code={scene.code} disableAutoScroll={disableAutoScroll} />
          )}

          {scene.error && <p className="text-xs text-red-600 dark:text-red-300/80 leading-relaxed">{scene.error}</p>}
        </div>
      </div>
    </div>
  );
}

// Default demo scenes
const DEMO_SCENES: SceneDisplay[] = [
  {
    index: 1,
    title: "Introduction to Derivatives",
    status: "rendered",
    script: "Visualizing the concept of instantaneous rate of change",
    code: `from manim import *

class DerivativeIntro(Scene):
    def construct(self):
        axes = Axes(
            x_range=[0, 4, 1],
            y_range=[0, 3, 1],
            x_length=6,
            y_length=4
        )
        graph = axes.plot(lambda x: x**2, color=BLUE)
        self.play(Create(axes), Create(graph))
        dot = Dot(axes.coords_to_point(2, 4))
        self.play(Create(dot))`
  },
  {
    index: 2,
    title: "Tangent Line Visualization",
    status: "rendered",
    script: "Drawing the tangent line at a point on the curve",
    code: `from manim import *

class TangentLine(Scene):
    def construct(self):
        axes = Axes(x_range=[0, 4], y_range=[0, 3])
        curve = axes.plot(lambda x: x**2, color=BLUE)
        tangent = axes.plot(lambda x: 4*(x-2) + 4, 
                           color=RED, x_range=[1, 3])
        self.play(Create(axes), Create(curve))
        self.play(Create(tangent))`
  },
  {
    index: 3,
    title: "Limit Definition",
    status: "rendering",
    script: "Animating the limit as h approaches zero",
    code: `from manim import *

class LimitDefinition(Scene):
    def construct(self):
        formula = MathTex(
            r"f'(x) = \\lim_{h \\to 0} \\frac{f(x+h)-f(x)}{h}"
        )
        self.play(Write(formula))
        self.play(formula.animate.scale(1.2))`
  },
  {
    index: 4,
    title: "Practical Example",
    status: "pending",
    script: "Working through a real-world derivative calculation",
    code: `from manim import *

class PracticalExample(Scene):
    def construct(self):
        problem = MathTex(
            r"\\text{Find } \\frac{d}{dx}(3x^2 + 2x)"
        )
        solution = MathTex(
            r"= 6x + 2"
        )
        self.play(Write(problem))
        self.wait()
        self.play(Transform(problem, solution))`
  }
];

export function VideoLoadingAnimation({ onComplete, sessionId, demoMode = false }: VideoLoadingAnimationProps) {
  const { videoProgress } = useChatStore();
  const { progress, error } = useVideoProgressPolling(sessionId ?? null, 800);

  // Demo mode state
  const [demoState, setDemoState] = useState<{
    scenes: SceneDisplay[];
    stage: PipelineStage;
    progress: number;
  }>({
    scenes: DEMO_SCENES.map(s => ({ ...s, status: "pending" })),
    stage: "queued",
    progress: 0
  });

  // Demo animation cycle
  const demoStartTimeRef = useRef<number>(Date.now());

  useEffect(() => {
    if (!demoMode) return;

    const cycleDuration = 14000; // 14 seconds total cycle (4 scenes * 2.5s + 2s muxing + 2s complete)
    const sceneRenderTime = 2500; // 2.5 seconds per scene
    const muxingTime = 2000; // 2 seconds for muxing

    const intervalId = setInterval(() => {
      const elapsed = (Date.now() - demoStartTimeRef.current) % cycleDuration;

      let stage: PipelineStage = "queued";
      let scenes = [...DEMO_SCENES];
      let progress = 0;

      if (elapsed < 300) {
        // Initial queued state
        stage = "queued";
        scenes = scenes.map(s => ({ ...s, status: "pending" }));
        progress = 0;
      } else if (elapsed < sceneRenderTime * scenes.length + 300) {
        // Rendering phase
        stage = "rendering";
        const elapsedRender = elapsed - 300;
        const sceneIndex = Math.floor(elapsedRender / sceneRenderTime);
        scenes = scenes.map((s, idx) => {
          if (idx < sceneIndex) {
            return { ...s, status: "rendered" };
          } else if (idx === sceneIndex && idx < scenes.length) {
            return { ...s, status: "rendering" };
          } else {
            return { ...s, status: "pending" };
          }
        });
        const sceneProgress = (elapsedRender % sceneRenderTime) / sceneRenderTime;
        progress = Math.min(80, 5 + (sceneIndex * 15) + sceneProgress * 15);
      } else if (elapsed < sceneRenderTime * scenes.length + muxingTime + 300) {
        // Muxing phase
        stage = "muxing";
        scenes = scenes.map(s => ({ ...s, status: "rendered" }));
        const muxElapsed = elapsed - sceneRenderTime * scenes.length - 300;
        const muxProgress = muxElapsed / muxingTime;
        progress = 80 + muxProgress * 15;
      } else {
        // Complete
        stage = "complete";
        scenes = scenes.map(s => ({ ...s, status: "rendered" }));
        progress = 100;
      }

      setDemoState({ scenes, stage, progress });
    }, 50); // Update every 50ms for smooth animation

    // Reset start time when component mounts
    demoStartTimeRef.current = Date.now();

    return () => clearInterval(intervalId);
  }, [demoMode]);

  const headerText = demoMode ? "Rendering Video Demo" : (progress?.header || "Processing your request…");
  const scenes = demoMode ? demoState.scenes : useMemo(() => mergeScenes(progress?.scenes, progress?.planned), [progress?.scenes, progress?.planned]);

  const activeSceneIndex = demoMode ? demoState.scenes.findIndex(s => s.status === "rendering") + 1 || null : (progress?.active_scene ?? null);
  const isComplete = demoMode ? demoState.stage === "complete" : Boolean(progress?.is_complete);
  const completionRef = useRef(false);

  useEffect(() => {
    if (isComplete && !completionRef.current) {
      completionRef.current = true;
      onComplete?.();
    }
  }, [isComplete, onComplete]);

  const percent = demoMode
    ? Math.round(demoState.progress)
    : Math.min(100, Math.max(0, Math.round(isComplete ? 100 : videoProgress)));
  const stage = demoMode ? demoState.stage : derivePipelineStage(isComplete, scenes, error);
  const copy = stageCopy(stage);

  return (
    <div className="w-full max-w-2xl mx-auto font-sans">
      <div className="relative rounded-2xl border border-gray-200 dark:border-white/10 bg-white/90 dark:bg-black/40 backdrop-blur-md shadow-2xl overflow-hidden">

        {/* Sleek header area */}
        <div className="p-5 border-b border-gray-200 dark:border-white/5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              {/* Header text with proper dark mode support */}
              <h3 className={`text-base font-medium ${!isComplete ? "text-gray-900 dark:text-white/90 animate-pulse" : "text-gray-900 dark:text-white"}`}>
                {headerText}
              </h3>
              <p className="text-xs text-gray-600 dark:text-white/40">
                {copy.sub}
              </p>
            </div>
            <div className="text-right">
              <div className="text-xl font-light text-gray-900 dark:text-white/80 tabular-nums">
                {percent}<span className="text-sm opacity-50">%</span>
              </div>
            </div>
          </div>

          <PipelineStepper stage={stage} />
        </div>

        {/* Scrollable Scenes Area */}
        <div className="bg-gray-50/50 dark:bg-black/20 max-h-[400px] overflow-y-auto p-4 space-y-2 scrollbar-hide">
          {scenes.length === 0 ? (
            <div className="py-8 text-center text-sm text-gray-500 dark:text-white/30 italic">
              Initializing generation plan...
            </div>
          ) : (
            scenes.map((scene) => (
              <SceneRow
                key={scene.index}
                scene={scene}
                isActive={activeSceneIndex === scene.index}
                showCode={demoMode}
                disableAutoScroll={demoMode}
              />
            ))
          )}

          {/* Show a 'Muxing/Finalizing' row if we are past rendering all scenes */}
          {(stage === 'muxing' || stage === 'complete') && (
            <div className="rounded-xl px-4 py-3 border border-gray-300 dark:border-white/15 bg-gray-100/50 dark:bg-white/10 flex items-center gap-3">
              <div className="mt-1">{getStatusIcon(stage)}</div>
              <div className="flex-1">
                <h4 className="text-sm font-medium text-gray-900 dark:text-white/90">
                  {stage === 'complete' ? 'Video Complete' : 'Finalizing Video'}
                </h4>
                <p className="text-xs text-gray-600 dark:text-white/50">
                  {stage === 'complete' ? 'All scenes rendered and stitched together' : 'Stitching scenes and audio together...'}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Progress Bar Footer */}
        <div className="h-1 w-full bg-gray-200 dark:bg-white/5">
          <div
            className={`h-full transition-all duration-300 ${stage === 'error' ? 'bg-red-500 dark:bg-red-400' : 'bg-gray-900 dark:bg-white/60'}`}
            style={{ width: `${percent}%` }}
          />
        </div>

      </div>
    </div>
  );
}