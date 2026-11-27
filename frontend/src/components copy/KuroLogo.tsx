import { cn } from '../utils/cn';

interface KuroLogoProps {
  size?: number;
  className?: string;
  animated?: boolean;
}

export function KuroLogo({ size = 32, className }: KuroLogoProps) {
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
          d="M8 16L20 6"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M8 16L20 26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}

interface KuroLogoAnimatedProps {
  size?: number;
  className?: string;
  transparent?: boolean;
  strokeColor?: string;
}

export function KuroLogoAnimated({ 
  size = 32, 
  className,
  transparent = false,
  strokeColor
}: KuroLogoAnimatedProps) {
  const stroke = strokeColor || "white";
  
  // Animation explanation:
  // The K has 4 "legs" radiating from center point (8, 16):
  // Leg 1: Top vertical (points UP, angle -90°)
  // Leg 2: Upper diagonal (points UP-RIGHT, angle ~-40°)
  // Leg 3: Lower diagonal (points DOWN-RIGHT, angle ~40°)
  // Leg 4: Bottom vertical (points DOWN, angle 90°) - STATIC ANCHOR
  //
  // Animation sequence:
  // 1. Leg 1 rotates 50° to match Leg 2's angle
  // 2. Legs 1+2 rotate 80° more to match Leg 3's angle
  // 3. Legs 1+2+3 rotate 50° more to match Leg 4 (all collapsed)
  // 4. Reverse back to original
  
  return (
    <div 
      className={cn(
        "relative flex items-center justify-center overflow-hidden",
        !transparent && "rounded-xl bg-black shadow-lg",
        className
      )}
      style={{ width: size, height: size }}
    >
      <style>
        {`
          @keyframes kuro-fold-leg1 {
            0%, 100% { 
              transform: translate(8px, 16px) rotate(0deg) translate(-8px, -16px); 
            }
            17% { 
              transform: translate(8px, 16px) rotate(50deg) translate(-8px, -16px); 
            }
            33% { 
              transform: translate(8px, 16px) rotate(130deg) translate(-8px, -16px); 
            }
            50% { 
              transform: translate(8px, 16px) rotate(180deg) translate(-8px, -16px); 
            }
            67% { 
              transform: translate(8px, 16px) rotate(130deg) translate(-8px, -16px); 
            }
            83% { 
              transform: translate(8px, 16px) rotate(50deg) translate(-8px, -16px); 
            }
          }
          
          @keyframes kuro-fold-leg2 {
            0%, 17%, 83%, 100% { 
              transform: translate(8px, 16px) rotate(0deg) translate(-8px, -16px); 
            }
            33% { 
              transform: translate(8px, 16px) rotate(80deg) translate(-8px, -16px); 
            }
            50% { 
              transform: translate(8px, 16px) rotate(130deg) translate(-8px, -16px); 
            }
            67% { 
              transform: translate(8px, 16px) rotate(80deg) translate(-8px, -16px); 
            }
          }
          
          @keyframes kuro-fold-leg3 {
            0%, 33%, 67%, 100% { 
              transform: translate(8px, 16px) rotate(0deg) translate(-8px, -16px); 
            }
            50% { 
              transform: translate(8px, 16px) rotate(50deg) translate(-8px, -16px); 
            }
          }
          
          .kuro-leg-1 {
            animation: kuro-fold-leg1 2.5s ease-in-out infinite;
          }
          
          .kuro-leg-2 {
            animation: kuro-fold-leg2 2.5s ease-in-out infinite;
          }
          
          .kuro-leg-3 {
            animation: kuro-fold-leg3 2.5s ease-in-out infinite;
          }
        `}
      </style>
      
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ 
          width: transparent ? size : size * 0.65, 
          height: transparent ? size : size * 0.65 
        }}
      >
        {/* Leg 4 - Bottom vertical (static anchor, all legs collapse here) */}
        <line
          x1="8" y1="16"
          x2="8" y2="26"
          stroke={stroke}
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        
        {/* Leg 3 - Lower diagonal (folds onto Leg 4 last) */}
        <line
          x1="8" y1="16"
          x2="20" y2="26"
          stroke={stroke}
          strokeWidth="2.5"
          strokeLinecap="round"
          className="kuro-leg-3"
        />
        
        {/* Leg 2 - Upper diagonal (folds onto Leg 3, then Leg 4) */}
        <line
          x1="8" y1="16"
          x2="20" y2="6"
          stroke={stroke}
          strokeWidth="2.5"
          strokeLinecap="round"
          className="kuro-leg-2"
        />
        
        {/* Leg 1 - Top vertical (folds onto Leg 2, then 3, then 4) */}
        <line
          x1="8" y1="16"
          x2="8" y2="6"
          stroke={stroke}
          strokeWidth="2.5"
          strokeLinecap="round"
          className="kuro-leg-1"
        />
      </svg>
    </div>
  );
}

export function KuroLogoMini({ size = 24, className }: KuroLogoProps) {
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
          d="M8 16L20 6"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M8 16L20 26"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}
