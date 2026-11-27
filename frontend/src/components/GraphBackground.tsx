import React from "react";
import { cn } from "../utils/cn";

export default function GraphBackground({
  children,
  className = "min-h-screen"
}: {
  children?: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`relative isolate bg-white text-neutral-900 dark:bg-neutral-900 dark:text-neutral-100 ${className}`}>
      {/* Soft color mesh glow (non-color-prescriptive; uses neutral blend on dark/light) */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 z-0 opacity-80 dark:opacity-60 mix-blend-normal"
        style={{
          backgroundImage: [
            // top spotlight
            "radial-gradient(40rem 22rem at 50% -5rem, rgba(120,120,120,0.15), transparent 70%)",
            // right tint
            "radial-gradient(28rem 18rem at 90% 25%, rgba(120,120,120,0.10), transparent 70%)",
            // left tint
            "radial-gradient(30rem 16rem at 10% 35%, rgba(120,120,120,0.10), transparent 70%)",
          ].join(',')
        }}
      />

      {/* Optional subtle edge fade to avoid harsh borders */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 z-0 [mask-image:radial-gradient(90%_85%_at_50%_40%,black,transparent_85%)]"
      />

      {/* Page content */}
      <div className={cn("relative z-10", className.includes('h-screen') || className.includes('h-full') ? "h-full" : "")}>
        {children}
      </div>
    </div>
  );
}


