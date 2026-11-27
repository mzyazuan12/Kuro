import React from 'react';

interface HatIconProps {
  className?: string;
  size?: number;
}

export const HatIcon: React.FC<HatIconProps> = ({ className = '', size = 16 }) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      {/* Graduation cap based on Figma design */}
      <path d="M22 10L12 5L2 10L12 15L22 10Z" />
      <path d="M6 12V17C6 18.1046 8.68629 20 12 20C15.3137 20 18 18.1046 18 17V12" />
      <path d="M22 10V13" />
    </svg>
  );
};