"use client";
import { useEffect, useRef, useState } from "react";
import * as PIXI from "pixi.js";
import { Live2DModel } from "pixi-live2d-display-lipsyncpatch";
import { MousePointer2, PointerOff, ZoomIn, ZoomOut, RefreshCw } from "lucide-react";

// Ensure PIXI is globally available for pixi-live2d-display
if (typeof window !== "undefined") {
  (window as any).PIXI = PIXI;
}

// Helper to wait for Live2D Cubism Core to be ready
const waitForCubismCore = (maxWaitMs = 5000): Promise<boolean> => {
  return new Promise((resolve) => {
    const startTime = Date.now();

    const check = () => {
      // The Cubism Core SDK for Cubism 4 exposes itself as Live2DCubismCore
      const core = (window as any).Live2DCubismCore;

      if (core) {
        // Check for the Memory.initializeAmountOfMemory function which is required
        // by pixi-live2d-display for Cubism 4 framework initialization
        const hasRequiredMemoryFn = typeof core.Memory?.initializeAmountOfMemory === 'function';

        // Log what we found for debugging
        console.log('[HuoHuo] Live2DCubismCore found:', {
          hasVersion: !!core.Version,
          hasLogging: !!core.Logging,
          hasMemory: !!core.Memory,
          hasMemoryInit: hasRequiredMemoryFn,
          hasMoc: !!core.Moc,
          hasModel: !!core.Model,
        });

        // The SDK is ready if it has the required Memory function
        if (hasRequiredMemoryFn) {
          console.log('[HuoHuo] Cubism Core is ready with Memory.initializeAmountOfMemory');
          resolve(true);
          return;
        }

        // Fallback: accept if it has basic classes loaded
        if (core.Moc && core.Model) {
          console.log('[HuoHuo] Cubism Core is ready (fallback check)');
          resolve(true);
          return;
        }
      }

      if (Date.now() - startTime >= maxWaitMs) {
        console.warn('[HuoHuo] Cubism Core not available after timeout. Core object:', core);
        resolve(false);
        return;
      }

      setTimeout(check, 100);
    };

    check();
  });
};

interface HuoHuoVisualizerProps {
  audioElementId?: string;
  active?: boolean;
  isAudioPlaying?: boolean;
  height?: number | string;
  expression?: string;
  followCursor?: boolean;
  onFollowCursorToggle?: (enabled: boolean) => void;
}

