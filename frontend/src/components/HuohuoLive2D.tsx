import React, { useEffect, useRef } from 'react';
import * as PIXI from 'pixi.js';
import { Live2DModel } from 'pixi-live2d-display-lipsyncpatch';

// Ensure PIXI is globally available
if (typeof window !== 'undefined') {
  (window as any).PIXI = PIXI;
}

const lerp = (start: number, end: number, amt: number) => {
  return (1 - amt) * start + amt * end;
};

interface HuohuoLive2DProps {
  scrollY: number;
  targetTextPosition?: { x: number; y: number };
}

export const HuohuoLive2D: React.FC<HuohuoLive2DProps> = ({ scrollY, targetTextPosition }) => {
  const pixiContainerRef = useRef<HTMLDivElement>(null);
  const modelRef = useRef<any>(null);
  const appRef = useRef<PIXI.Application | null>(null);

  useEffect(() => {
    if (!pixiContainerRef.current) return;

    let isDestroyed = false;

    const init = async () => {
      try {
        // Wait for Cubism Core
        const checkCore = () => (window as any).Live2DCubismCore;
        let attempts = 0;
        while (!checkCore() && attempts < 50) {
          await new Promise(r => setTimeout(r, 100));
          if (isDestroyed) return;
          attempts++;
        }

        if (isDestroyed || !pixiContainerRef.current) return;

        // Force a stable number of textures to avoid shader detection issues
        // BatchRenderer.defaultMaxTextures is the correct way in v7
        if ((PIXI as any).BatchRenderer) {
          (PIXI as any).BatchRenderer.defaultMaxTextures = 16;
        }

        const app = new PIXI.Application({
          autoStart: true,
          backgroundAlpha: 0,
          resizeTo: window,
          resolution: window.devicePixelRatio || 1,
          antialias: false,
          hello: false,
        });

        appRef.current = app;
        
        const container = pixiContainerRef.current;
        if (container && typeof container.appendChild === 'function') {
          container.appendChild(app.view as HTMLCanvasElement);
        } else {
          console.error('Huohuo: Container is not a valid DOM element', container);
          return;
        }

        const model = await Live2DModel.from('/huohuo/huohuo.model3.json', {
          ticker: PIXI.Ticker.shared,
        });

        if (isDestroyed || !app.stage) {
          model.destroy();
          return;
        }

        modelRef.current = model;
        app.stage.addChild(model);

        // Initial setup
        const scale = Math.min(window.innerWidth / model.width, window.innerHeight / model.height) * 0.8;
        model.scale.set(scale);
        model.anchor.set(0.5, 0.5);
        model.x = window.innerWidth / 2;
        model.y = window.innerHeight / 2;
        model.alpha = 0.15;
        model.interactive = false;

        app.ticker.add(() => {
          if (!isDestroyed && modelRef.current) {
            model.y = (window.innerHeight / 2) + Math.sin(Date.now() / 1000) * 20;
          }
        });

      } catch (err) {
        console.error('Huohuo PIXI Error:', err);
      }
    };

    init();

    return () => {
      isDestroyed = true;
      if (appRef.current) {
        const app = appRef.current;
        const container = pixiContainerRef.current;
        if (container && app.view && typeof container.removeChild === 'function') {
          try { container.removeChild(app.view as any); } catch (e) {}
        }
        app.destroy(true, { children: true, texture: true, baseTexture: true });
        appRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (modelRef.current) {
      const model = modelRef.current;
      
      const targetX = (scrollY % 1000) / 1000 * window.innerWidth;
      const targetY = (scrollY % 1500) / 1500 * window.innerHeight;
      
      model.x = lerp(model.x, targetX, 0.05);
      model.y = lerp(model.y, targetY, 0.05);

        const focusX = targetTextPosition ? targetTextPosition.x : window.innerWidth / 2;
        const focusY = targetTextPosition ? targetTextPosition.y : window.innerHeight / 2;
        model.focus(focusX / window.innerWidth * 2 - 1, -(focusY / window.innerHeight * 2 - 1));
    }
  }, [scrollY, targetTextPosition]);

  return (
    <div
      ref={pixiContainerRef}
      className="fixed inset-0 pointer-events-none z-10"
      style={{ filter: 'grayscale(100%) contrast(120%)' }}
    />
  );
};
