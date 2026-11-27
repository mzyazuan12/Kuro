export function ChatLoadingAnimation() {
  return (
    <div className="flex items-center gap-1">
      <style>{`
        @keyframes text-emerge {
          0% {
            opacity: 0;
            transform: translateX(-8px) scale(0.8);
          }
          20% {
            opacity: 1;
            transform: translateX(0) scale(1);
          }
          80% {
            opacity: 1;
            transform: translateX(0) scale(1);
          }
          100% {
            opacity: 0;
            transform: translateX(4px) scale(0.9);
          }
        }
        .text-particle {
          animation: text-emerge 1.5s ease-out infinite;
        }
        .text-particle:nth-child(1) { animation-delay: 0s; }
        .text-particle:nth-child(2) { animation-delay: 0.2s; }
        .text-particle:nth-child(3) { animation-delay: 0.4s; }
      `}</style>
      <div className="text-particle w-1.5 h-1.5 bg-dark-400 dark:bg-white/50 rounded-full" />
      <div className="text-particle w-1.5 h-1.5 bg-dark-400 dark:bg-white/50 rounded-full" />
      <div className="text-particle w-1.5 h-1.5 bg-dark-400 dark:bg-white/50 rounded-full" />
    </div>
  );
}