export default function HuoHuoVisualizer({
  audioElementId = "assistant-audio",
  active = false,
  isAudioPlaying, // when undefined, fall back to active for backward compat
  height = 480,
  expression = "neutral",
  followCursor = true,
  onFollowCursorToggle,
}: HuoHuoVisualizerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const modelRef = useRef<any>(null);
  const initialHeightRef = useRef<number>(0);
  const appRef = useRef<PIXI.Application | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const animationFrameRef = useRef<number>();
  const [zoom, setZoom] = useState(1);

  // Expression Map
  const expMap: Record<string, string> = {
    angry: "angry",
    sad: "cry",
    shocked: "white eyes",
    happy: "qizi2", // Use qizi2 for a more natural happy look
    thinking: "baozhen",
    neutral: "neutral",
    blush: "neutral", // Custom handling for blush
  };

  const motions = [
    "haoqi.motion3.json",
    "keshui.motion3.json",
    "linghun.motion3.json",
    "qizi.motion3.json",
    "yaotou.motion3.json",
    "zhentou.motion3.json",
  ];

  useEffect(() => {
    if (!containerRef.current || appRef.current) return;

    const container = containerRef.current;
    const currentHeight = typeof height === "number" ? height : (container.clientHeight || 480);

    const app = new PIXI.Application({
      autoStart: true,
      width: container.clientWidth,
      height: currentHeight,
      backgroundAlpha: 0,
      resolution: window.devicePixelRatio || 1,
      autoDensity: true,
    });
    appRef.current = app;

    container.appendChild(app.view as HTMLCanvasElement);

    const loadModel = async () => {
      try {
        // Wait for Cubism Core to be ready before loading the model
        const coreReady = await waitForCubismCore(10000);
        if (!coreReady) {
          console.error('[HuoHuo] Cubism Core not available. Make sure live2dcubismcore.min.js is loaded.');
          return;
        }

        const model = await Live2DModel.from("/huohuo/huohuo.model3.json", {
          // Ensure model auto-updates correctly on Pixi v7+
          ticker: PIXI.Ticker.shared,
        });

        // Wait until essential resources (core model + textures) are ready.
        // Without this, Pixi may attempt to render while drawables/textures aren't initialized yet,
        // which can surface as CubismModel.getDrawableTextureIndex() errors.
        await new Promise<void>((resolve, reject) => {
          // If already ready, avoid registering listeners.
          if ((model as any).internalModel) return resolve();

          let settled = false;
          const timeout = window.setTimeout(() => {
            if (settled) return;
            settled = true;
            reject(new Error("Live2D model readiness timed out"));
          }, 15000);

          const done = () => {
            if (settled) return;
            settled = true;
            window.clearTimeout(timeout);
            resolve();
          };

          model.once("ready", done);
        });

        // Verify this is still the active application instance
        if (!appRef.current || appRef.current !== app) {
          model.destroy();
          return;
        }
        modelRef.current = model;
        initialHeightRef.current = model.height;
        app.stage.addChild(model);

        const canvasHeight = typeof height === "number" ? height : (container.clientHeight || 480);
        const baseScale = canvasHeight / initialHeightRef.current;
        model.scale.set(baseScale * 0.9 * zoom);
        model.anchor.set(0.5, 0);
        model.x = appRef.current.screen.width / 2;
        model.y = 20;

        // Disable internal auto-focus to have full control
        model.automator.autoFocus = false;

        model.on("hit", (hitAreas: string[]) => {
          if (hitAreas.includes("body")) {
            model.motion("tap_body");
          }
        });

        // Initialize interaction
        model.interactive = true;
      } catch (error) {
        console.error("Failed to load Live2D model:", error);
      }
    };

    loadModel();

    return () => {
      if (appRef.current) {
        appRef.current.destroy(true, { children: true, texture: true });
        appRef.current = null;
      }
      modelRef.current = null;
    };
  }, [height]);

  useEffect(() => {
    if (!containerRef.current || !appRef.current || !modelRef.current) return;

    const container = containerRef.current;
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height: containerHeight } = entry.contentRect;
        if (appRef.current && modelRef.current && initialHeightRef.current > 0) {
          appRef.current.renderer.resize(width, containerHeight);

          const currentCanvasHeight = typeof height === "number" ? height : containerHeight;
          const baseScale = currentCanvasHeight / initialHeightRef.current;
          modelRef.current.scale.set(baseScale * 0.9 * zoom);
          modelRef.current.x = width / 2;
          modelRef.current.y = 20;
        }
      }
    });

    resizeObserver.observe(container);
    return () => resizeObserver.disconnect();
  }, [height, zoom]);

  // Handle Zoom and Resize
  useEffect(() => {
    if (!modelRef.current || !appRef.current || !containerRef.current || initialHeightRef.current === 0) return;
    const container = containerRef.current;
    const canvasHeight = typeof height === "number" ? height : (container.clientHeight || 480);
    const baseScale = canvasHeight / initialHeightRef.current;
    modelRef.current.scale.set(baseScale * 0.9 * zoom);
    modelRef.current.x = appRef.current.screen.width / 2;
  }, [zoom, height]);

  // Handle Wheel Zoom
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey) {
        e.preventDefault();
        // Use a more stable zoom increment
        const delta = e.deltaY > 0 ? -0.1 : 0.1;
        setZoom(prev => Math.min(Math.max(prev + delta, 0.5), 3));
      }
    };

    container.addEventListener("wheel", handleWheel, { passive: false });
    return () => container.removeEventListener("wheel", handleWheel);
  }, []);

  // Handle Follow Cursor
  useEffect(() => {
    if (!modelRef.current) return;

    // Explicitly set interactive property to prevent internal tracking when disabled
    modelRef.current.interactive = followCursor;

    const handlePointerMove = (e: PointerEvent) => {
      if (!followCursor || !modelRef.current || !containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      modelRef.current.focus(x, y);
    };

    if (!followCursor) {
      // Reset focus to center (directly at the user) when disabled
      const centerX = appRef.current?.screen.width ? appRef.current.screen.width / 2 : 0;
      const centerY = appRef.current?.screen.height ? appRef.current.screen.height * 0.55 : 0; // Focus on center-eye level
      modelRef.current.focus(centerX, centerY);
    } else {
      window.addEventListener("pointermove", handlePointerMove);
    }

    return () => window.removeEventListener("pointermove", handlePointerMove);
  }, [followCursor]);

  // Random Expressions/Motions when not following cursor
  useEffect(() => {
    if (followCursor) return;

    const interval = setInterval(() => {
      if (!modelRef.current || !appRef.current || active) return; // Don't wander while speaking

      const rand = Math.random();

      // Lower chance for random motion/expression to avoid "blandness"
      if (rand > 0.9) {
        const randomMotion = motions[Math.floor(Math.random() * motions.length)];
        modelRef.current.motion(randomMotion);
      } else if (rand > 0.8) {
        const keys = Object.keys(expMap).filter(k => !["neutral", "blush"].includes(k));
        const randomExp = keys[Math.floor(Math.random() * keys.length)];
        modelRef.current.expression(expMap[randomExp]);
      }

      // Always look at the user when idle
      const centerX = appRef.current.screen.width / 2;
      const centerY = appRef.current.screen.height * 0.55;
      modelRef.current.focus(centerX, centerY);
    }, 5000);

    return () => clearInterval(interval);
  }, [followCursor, active]);

  // Handle Expressions and Parameters (like Blush)
  useEffect(() => {
    if (!modelRef.current) return;

    const expFile = expMap[expression] || null;

    // We'll update ParamCheek in the animation loop for smoothness, 
    // but we can set an initial state here if needed.

    if (expFile && expression !== "blush") {
      try {
        modelRef.current.expression(expFile);
      } catch (e) {
        console.warn("Failed to set expression:", e);
      }
    } else if (expression === "neutral") {
      modelRef.current.expression(null);
    }
  }, [expression, active]);

  // Handle Audio Analysis for LipSync
  useEffect(() => {
    const el = document.getElementById(audioElementId) as HTMLAudioElement | null;
    if (!el) return;

    const startHandler = async () => {
      let ctx = audioCtxRef.current;
      if (!ctx) {
        const Ctx = ((window as any).AudioContext || (window as any).webkitAudioContext) as
          | (new () => AudioContext)
          | undefined;
        if (!Ctx) return;
        ctx = new Ctx();
        audioCtxRef.current = ctx;
        const source = ctx.createMediaElementSource(el);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        analyser.connect(ctx.destination);
        analyserRef.current = analyser;
      }
      if (ctx.state === "suspended") {
        await ctx.resume();
      }
    };

    el.addEventListener("play", startHandler);
    return () => el.removeEventListener("play", startHandler);
  }, [audioElementId]);

  // LipSync and Parameter Animation Loop
  useEffect(() => {
    let currentCheek = 0;
    let frame = 0;

    const animate = () => {
      if (modelRef.current) {
        frame++;
        const internalModel = modelRef.current.internalModel;
        if (!internalModel) {
          animationFrameRef.current = requestAnimationFrame(animate);
          return;
        }
        const coreModel = internalModel.coreModel;
        if (!coreModel) {
          animationFrameRef.current = requestAnimationFrame(animate);
          return;
        }

        // Handle LipSync: only move mouth when audio is actually playing
        const audioPlaying = isAudioPlaying ?? active;
        const shouldMoveMouth = active && audioPlaying;
        if (shouldMoveMouth) {
          let openness = 0;
          if (analyserRef.current) {
            const buffer = new Uint8Array(analyserRef.current.frequencyBinCount);
            analyserRef.current.getByteTimeDomainData(buffer);
            let sum = 0;
            for (let i = 0; i < buffer.length; i++) {
              const v = (buffer[i] - 128) / 128;
              sum += v * v;
            }
            const rms = Math.sqrt(sum / buffer.length);
            openness = Math.min(rms * 15, 1);
          } else {
            // Fallback: gentle procedural mouth when analyser not ready yet
            openness = 0.2 + 0.35 * Math.abs(Math.sin(frame * 0.15));
          }
          try {
            coreModel.setParameterValueById("ParamMouthOpenY", openness);
            const mouthForm = 0.5 + Math.sin(frame * 0.1) * 0.5;
            coreModel.setParameterValueById("ParamMouthForm", mouthForm);
          } catch (_) {
            // Some models use different param IDs; try common alternatives
            try {
              coreModel.setParameterValueById("MouthOpenY", openness);
            } catch (_) {}
          }
        } else {
          try {
            coreModel.setParameterValueById("ParamMouthOpenY", 0);
            if (expression === "neutral") {
              coreModel.setParameterValueById("ParamMouthForm", 0);
            }
          } catch (_) {
            try { coreModel.setParameterValueById("MouthOpenY", 0); } catch (_) {}
          }
        }

        // Handle Blushing (Smooth transition)
        const isBlushing = expression === "blush" || active;
        const targetCheek = isBlushing ? 0.8 : 0.0;
        currentCheek += (targetCheek - currentCheek) * 0.05; // Slower, smoother transition
        coreModel.setParameterValueById("ParamCheek", currentCheek);

        // Add more "Human" feel: Subtle breathing and head tilt
        const breath = (Math.sin(frame * 0.03) + 1) / 2; // 0 to 1
        coreModel.setParameterValueById("ParamBreath", breath);

        // Very subtle head tilt (Z-axis)
        const headTilt = Math.sin(frame * 0.02) * 2;
        coreModel.setParameterValueById("ParamAngleZ", headTilt + (coreModel.getParameterValueById("ParamAngleZ") || 0) * 0.9);

        // Ensure gaze is fixed when active or not following cursor
        if (!followCursor || active) {
          const centerX = appRef.current?.screen.width ? appRef.current.screen.width / 2 : 0;
          const centerY = appRef.current?.screen.height ? appRef.current.screen.height * 0.55 : 0;

          if (active) {
            // When speaking, she stays locked on the user
            modelRef.current.focus(centerX, centerY);
          }
        }
      }
      animationFrameRef.current = requestAnimationFrame(animate);
    };
    animate();
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [active, isAudioPlaying, expression, followCursor]);


  return (
    <div
      ref={containerRef}
      className="relative w-full overflow-hidden rounded-xl bg-gradient-to-b from-slate-900/50 via-slate-800/50 to-slate-900/50 backdrop-blur-sm group"
      style={{ height }}
    >
      {/* Overlay Status */}
      <div className="absolute top-4 left-4 pointer-events-none z-10">
        <div className="flex items-center gap-2 bg-black/30 backdrop-blur-sm rounded-full px-3 py-1.5 border border-white/10">
          <div className={`w-2 h-2 rounded-full ${active ? 'bg-pink-400 animate-pulse' : 'bg-emerald-400'}`} />
          <span className="text-[10px] font-medium text-white/70 tracking-wide uppercase">
            Huo Huo {active ? 'Speaking' : 'Idle'}
          </span>
        </div>
      </div>

      {/* Controls Overlay */}
      <div className="absolute top-4 right-4 flex flex-col gap-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300 z-20">
        <button
          onClick={() => onFollowCursorToggle?.(!followCursor)}
          className={`p-2 rounded-lg backdrop-blur-md border border-white/10 transition-colors ${followCursor ? 'bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30' : 'bg-slate-800/40 text-white/70 hover:bg-slate-800/60'
            }`}
          title={followCursor ? "Disable Mouse Follow" : "Enable Mouse Follow"}
        >
          {followCursor ? <MousePointer2 size={16} /> : <PointerOff size={16} />}
        </button>

        <div className="flex flex-col bg-slate-800/40 backdrop-blur-md border border-white/10 rounded-lg overflow-hidden">
          <button
            onClick={() => setZoom(z => Math.min(z + 0.1, 3))}
            className="p-2 text-white/70 hover:bg-white/10 transition-colors"
            title="Zoom In"
          >
            <ZoomIn size={16} />
          </button>
          <div className="h-px bg-white/10 w-full" />
          <button
            onClick={() => setZoom(z => Math.max(z - 0.1, 0.5))}
            className="p-2 text-white/70 hover:bg-white/10 transition-colors"
            title="Zoom Out"
          >
            <ZoomOut size={16} />
          </button>
          <div className="h-px bg-white/10 w-full" />
          <button
            onClick={() => setZoom(1)}
            className="p-2 text-white/70 hover:bg-white/10 transition-colors"
            title="Reset Zoom"
          >
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {/* Zoom Indicator */}
      {zoom !== 1 && (
        <div className="absolute bottom-4 left-4 text-[10px] text-white/30 font-mono pointer-events-none">
          ZOOM: {zoom.toFixed(1)}x
        </div>
      )}
    </div>
  );
}
