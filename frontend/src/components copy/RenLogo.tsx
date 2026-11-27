import { cn } from '../utils/cn';

interface RenLogoProps {
  size?: number;
  className?: string;
}

export function RenLogo({ size = 32, className }: RenLogoProps) {
  return (
    <div 
      className={cn(
        "relative flex items-center justify-center rounded-xl bg-black shadow-lg",
        className
      )}
      style={{ width: size, height: size }}
    >
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: size * 0.65, height: size * 0.65 }}
      >
        <path
          d="M8 6V26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M8 6H16C19.3137 6 22 8.68629 22 12C22 15.3137 19.3137 18 16 18H8"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M14 18L22 26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}

export function RenLogoAnimated({ size = 32, className }: RenLogoProps) {
  return (
    <div 
      className={cn(
        "relative flex items-center justify-center rounded-xl bg-black shadow-lg overflow-hidden",
        className
      )}
      style={{ width: size, height: size }}
    >
      <style>
        {`
          @keyframes r-voice-pulse {
            0%, 100% {
              transform: scale(1);
              opacity: 1;
            }
            50% {
              transform: scale(1.05);
              opacity: 0.9;
            }
          }
          @keyframes r-wave-1 {
            0% {
              transform: translateX(0) scaleX(1);
              opacity: 0;
            }
            20% {
              opacity: 0.8;
            }
            100% {
              transform: translateX(8px) scaleX(1.2);
              opacity: 0;
            }
          }
          @keyframes r-wave-2 {
            0% {
              transform: translateX(0) scaleX(1);
              opacity: 0;
            }
            20% {
              opacity: 0.6;
            }
            100% {
              transform: translateX(10px) scaleX(1.3);
              opacity: 0;
            }
          }
          @keyframes r-wave-3 {
            0% {
              transform: translateX(0) scaleX(1);
              opacity: 0;
            }
            20% {
              opacity: 0.4;
            }
            100% {
              transform: translateX(12px) scaleX(1.4);
              opacity: 0;
            }
          }
          @keyframes r-leg-kick {
            0%, 100% {
              transform: rotate(0deg);
            }
            25% {
              transform: rotate(3deg);
            }
            75% {
              transform: rotate(-3deg);
            }
          }
          .r-main {
            animation: r-voice-pulse 1.2s ease-in-out infinite;
          }
          .r-wave-1 {
            animation: r-wave-1 1.2s ease-out infinite;
          }
          .r-wave-2 {
            animation: r-wave-2 1.2s ease-out infinite 0.2s;
          }
          .r-wave-3 {
            animation: r-wave-3 1.2s ease-out infinite 0.4s;
          }
          .r-leg {
            transform-origin: 14px 18px;
            animation: r-leg-kick 1.2s ease-in-out infinite;
          }
        `}
      </style>
      
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="relative z-10"
        style={{ width: size * 0.65, height: size * 0.65 }}
      >
        <g className="r-main">
          <path
            d="M8 6V26"
            stroke="white"
            strokeWidth="2.5"
            strokeLinecap="round"
          />
          <path
            d="M8 6H16C19.3137 6 22 8.68629 22 12C22 15.3137 19.3137 18 16 18H8"
            stroke="white"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </g>
        <path
          d="M14 18L22 26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
          className="r-leg"
        />
        <path
          d="M24 10C25 10 26 11 26 12C26 13 25 14 24 14"
          stroke="white"
          strokeWidth="1.5"
          strokeLinecap="round"
          className="r-wave-1"
          opacity="0"
        />
        <path
          d="M25 8C27 8 29 10 29 12C29 14 27 16 25 16"
          stroke="white"
          strokeWidth="1.2"
          strokeLinecap="round"
          className="r-wave-2"
          opacity="0"
        />
        <path
          d="M26 6C29 6 31 9 31 12C31 15 29 18 26 18"
          stroke="white"
          strokeWidth="1"
          strokeLinecap="round"
          className="r-wave-3"
          opacity="0"
        />
      </svg>
    </div>
  );
}

export function RenLogoMini({ size = 24, className }: RenLogoProps) {
  return (
    <div 
      className={cn(
        "relative flex items-center justify-center rounded-lg bg-black",
        className
      )}
      style={{ width: size, height: size }}
    >
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: size * 0.6, height: size * 0.6 }}
      >
        <path
          d="M8 6V26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M8 6H16C19.3137 6 22 8.68629 22 12C22 15.3137 19.3137 18 16 18H8"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M14 18L22 26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}
