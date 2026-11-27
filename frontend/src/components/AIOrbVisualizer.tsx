"use client";
import React from "react";
import HuoHuoVisualizer from "./HuoHuoVisualizer";

interface AIOrbVisualizerProps {
  audioElementId?: string;
  active?: boolean;
  height?: number | string;
  expression?: string;
}

export default function AIOrbVisualizer(props: AIOrbVisualizerProps) {
  return <HuoHuoVisualizer {...props} />;
}
