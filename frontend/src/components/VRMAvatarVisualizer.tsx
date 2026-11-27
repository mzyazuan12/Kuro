"use client";
import { useEffect, useRef, useState, useCallback, useImperativeHandle, forwardRef, useMemo } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls, Stars, Sky, Environment } from "@react-three/drei";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { FBXLoader } from "three/examples/jsm/loaders/FBXLoader.js";
import { VRM, VRMLoaderPlugin, VRMExpressionPresetName } from "@pixiv/three-vrm";
import { MousePointer2, PointerOff, ZoomIn, ZoomOut, RefreshCw } from "lucide-react";

// ============================================================================
// TYPES & INTERFACES
// ============================================================================

type AnimationState =
    | 'idle'
    | 'walking'
    | 'running'
    | 'approaching'
    | 'retreating'
    | 'gesture'
    | 'sitting_floor'
    | 'sleeping'
    | 'dancing'
    | 'flying'
    | 'lying_down'
    | 'crawling'
    | 'cartwheel'
    | 'backflip'
    | 'splits'
    | 'pirouette'
    | 'moonwalk'
    | 'floating';

type GestureType =
    | 'wave'
    | 'bow'
    | 'think'
    | 'point'
    | 'excited'
    | 'sad'
    | 'nod'
    | 'shake_head'
    | 'jump'
    | 'spin'
    | 'stretch'
    | 'yawn'
    | 'laugh'
    | 'clap'
    | 'blow_kiss'
    | 'peace_sign'
    | 'thumbs_up'
    | 'facepalm'
    | 'shrug'
    | 'heart_hands'
    | 'curtsy'
    | 'martial_arts'
    | 'ballet_pose'
    | 'superhero_pose'
    | 'none';

interface VRMAvatarVisualizerProps {
    audioElementId?: string;
    active?: boolean;
    isAudioPlaying?: boolean;
    height?: number | string;
    expression?: string;
    followCursor?: boolean;
    onFollowCursorToggle?: (enabled: boolean) => void;
    gesture?: GestureType;
    animationState?: AnimationState;
    isAgentZeroActive?: boolean;
}

export interface VRMAvatarHandle {
    triggerGesture: (gesture: GestureType) => void;
    setAnimationState: (state: AnimationState) => void;
    approachCamera: () => void;
    retreatFromCamera: () => void;
    sitOnFloor: () => void;
    sitOnChair: () => void;
    useComputer: () => void;
    wearHeadphones: () => void;
    removeHeadphones: () => void;
    sleep: () => void;
    dance: () => void;
    run: () => void;
    standUp: () => void;
    fly: () => void;
    lieDown: () => void;
    crawl: () => void;
    moveToPosition: (x: number, z: number) => void;
    setDistance: (distance: number) => void;
}

// Expression mapping from props to VRM preset names (mood-optimized)
const EXPRESSION_MAP: Record<string, VRMExpressionPresetName> = {
    happy: "happy",
    sad: "sad",
    angry: "angry",
    shocked: "surprised",
    surprised: "surprised",
    thinking: "relaxed",
    neutral: "neutral",
    blush: "happy",
};

const FLOOR_Y = -0.8;
const SHOWCASE_DURATION = 0; // Disabled so avatar stays in frame (living in the window)
const MIN_Z = -5; // How far avatar can go from camera
const MAX_Z = 1.5; // How close avatar can come to camera
const WORLD_BOUNDS = { minX: -4, maxX: 4, minZ: -6, maxZ: 2 }; // Movement bounds

type MotionProfile = {
    idleSpeed: number;
    idleAmp: number;
    walkSpeed: number;
    walkAmp: number;
    lookAtBias: number;
    bounce: number;
    faceIntensity: number;
    gestureIntensity: number;
};

const MOTION_PROFILES: Record<string, MotionProfile> = {
    neutral: { idleSpeed: 0.8, idleAmp: 0.8, walkSpeed: 1.1, walkAmp: 1, lookAtBias: 0.7, bounce: 0.5, faceIntensity: 0.75, gestureIntensity: 1 },
    happy: { idleSpeed: 1.1, idleAmp: 1.2, walkSpeed: 1.4, walkAmp: 1.2, lookAtBias: 0.8, bounce: 0.9, faceIntensity: 0.9, gestureIntensity: 1.2 },
    relaxed: { idleSpeed: 0.6, idleAmp: 0.6, walkSpeed: 0.9, walkAmp: 0.8, lookAtBias: 0.6, bounce: 0.3, faceIntensity: 0.7, gestureIntensity: 0.8 },
    sad: { idleSpeed: 0.5, idleAmp: 0.5, walkSpeed: 0.8, walkAmp: 0.7, lookAtBias: 0.4, bounce: 0.2, faceIntensity: 0.6, gestureIntensity: 0.7 },
    angry: { idleSpeed: 1.0, idleAmp: 1.0, walkSpeed: 1.3, walkAmp: 1.1, lookAtBias: 0.9, bounce: 0.6, faceIntensity: 0.85, gestureIntensity: 1.1 },
    surprised: { idleSpeed: 0.9, idleAmp: 0.9, walkSpeed: 1.1, walkAmp: 1.0, lookAtBias: 0.9, bounce: 0.7, faceIntensity: 0.85, gestureIntensity: 1.0 },
};

const MOOD_ALIAS: Record<string, string> = {
    thinking: "relaxed",
    blush: "happy",
    shocked: "surprised",
    surprised: "surprised",
    angry: "angry",
    sad: "sad",
    happy: "happy",
    neutral: "neutral",
    relaxed: "relaxed",
};

function setMouthExpression(
    expressionManager: { setValue: (name: string, value: number) => void; getValue?: (name: string) => number },
    openAmount: number,
    t: number
) {
    const v = Math.max(0, Math.min(1, openAmount));
    expressionManager.setValue("aa", v);
    const cycle = Math.sin(t * 8) * 0.5 + 0.5;
    expressionManager.setValue("oh", v * (1 - cycle) * 0.6);
    expressionManager.setValue("ou", v * cycle * 0.6);
}

function getMotionProfile(mood: string): MotionProfile {
    const key = MOOD_ALIAS[mood] || "neutral";
    return MOTION_PROFILES[key] || MOTION_PROFILES.neutral;
}

// ============================================================================
// TIME-OF-DAY HELPERS (real local time → sun position, day/night)
// ============================================================================

function useTimeOfDay() {
    const [tick, setTick] = useState(0);
    useEffect(() => {
        const interval = setInterval(() => setTick((n) => n + 1), 60_000); // update every minute
        return () => clearInterval(interval);
    }, []);

    return useMemo(() => {
        const now = new Date();
        const hour = now.getHours() + now.getMinutes() / 60;
        // 6–18 = day; else night. Sunrise ~6, noon 12, sunset ~18.
        const isDay = hour >= 6 && hour < 18;
        // Inclination: 0 = horizon, 0.5 = noon. Sunrise/sunset ~0, night < 0.
        let inclination: number;
        let azimuth: number; // 0–1: east → south → west → north
        if (hour >= 5 && hour < 7) {
            inclination = 0.05 + ((hour - 5) / 2) * 0.2;
            azimuth = 0.2 + (hour - 5) / 2 * 0.05;
        } else if (hour >= 7 && hour < 17) {
            inclination = 0.25 + Math.sin(((hour - 7) / 10) * Math.PI) * 0.25;
            azimuth = 0.25 + (hour - 7) / 10 * 0.5;
        } else if (hour >= 17 && hour < 20) {
            inclination = 0.2 - ((hour - 17) / 3) * 0.2;
            azimuth = 0.75 + (hour - 17) / 3 * 0.1;
        } else {
            inclination = -0.25;
            azimuth = hour < 12 ? 0.15 : 0.85;
        }

        const theta = Math.PI * (inclination - 0.5);
        const phi = 2 * Math.PI * (azimuth - 0.5);
        const sunPosition = new THREE.Vector3(
            Math.cos(phi) * 1000,
            Math.sin(theta) * 1000,
            Math.sin(phi) * 1000
        );

        return {
            isDay,
            hour,
            inclination,
            azimuth,
            sunPosition,
            preset: isDay ? "city" : "night",
            ambientIntensity: isDay ? 0.5 : 0.15,
            sunIntensity: isDay ? 1.5 : 0.05,
            sunColor: isDay ? "#fff5e6" : "#8090b0",
        };
    }, [tick]);
}

// ============================================================================
// ENVIRONMENT: Sky, Stars, Futuristic City
// ============================================================================

// Sky + sun (drei Sky), stars at night only
function SkyAndStars({ isDay, sunPosition }: { isDay: boolean; sunPosition: THREE.Vector3 }) {
    return (
        <>
            <Sky
                distance={450000}
                sunPosition={sunPosition}
                inclination={0.52}
                azimuth={0.25}
                turbidity={6}
                rayleigh={0.8}
                mieCoefficient={0.003}
                mieDirectionalG={0.8}
            />
            {!isDay && (
                <Stars radius={180} depth={90} count={5200} factor={4} saturation={0.6} fade speed={1} />
            )}
        </>
    );
}

// Futuristic energy canal with animated flow
function EnergyCanal({ isDay }: { isDay: boolean }) {
    const meshRef = useRef<THREE.Mesh>(null);
    const timeRef = useRef(0);

    const waterMat = useMemo(() => {
        return new THREE.ShaderMaterial({
            uniforms: {
                uTime: { value: 0 },
                uColorA: { value: new THREE.Color(isDay ? "#1a2a3a" : "#07111f") },
                uColorB: { value: new THREE.Color(isDay ? "#0b3b5a" : "#07253b") },
                uGlow: { value: new THREE.Color(isDay ? "#38bdf8" : "#22d3ee") },
            },
            vertexShader: `
                varying vec2 vUv;
                varying vec3 vPos;
                uniform float uTime;
                void main() {
                    vUv = uv;
                    vPos = position;
                    vec3 pos = position;
                    float wave = sin(pos.x * 0.6 + uTime * 1.2) * 0.04 + sin(pos.z * 0.9 - uTime * 0.9) * 0.03;
                    pos.y += wave;
                    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
                }
            `,
            fragmentShader: `
                uniform float uTime;
                uniform vec3 uColorA;
                uniform vec3 uColorB;
                uniform vec3 uGlow;
                varying vec2 vUv;
                varying vec3 vPos;
                void main() {
                    float gridX = smoothstep(0.97, 1.0, abs(sin((vPos.x + uTime * 0.4) * 2.4)));
                    float gridZ = smoothstep(0.97, 1.0, abs(sin((vPos.z - uTime * 0.3) * 2.0)));
                    float grid = max(gridX, gridZ);
                    float pulse = sin((vUv.x + vUv.y + uTime * 0.5) * 6.0) * 0.5 + 0.5;
                    vec3 base = mix(uColorA, uColorB, vUv.y);
                    vec3 col = base + uGlow * (grid * 0.5 + pulse * 0.15);
                    gl_FragColor = vec4(col, 0.85);
                }
            `,
            transparent: true,
            side: THREE.DoubleSide,
        });
    }, [isDay]);

    useFrame((_, delta) => {
        timeRef.current += delta;
        waterMat.uniforms.uTime.value = timeRef.current;
    });

    return (
        <mesh ref={meshRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, FLOOR_Y - 0.12, -6.5]} material={waterMat}>
            <planeGeometry args={[14, 6, 64, 64]} />
        </mesh>
    );
}

// Futuristic plaza base with neon trim and platforms
function FuturisticPlaza({ isDay }: { isDay: boolean }) {
    const groundMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: isDay ? "#1a2233" : "#0b111b",
                metalness: 0.85,
                roughness: 0.25,
                envMapIntensity: isDay ? 0.7 : 1.1,
            }),
        [isDay]
    );
    const trimMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#0f172a",
                metalness: 0.6,
                roughness: 0.2,
                emissive: new THREE.Color(isDay ? "#38bdf8" : "#22d3ee"),
                emissiveIntensity: isDay ? 0.5 : 1.2,
            }),
        [isDay]
    );
    const holoMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#0ea5e9",
                emissive: new THREE.Color(isDay ? "#38bdf8" : "#22d3ee"),
                emissiveIntensity: isDay ? 0.8 : 1.4,
                transparent: true,
                opacity: 0.35,
                side: THREE.DoubleSide,
            }),
        [isDay]
    );

    const platforms = useMemo(
        () => [
            { position: [0, FLOOR_Y + 0.08, -1.6] as [number, number, number], size: [6, 0.18, 3.4] as [number, number, number] },
            { position: [-2.6, FLOOR_Y + 0.18, 0.8] as [number, number, number], size: [2.2, 0.14, 1.4] as [number, number, number] },
            { position: [2.6, FLOOR_Y + 0.18, 0.8] as [number, number, number], size: [2.2, 0.14, 1.4] as [number, number, number] },
        ],
        []
    );

    const neonLoop = useMemo(() => {
        const segments: Array<{ position: [number, number, number]; rotation: number }> = [];
        const count = 28;
        for (let i = 0; i < count; i++) {
            const angle = (i / count) * Math.PI * 2;
            segments.push({
                position: [Math.cos(angle) * 3.2, FLOOR_Y + 0.02, Math.sin(angle) * 2.4 - 1.2],
                rotation: angle,
            });
        }
        return segments;
    }, []);

    const pylons = useMemo(
        () => [
            [-3.8, FLOOR_Y, -3.2],
            [3.8, FLOOR_Y, -3.2],
            [-3.2, FLOOR_Y, 2.4],
            [3.2, FLOOR_Y, 2.4],
        ] as Array<[number, number, number]>,
        []
    );

    return (
        <group>
            {/* Metallic ground plane */}
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, FLOOR_Y - 0.02, 0]} material={groundMat}>
                <planeGeometry args={[60, 60]} />
            </mesh>
            <gridHelper args={[60, 60, isDay ? "#4fd1ff" : "#1ad7ff", "#0b2438"]} position={[0, FLOOR_Y - 0.015, 0]} />

            {/* Platforms */}
            {platforms.map((platform, idx) => (
                <mesh key={`platform-${idx}`} position={platform.position} material={groundMat}>
                    <boxGeometry args={platform.size} />
                </mesh>
            ))}

            {/* Neon loop trim */}
            {neonLoop.map((segment, idx) => (
                <mesh key={`neon-${idx}`} position={segment.position} rotation={[0, segment.rotation, 0]} material={trimMat}>
                    <boxGeometry args={[0.5, 0.03, 0.08]} />
                </mesh>
            ))}

            {/* Light pylons */}
            {pylons.map((pos, idx) => (
                <group key={`pylon-${idx}`} position={pos}>
                    <mesh position={[0, 0.6, 0]} material={trimMat}>
                        <cylinderGeometry args={[0.08, 0.12, 1.2, 12]} />
                    </mesh>
                    <mesh position={[0, 1.3, 0]} material={trimMat}>
                        <sphereGeometry args={[0.12, 16, 16]} />
                    </mesh>
                </group>
            ))}

            {/* Hologram panels */}
            <mesh position={[-1.6, FLOOR_Y + 1.2, -0.4]} rotation={[0, Math.PI / 6, 0]} material={holoMat}>
                <planeGeometry args={[1.2, 0.9]} />
            </mesh>
            <mesh position={[1.6, FLOOR_Y + 1.1, -0.6]} rotation={[0, -Math.PI / 6, 0]} material={holoMat}>
                <planeGeometry args={[1.1, 0.8]} />
            </mesh>
        </group>
    );
}

// Skybridge over the energy canal
function SkyBridge({ isDay }: { isDay: boolean }) {
    const bridgeMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#1f2937",
                metalness: 0.75,
                roughness: 0.35,
                envMapIntensity: isDay ? 0.7 : 1.1,
            }),
        [isDay]
    );
    const railMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#0f172a",
                metalness: 0.5,
                roughness: 0.2,
                emissive: new THREE.Color(isDay ? "#38bdf8" : "#22d3ee"),
                emissiveIntensity: isDay ? 0.5 : 1.2,
            }),
        [isDay]
    );

    return (
        <group>
            <mesh position={[0, FLOOR_Y + 0.35, -6.5]} material={bridgeMat}>
                <boxGeometry args={[5, 0.2, 2.4]} />
            </mesh>
            <mesh position={[-2.35, FLOOR_Y + 0.55, -6.5]} material={railMat}>
                <boxGeometry args={[0.08, 0.4, 2.4]} />
            </mesh>
            <mesh position={[2.35, FLOOR_Y + 0.55, -6.5]} material={railMat}>
                <boxGeometry args={[0.08, 0.4, 2.4]} />
            </mesh>
            <mesh position={[0, FLOOR_Y + 0.65, -7.6]} material={railMat}>
                <boxGeometry args={[5, 0.05, 0.1]} />
            </mesh>
            <mesh position={[0, FLOOR_Y + 0.65, -5.4]} material={railMat}>
                <boxGeometry args={[5, 0.05, 0.1]} />
            </mesh>
            <mesh position={[-1.6, FLOOR_Y - 0.3, -6.5]} material={bridgeMat}>
                <cylinderGeometry args={[0.12, 0.2, 0.8, 12]} />
            </mesh>
            <mesh position={[1.6, FLOOR_Y - 0.3, -6.5]} material={bridgeMat}>
                <cylinderGeometry args={[0.12, 0.2, 0.8, 12]} />
            </mesh>
        </group>
    );
}

// Futuristic skyline backdrop
function FuturisticBackdrop({ isDay }: { isDay: boolean }) {
    const towerMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#111827",
                metalness: 0.65,
                roughness: 0.4,
                emissive: new THREE.Color(isDay ? "#2b4b6f" : "#0ea5e9"),
                emissiveIntensity: isDay ? 0.25 : 0.9,
            }),
        [isDay]
    );
    const accentMat = useMemo(
        () =>
            new THREE.MeshStandardMaterial({
                color: "#0f172a",
                metalness: 0.4,
                roughness: 0.25,
                emissive: new THREE.Color(isDay ? "#60a5fa" : "#22d3ee"),
                emissiveIntensity: isDay ? 0.4 : 1.1,
            }),
        [isDay]
    );

    const skyline = useMemo(() => {
        const data: Array<{ position: [number, number, number]; scale: [number, number, number] }> = [];
        const count = 12;
        for (let i = 0; i < count; i++) {
            const x = (i - (count - 1) / 2) * 2.3;
            const height = 3 + (i % 4) * 1.2 + (i % 3) * 0.6;
            const depth = 1.6 + (i % 3) * 0.6;
            data.push({
                position: [x, FLOOR_Y + height / 2, -14 - (i % 2) * 2],
                scale: [1.4, height, depth],
            });
        }
        return data;
    }, []);

    return (
        <group>
            {skyline.map((tower, idx) => (
                <mesh key={`tower-${idx}`} position={tower.position} scale={tower.scale} material={towerMat}>
                    <boxGeometry args={[1, 1, 1]} />
                </mesh>
            ))}
            {skyline.map((tower, idx) => (
                <mesh
                    key={`tower-cap-${idx}`}
                    position={[tower.position[0], tower.position[1] + tower.scale[1] / 2 + 0.12, tower.position[2]]}
                    material={accentMat}
                >
                    <boxGeometry args={[tower.scale[0] * 0.7, 0.2, tower.scale[2] * 0.7]} />
                </mesh>
            ))}
            <mesh position={[0, FLOOR_Y + 4.2, -10]} rotation={[Math.PI / 2, 0, 0]} material={accentMat}>
                <torusGeometry args={[5.5, 0.05, 16, 120]} />
            </mesh>
        </group>
    );
}

// Subtle ring under avatar (works in day or night)
function GroundRing({ active }: { active: boolean }) {
    const ringRef = useRef<THREE.Mesh>(null);
    useFrame((_, delta) => {
        if (ringRef.current) ringRef.current.rotation.z += delta * (active ? 1.2 : 0.25);
    });
    return (
        <mesh ref={ringRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, FLOOR_Y + 0.01, 0]}>
            <ringGeometry args={[0.85, 0.9, 64]} />
            <meshBasicMaterial color={active ? "#f0c050" : "#6080a0"} transparent opacity={active ? 0.6 : 0.35} side={THREE.DoubleSide} />
        </mesh>
    );
}

// Spotlight that follows the avatar (strong key light so avatar is well lit)
function FollowingSpotlight({ avatarPositionRef }: { avatarPositionRef: React.MutableRefObject<THREE.Vector3> }) {
    const lightRef = useRef<THREE.SpotLight>(null);
    const targetRef = useRef<THREE.Object3D>(null);

    useFrame(() => {
        if (lightRef.current && targetRef.current && avatarPositionRef.current) {
            const pos = avatarPositionRef.current;
            // Position spotlight above and slightly behind avatar
            lightRef.current.position.set(pos.x, pos.y + 3, pos.z + 1.5);
            // Target the avatar
            targetRef.current.position.copy(pos);
            targetRef.current.position.y += 0.5;
        }
    });

    return (
        <>
            <spotLight
                ref={lightRef}
                angle={0.6}
                penumbra={0.4}
                intensity={5.5}
                color="#ffffff"
                distance={25}
                decay={2}
            />
            <object3D ref={targetRef} />
        </>
    );
}

// Full scene: time-based sky, sun, stars, park, lake, bridge, lighting, fog
function SceneWithTime({ active, avatarPositionRef }: { active: boolean; avatarPositionRef: React.MutableRefObject<THREE.Vector3> }) {
    const timeOfDay = useTimeOfDay();
    const { isDay, sunPosition, preset, ambientIntensity, sunIntensity, sunColor } = timeOfDay;

    return (
        <>
            <color attach="background" args={[isDay ? "#101a2b" : "#05060b"]} />
            <fog attach="fog" args={[isDay ? "#152236" : "#05060b", 10, 45]} />

            <Environment preset={preset as "city" | "night"} background={false} environmentIntensity={isDay ? 0.9 : 1.15} />

            <SkyAndStars isDay={isDay} sunPosition={sunPosition} />
            <FuturisticPlaza isDay={isDay} />
            <EnergyCanal isDay={isDay} />
            <SkyBridge isDay={isDay} />
            <FuturisticBackdrop isDay={isDay} />
            <GroundRing active={active} />

            {/* Balanced lighting for a cinematic, futuristic look; extra fill so avatar is never dark */}
            <ambientLight intensity={isDay ? ambientIntensity : 0.42} color={isDay ? "#e6f1ff" : "#5a6d8a"} />
            <hemisphereLight
                intensity={isDay ? 0.55 : 0.38}
                color={isDay ? "#cfe8ff" : "#7dd3ff"}
                groundColor={isDay ? "#1b2b44" : "#0f1825"}
            />
            <directionalLight position={[sunPosition.x, sunPosition.y, sunPosition.z]} intensity={sunIntensity} color={sunColor} />
            <directionalLight position={[-3, 2, -2]} intensity={isDay ? 0.25 : 0.22} color={isDay ? "#a0c0e0" : "#4a5c76"} />
            <pointLight position={[0, 2.2, -4]} intensity={isDay ? 0.5 : 1.2} color={isDay ? "#7dd3fc" : "#38bdf8"} />
            <pointLight position={[2.8, 1.6, 1]} intensity={isDay ? 0.35 : 0.9} color={isDay ? "#f0abfc" : "#f472b6"} />
            <pointLight position={[0, 1.5, 2]} intensity={0.8} color="#e0e8f0" />

            {/* Following spotlight - always on, especially important at night */}
            <FollowingSpotlight avatarPositionRef={avatarPositionRef} />
        </>
    );
}

// ============================================================================
// BONE ROTATION PRESETS - Natural poses (Disney-quality)
// ============================================================================

// Natural resting pose (arms at sides, not T-pose). VRM humanoid.update() applies the
// file's rest pose each frame, so normalized bones are "delta from rest". Use strong
// arm-down rotations to cancel ~60° T-pose and get arms at sides. Euler order XYZ.
const EULER_ORDER = 'XYZ' as const;
const REST_POSE = {
    leftUpperArm: (() => { const e = new THREE.Euler(0.05, 0, -1.05, EULER_ORDER); return e; })(),   // ~-60° to cancel T-pose
    leftLowerArm: (() => { const e = new THREE.Euler(0, 0, -0.15, EULER_ORDER); return e; })(),
    leftHand: (() => { const e = new THREE.Euler(0, 0, -0.08, EULER_ORDER); return e; })(),
    rightUpperArm: (() => { const e = new THREE.Euler(0.05, 0, 1.05, EULER_ORDER); return e; })(),  // ~+60° to cancel T-pose
    rightLowerArm: (() => { const e = new THREE.Euler(0, 0, 0.15, EULER_ORDER); return e; })(),
    rightHand: (() => { const e = new THREE.Euler(0, 0, 0.08, EULER_ORDER); return e; })(),
    spine: (() => { const e = new THREE.Euler(0.02, 0, 0, EULER_ORDER); return e; })(),
    chest: (() => { const e = new THREE.Euler(-0.02, 0, 0, EULER_ORDER); return e; })(),
};

// Flying pose - Superman style (same Euler order)
const FLYING_POSE = {
    leftUpperArm: (() => { const e = new THREE.Euler(-0.28, 0.15, 0.5, EULER_ORDER); return e; })(),
    leftLowerArm: (() => { const e = new THREE.Euler(0, 0, -0.08, EULER_ORDER); return e; })(),
    leftHand: (() => { const e = new THREE.Euler(0, 0, 0, EULER_ORDER); return e; })(),
    rightUpperArm: (() => { const e = new THREE.Euler(-0.28, -0.15, -0.5, EULER_ORDER); return e; })(),
    rightLowerArm: (() => { const e = new THREE.Euler(0, 0, 0.08, EULER_ORDER); return e; })(),
    rightHand: (() => { const e = new THREE.Euler(0, 0, 0, EULER_ORDER); return e; })(),
    spine: (() => { const e = new THREE.Euler(-0.35, 0, 0, EULER_ORDER); return e; })(),
    chest: (() => { const e = new THREE.Euler(-0.18, 0, 0, EULER_ORDER); return e; })(),
    head: (() => { const e = new THREE.Euler(0.25, 0, 0, EULER_ORDER); return e; })(),
    leftUpperLeg: (() => { const e = new THREE.Euler(0.18, 0, 0.08, EULER_ORDER); return e; })(),
    rightUpperLeg: (() => { const e = new THREE.Euler(0.18, 0, -0.08, EULER_ORDER); return e; })(),
    leftLowerLeg: (() => { const e = new THREE.Euler(0.25, 0, 0, EULER_ORDER); return e; })(),
    rightLowerLeg: (() => { const e = new THREE.Euler(0.25, 0, 0, EULER_ORDER); return e; })(),
};

// Lying down flat pose (used inline in lying animation)

// Crawling pose (same Euler order)
const CRAWLING_POSE = {
    hips: (() => { const e = new THREE.Euler(0.7, 0, 0, EULER_ORDER); return e; })(),
    spine: (() => { const e = new THREE.Euler(-0.28, 0, 0, EULER_ORDER); return e; })(),
    chest: (() => { const e = new THREE.Euler(-0.18, 0, 0, EULER_ORDER); return e; })(),
    head: (() => { const e = new THREE.Euler(0.35, 0, 0, EULER_ORDER); return e; })(),
    leftUpperArm: (() => { const e = new THREE.Euler(0.45, 0, -0.5, EULER_ORDER); return e; })(),
    rightUpperArm: (() => { const e = new THREE.Euler(0.45, 0, 0.5, EULER_ORDER); return e; })(),
    leftLowerArm: (() => { const e = new THREE.Euler(0, 0, -0.4, EULER_ORDER); return e; })(),
    rightLowerArm: (() => { const e = new THREE.Euler(0, 0, 0.4, EULER_ORDER); return e; })(),
};

// FBX/Mixamo bone name -> VRM humanoid bone name (for retargeting)
const FBX_TO_VRM_BONE_MAP: Record<string, string> = {
    Hips: "hips",
    mixamorigHips: "hips",
    Spine: "spine",
    mixamorigSpine: "spine",
    Spine1: "chest",
    Spine2: "chest",
    mixamorigSpine1: "chest",
    Chest: "chest",
    LeftArm: "leftUpperArm",
    mixamorigLeftArm: "leftUpperArm",
    LeftForeArm: "leftLowerArm",
    mixamorigLeftForeArm: "leftLowerArm",
    LeftHand: "leftHand",
    mixamorigLeftHand: "leftHand",
    RightArm: "rightUpperArm",
    mixamorigRightArm: "rightUpperArm",
    RightForeArm: "rightLowerArm",
    mixamorigRightForeArm: "rightLowerArm",
    RightHand: "rightHand",
    mixamorigRightHand: "rightHand",
    LeftUpLeg: "leftUpperLeg",
    mixamorigLeftUpLeg: "leftUpperLeg",
    LeftLeg: "leftLowerLeg",
    mixamorigLeftLeg: "leftLowerLeg",
    LeftFoot: "leftFoot",
    mixamorigLeftFoot: "leftFoot",
    LeftToeBase: "leftToes",
    mixamorigLeftToeBase: "leftToes",
    RightUpLeg: "rightUpperLeg",
    mixamorigRightUpLeg: "rightUpperLeg",
    RightLeg: "rightLowerLeg",
    mixamorigRightLeg: "rightLowerLeg",
    RightFoot: "rightFoot",
    mixamorigRightFoot: "rightFoot",
    RightToeBase: "rightToes",
    mixamorigRightToeBase: "rightToes",
    Neck: "neck",
    mixamorigNeck: "neck",
    Head: "head",
    mixamorigHead: "head",
    LeftShoulder: "leftShoulder",
    mixamorigLeftShoulder: "leftShoulder",
    RightShoulder: "rightShoulder",
    mixamorigRightShoulder: "rightShoulder",
};

function getVrmBoneNameFromTrackName(trackName: string): string | null {
    const dot = trackName.indexOf(".");
    const path = dot >= 0 ? trackName.slice(0, dot) : trackName;
    const raw = path.includes("|") ? path.split("|").pop()! : path;
    const normalized = raw.replace(/^mixamorig/i, ""); // Mixamo prefix
    return FBX_TO_VRM_BONE_MAP[raw] ?? FBX_TO_VRM_BONE_MAP[normalized] ?? null;
}

function sampleClipAtTime(
    clip: THREE.AnimationClip,
    time: number
): Map<string, { quaternion: THREE.Quaternion }> {
    const result = new Map<string, { quaternion: THREE.Quaternion }>();
    const loopTime = clip.duration > 0 ? ((time % clip.duration) + clip.duration) % clip.duration : 0;
    const quat = new THREE.Quaternion();
    for (let i = 0; i < clip.tracks.length; i++) {
        const track = clip.tracks[i];
        if (!track.name.includes(".quaternion")) continue;
        const vrmName = getVrmBoneNameFromTrackName(track.name);
        if (!vrmName) continue;
        const interpolant = (track as THREE.KeyframeTrack & { createInterpolant: (r?: Float32Array) => { evaluate: (t: number) => void; resultBuffer: Float32Array } }).createInterpolant(new Float32Array(4));
        interpolant.evaluate(loopTime);
        const buf = interpolant.resultBuffer;
        quat.set(buf[0], buf[1], buf[2], buf[3]);
        result.set(vrmName, { quaternion: quat.clone() });
    }
    return result;
}

// Bones to EXCLUDE from FBX animation application
const FBX_EXCLUDED_BONES = new Set<string>([
    // No exclusions - full body driven by expression clips when using FBX model
]);

function applySampledPoseToVrm(
    vrm: VRM,
    sampled: Map<string, { quaternion: THREE.Quaternion }>,
    weight: number
): void {
    if (!vrm.humanoid) return;
    sampled.forEach((data, vrmBoneName) => {
        // Skip bones that have incompatible rest poses between FBX and VRM
        if (FBX_EXCLUDED_BONES.has(vrmBoneName)) return;

        const bone = vrm.humanoid!.getNormalizedBoneNode(vrmBoneName as any);
        if (!bone) return;
        bone.quaternion.slerp(data.quaternion, weight);
        bone.rotation.order = EULER_ORDER;
    });
}

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

function easeInOutCubic(t: number): number {
    const k = Math.max(0, Math.min(1, t));
    return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
}

function lerpAngle(a: number, b: number, t: number): number {
    const delta = THREE.MathUtils.euclideanModulo(b - a + Math.PI, Math.PI * 2) - Math.PI;
    return a + delta * t;
}

function smoothStep01(t: number): number {
    const clamped = Math.max(0, Math.min(1, t));
    return clamped * clamped * (3 - 2 * clamped);
}

// ============================================================================
// VRM AVATAR COMPONENT (Inner - runs inside Canvas)
// ============================================================================

interface VRMAvatarInnerProps {
    vrmUrl: string;
    active: boolean;
    isAudioPlaying: boolean;
    expression: string;
    followCursor: boolean;
    audioAnalyser: AnalyserNode | null;
    zoom: number;
    gestureRef: React.MutableRefObject<GestureType>;
    animationStateRef: React.MutableRefObject<AnimationState>;
    targetZRef: React.MutableRefObject<number>;
    targetWorldPosRef: React.MutableRefObject<THREE.Vector3>;
    avatarDistanceRef: React.MutableRefObject<number>;
    avatarPositionRef: React.MutableRefObject<THREE.Vector3>;
    isAgentZeroActive: boolean;
}

function VRMAvatar({
    vrmUrl,
    active,
    isAudioPlaying,
    expression,
    followCursor: _followCursor, // Reserved for future mouse tracking
    audioAnalyser,
    zoom,
    gestureRef,
    animationStateRef,
    targetZRef,
    targetWorldPosRef,
    avatarDistanceRef,
    avatarPositionRef,
    isAgentZeroActive,
}: VRMAvatarInnerProps) {
    const vrmRef = useRef<VRM | null>(null);
    const fbxModelRef = useRef<THREE.Group | null>(null);
    const fbxMixerRef = useRef<THREE.AnimationMixer | null>(null);
    const fbxCurrentActionRef = useRef<THREE.AnimationAction | null>(null);
    const fbxDesiredClipKeyRef = useRef<string>('talking');
    const fbxClipStartTimeRef = useRef(0);
    const { camera } = useThree();
    const lookAtTargetRef = useRef<THREE.Object3D | null>(null);
    const facingOffsetRef = useRef(0);
    const walkBlendRef = useRef(0);
    const flyBlendRef = useRef(0);
    const showcaseStartRef = useRef<number | null>(null);
    const roamSeedRef = useRef(Math.random() * Math.PI * 2);
    const tempVecRef = useRef(new THREE.Vector3());
    const tempVec2Ref = useRef(new THREE.Vector3());

    // Animation state refs
    const timeRef = useRef(0);
    const walkCycleRef = useRef(0);
    const blinkTimerRef = useRef(0);
    const nextBlinkRef = useRef(Math.random() * 3 + 2);
    const isBlinkingRef = useRef(false);
    const blinkProgressRef = useRef(0);

    // Gesture state
    const activeGestureRef = useRef<GestureType>('none');
    const gestureProgressRef = useRef(0);
    const gestureDurationRef = useRef(2);

    // VSeeFace FBX clips (reference for duration / timing; we keep procedural poses)
    const fbxWaveClipRef = useRef<THREE.AnimationClip | null>(null);
    const fbxWalkClipRef = useRef<THREE.AnimationClip | null>(null);
    const fbxSitDownClipRef = useRef<THREE.AnimationClip | null>(null);

    // Expression/action FBX clips (mood-based animations from expressions folder)
    const fbxExpressionClipsRef = useRef<Record<string, THREE.AnimationClip>>({});
    const fbxExpressionActiveRef = useRef<{ key: string; startTime: number; loop: boolean } | null>(null);
    // Flag to track when FBX animation is actively controlling the skeleton
    // When true, procedural animations (walking, idle, etc.) are skipped to avoid conflicts
    const fbxDrivingSkeletonRef = useRef(false);

    // Animation cooldown tracking for variety (prevents same animation from playing repeatedly)
    const animationCooldownsRef = useRef<Record<string, number>>({});
    // Agent Zero: play sitting_drinking once (stand→sit) then sitting_rubbing_arm; reset when Agent Zero off
    const agentZeroDidSitTransitionRef = useRef(false);
    useEffect(() => {
        if (!isAgentZeroActive) agentZeroDidSitTransitionRef.current = false;
    }, [isAgentZeroActive]);

    // Position/movement state - NOW WITH FULL 3D MOVEMENT
    const targetPositionRef = useRef(new THREE.Vector3(0, FLOOR_Y, 0));
    const currentPositionRef = useRef(new THREE.Vector3(0, FLOOR_Y, 0));
    const velocityRef = useRef(new THREE.Vector3(0, 0, 0));
    const flyHeightRef = useRef(0);
    const walkPathRef = useRef<THREE.Vector3[]>([
        new THREE.Vector3(-2.6, FLOOR_Y, -1.2),
        new THREE.Vector3(-1.8, FLOOR_Y, -3.6),
        new THREE.Vector3(1.6, FLOOR_Y, -3.1),
        new THREE.Vector3(2.6, FLOOR_Y, -1.0),
        new THREE.Vector3(1.8, FLOOR_Y, 1.1),
        new THREE.Vector3(-1.4, FLOOR_Y, 1.2),
    ]);
    const walkPathProgressRef = useRef(0);

    // Idle animation offsets
    const idlePhaseRef = useRef(Math.random() * Math.PI * 2);

    // Lip sync
    const currentMouthRef = useRef(0);

    // Random mood for idle state
    const [idleMood, setIdleMood] = useState<string>("neutral");
    const moodTimerRef = useRef(0);
    const nextMoodRef = useRef(Math.random() * 12 + 8);

    // Random activity cycles - keeps avatar doing interesting things
    const idleActivityTimerRef = useRef(0);
    const nextIdleActivityRef = useRef(Math.random() * 8 + 5);
    const idleActivityRef = useRef<'none' | 'wander' | 'gesture'>('none');
    const idleActivityDurationRef = useRef(0);
    const idleActivityProgressRef = useRef(0);


    // Initialize rest pose on VRM bones (all humanoid bones we animate, to avoid T-pose)
    const initializeRestPose = useCallback((vrm: VRM) => {
        if (!vrm.humanoid) return;

        const zero = new THREE.Euler(0, 0, 0, EULER_ORDER);
        const boneMap: Record<string, THREE.Euler> = {
            leftUpperArm: REST_POSE.leftUpperArm,
            leftLowerArm: REST_POSE.leftLowerArm,
            leftHand: REST_POSE.leftHand,
            rightUpperArm: REST_POSE.rightUpperArm,
            rightLowerArm: REST_POSE.rightLowerArm,
            rightHand: REST_POSE.rightHand,
            spine: REST_POSE.spine,
            chest: REST_POSE.chest,
            hips: zero,
            neck: zero,
            head: zero,
            leftUpperLeg: zero,
            rightUpperLeg: zero,
            leftLowerLeg: zero,
            rightLowerLeg: zero,
            leftFoot: zero,
            rightFoot: zero,
            leftToes: zero,
            rightToes: zero,
        };

        for (const [boneName, rotation] of Object.entries(boneMap)) {
            const bone = vrm.humanoid.getNormalizedBoneNode(boneName as any);
            if (bone) {
                bone.rotation.copy(rotation);
                bone.rotation.order = EULER_ORDER;
            }
        }
    }, []);

    const calibrateFacingOffset = useCallback((vrm: VRM) => {
        const toCamera = tempVecRef.current;
        toCamera.subVectors(camera.position, vrm.scene.position).normalize();

        vrm.scene.rotation.set(0, 0, 0);
        vrm.scene.updateMatrixWorld(true);

        const forward = tempVec2Ref.current;
        vrm.scene.getWorldDirection(forward);
        facingOffsetRef.current = forward.dot(toCamera) < 0 ? Math.PI : 0;

        vrm.scene.rotation.y = facingOffsetRef.current;
        vrm.scene.updateMatrixWorld(true);
    }, [camera]);

    // Load VSeeFace FBX animations (reference for duration/timing; procedural poses kept)
    useEffect(() => {
        const base = "/avatar/VSeeFaceSDK Template 2/Assets/VSF SDK/Sample/Animations";
        const loader = new FBXLoader();
        const load = (name: string, ref: React.MutableRefObject<THREE.AnimationClip | null>) => {
            loader.load(
                `${base}/${name}.fbx`,
                (group) => {
                    const clips = (group as THREE.Group & { animations?: THREE.AnimationClip[] }).animations;
                    if (clips?.length) ref.current = clips[0];
                },
                undefined,
                () => { /* ignore load error */ }
            );
        };
        load("Wave", fbxWaveClipRef);
        load("Walk", fbxWalkClipRef);
        load("SitDown", fbxSitDownClipRef);
    }, []);

    // Load expression/action FBX clips from the expressions folder (ren20-based animations)
    const EXPRESSIONS_BASE = "/avatar/expressions";
    useEffect(() => {
        const loader = new FBXLoader();
        const names: Array<{ file: string; key: string }> = [
            { file: "Angry (3)", key: "angry" },
            { file: "Backward Walking Turn", key: "backward_walking_turn" },
            { file: "Dancing", key: "dancing" },
            { file: "Dwarf Idle", key: "dwarf_idle" },
            { file: "Happy", key: "happy" },
            { file: "Northern Soul Spin Combo (1)", key: "northern_soul_spin" },
            { file: "Sad Idle (1)", key: "sad_idle" },
            { file: "Sitting Drinking", key: "sitting_drinking" },
            { file: "Sitting Rubbing Arm", key: "sitting_rubbing_arm" },
            { file: "Standing Arguing", key: "standing_arguing" },
            { file: "Talking (4)", key: "talking" },
            { file: "Walking To Dying", key: "walking_to_dying" },
        ];
        names.forEach(({ file, key }) => {
            loader.load(
                `${EXPRESSIONS_BASE}/${file}.fbx`,
                (group) => {
                    const clips = (group as THREE.Group & { animations?: THREE.AnimationClip[] }).animations;
                    if (clips?.length) {
                        fbxExpressionClipsRef.current[key] = clips[0];
                    }
                },
                undefined,
                () => { /* ignore load error */ }
            );
        });
    }, []);

    // Load model: FBX mode uses main avatar URL (ren20.fbx) so clip and skeleton match (mixer works)
    useEffect(() => {
        const isFbx = vrmUrl.toLowerCase().endsWith('.fbx');
        if (isFbx) {
            const loader = new FBXLoader();
            loader.load(
                vrmUrl,
                (group) => {
                    group.position.set(0, FLOOR_Y, 0);
                    group.scale.setScalar(0.01);
                    group.traverse((obj) => {
                        if ((obj as THREE.SkinnedMesh).isSkinnedMesh) {
                            obj.castShadow = true;
                            obj.receiveShadow = true;
                        }
                    });
                    fbxModelRef.current = group;
                    fbxMixerRef.current = new THREE.AnimationMixer(group);
                },
                undefined,
                (err) => console.error("Failed to load FBX model:", err)
            );
            return () => {
                if (fbxMixerRef.current && fbxModelRef.current) fbxMixerRef.current.uncacheRoot(fbxModelRef.current);
                fbxModelRef.current = null;
                fbxMixerRef.current = null;
                fbxCurrentActionRef.current = null;
            };
        }

        const loader = new GLTFLoader();
        loader.register((parser) => new VRMLoaderPlugin(parser));
        loader.load(
            vrmUrl,
            (gltf) => {
                const vrm = gltf.userData.vrm as VRM;
                if (vrm) {
                    vrm.scene.position.set(0, FLOOR_Y, 0);
                    vrmRef.current = vrm;
                    initializeRestPose(vrm);
                    calibrateFacingOffset(vrm);
                    lookAtTargetRef.current = new THREE.Object3D();
                    showcaseStartRef.current = timeRef.current;
                    targetPositionRef.current.set(0, FLOOR_Y, 0);
                }
            },
            undefined,
            (error) => console.error("Failed to load VRM:", error)
        );
        return () => {
            if (vrmRef.current) {
                vrmRef.current.scene.traverse((obj) => {
                    if ((obj as THREE.Mesh).isMesh) {
                        const mesh = obj as THREE.Mesh;
                        if (mesh.geometry) mesh.geometry.dispose();
                        if (mesh.material) {
                            if (Array.isArray(mesh.material)) {
                                mesh.material.forEach((m) => m.dispose());
                            } else {
                                mesh.material.dispose();
                            }
                        }
                    }
                });
            }
        };
    }, [vrmUrl, initializeRestPose, calibrateFacingOffset]);

    // Update camera zoom
    useEffect(() => {
        const perspectiveCamera = camera as THREE.PerspectiveCamera;
        if (perspectiveCamera.isPerspectiveCamera) {
            targetZRef.current = 2 / zoom;
        }
    }, [zoom, camera, targetZRef]);

    // Animation frame
    useFrame((_state, delta) => {
        const mixer = fbxMixerRef.current;
        const fbxModel = fbxModelRef.current;
        if (fbxModel && mixer) {
            // FBX model (ren20): play expression clips via AnimationMixer (same skeleton as model)
            timeRef.current += delta;
            const t = timeRef.current;
            const clips = fbxExpressionClipsRef.current;
            const CROSSFADE_DURATION = 0.4;
            const allExpressionKeys = ['talking', 'angry', 'happy', 'sad_idle', 'dwarf_idle', 'sitting_drinking', 'sitting_rubbing_arm', 'standing_arguing', 'dancing', 'northern_soul_spin', 'walking_to_dying', 'backward_walking_turn'];
            const available = allExpressionKeys.filter((k) => clips[k]);
            const animState = animationStateRef.current;

            // Priority: Speaking > User-requested sit > Dance/Run > Idle. Agent mode = standing/idle (no sitting).
            if (active && clips['talking']) {
                fbxDesiredClipKeyRef.current = 'talking';
                fbxClipStartTimeRef.current = t;
            } else if (animState === 'sitting_floor' && (clips['sitting_rubbing_arm'] || clips['sitting_drinking']) && !isAgentZeroActive) {
                fbxDesiredClipKeyRef.current = clips['sitting_rubbing_arm'] ? 'sitting_rubbing_arm' : 'sitting_drinking';
                fbxClipStartTimeRef.current = t;
            } else if (animState === 'dancing' && (clips['dancing'] || clips['northern_soul_spin'])) {
                const danceClips = ['dancing', 'northern_soul_spin'].filter((k) => clips[k]);
                if (danceClips.length && (!clips[fbxDesiredClipKeyRef.current] || ['dancing', 'northern_soul_spin'].indexOf(fbxDesiredClipKeyRef.current) < 0)) {
                    fbxDesiredClipKeyRef.current = danceClips[Math.floor(Math.random() * danceClips.length)];
                    fbxClipStartTimeRef.current = t;
                } else if (danceClips.length && Math.floor(t / 8) > Math.floor((t - delta) / 8)) {
                    fbxDesiredClipKeyRef.current = danceClips[Math.floor(Math.random() * danceClips.length)];
                    fbxClipStartTimeRef.current = t;
                }
            } else if (animState === 'idle' && !active) {
                if (!fbxDesiredClipKeyRef.current || !clips[fbxDesiredClipKeyRef.current]) {
                    fbxDesiredClipKeyRef.current = available[0] || 'dwarf_idle';
                    fbxClipStartTimeRef.current = t;
                }
                const idleInterval = 6 + Math.random() * 4;
                if (available.length > 0 && Math.floor(t / idleInterval) > Math.floor((t - delta) / idleInterval)) {
                    const moodBias: string[] = [
                        'dwarf_idle', 'dwarf_idle', 'dwarf_idle', 'sad_idle', 'sad_idle', 'sad_idle',
                        'happy', 'standing_arguing',
                        'dancing', 'northern_soul_spin',
                    ];
                    let weightedAvailable = moodBias.filter((k) => clips[k]);
                    if (expression === 'angry' && clips['standing_arguing']) weightedAvailable = [...weightedAvailable, 'standing_arguing', 'standing_arguing'];
                    if (expression === 'sad' && clips['sad_idle']) weightedAvailable = [...weightedAvailable, 'sad_idle', 'sad_idle'];
                    if (expression === 'happy' && clips['happy']) weightedAvailable = [...weightedAvailable, 'happy', 'happy'];
                    if (weightedAvailable.length > 0) {
                        fbxDesiredClipKeyRef.current = weightedAvailable[Math.floor(Math.random() * weightedAvailable.length)];
                        fbxClipStartTimeRef.current = t;
                    }
                }
            }

            const desiredKey = fbxDesiredClipKeyRef.current;
            const clip = desiredKey ? clips[desiredKey] : null;
            const effectiveKey = fbxDesiredClipKeyRef.current;
            const effectiveClip = effectiveKey ? clips[effectiveKey] : null;

            if (effectiveClip) {
                const currentAction = fbxCurrentActionRef.current;
                const currentClip = currentAction?.getClip();
                const isSitTransition = effectiveKey === 'sitting_drinking' && !isAgentZeroActive && !agentZeroDidSitTransitionRef.current;
                if (currentClip !== effectiveClip) {
                    const action = mixer.clipAction(effectiveClip);
                    action.setLoop(isSitTransition ? THREE.LoopOnce : THREE.LoopRepeat, isSitTransition ? 0 : Infinity);
                    action.clampWhenFinished = true;
                    if (currentAction) {
                        currentAction.fadeOut(CROSSFADE_DURATION);
                        action.reset().fadeIn(CROSSFADE_DURATION).play();
                    } else {
                        action.play();
                    }
                    fbxCurrentActionRef.current = action;
                }
            }
            mixer.update(delta);

            // After mixer update: if sitting_drinking (transition) just finished, switch to sitting_rubbing_arm (only when user requested sit, not agent mode)
            const nowAction = fbxCurrentActionRef.current;
            const nowClip = nowAction?.getClip();
            if (nowClip && !isAgentZeroActive && !agentZeroDidSitTransitionRef.current && clips['sitting_drinking'] && nowClip === clips['sitting_drinking'] && nowAction.time >= nowClip.duration - 0.02) {
                agentZeroDidSitTransitionRef.current = true;
                fbxDesiredClipKeyRef.current = clips['sitting_rubbing_arm'] ? 'sitting_rubbing_arm' : effectiveKey || 'dwarf_idle';
            }
            const perspectiveCamera = camera as THREE.PerspectiveCamera;
            if (perspectiveCamera.isPerspectiveCamera) {
                perspectiveCamera.position.z = THREE.MathUtils.lerp(
                    perspectiveCamera.position.z,
                    targetZRef.current,
                    delta * 3
                );
            }
            return;
        }

        const vrm = vrmRef.current;
        if (!vrm || !vrm.humanoid) return;

        timeRef.current += delta;
        const t = timeRef.current;

        // Always apply rest pose to ensure proper base positioning
        initializeRestPose(vrm);

        // Smooth camera zoom
        const perspectiveCamera = camera as THREE.PerspectiveCamera;
        if (perspectiveCamera.isPerspectiveCamera) {
            perspectiveCamera.position.z = THREE.MathUtils.lerp(
                perspectiveCamera.position.z,
                targetZRef.current,
                delta * 3
            );
        }

        const animState = animationStateRef.current;
        const currentMood = active ? expression : idleMood;
        const moodProfile = getMotionProfile(currentMood);

        // Handle gesture trigger
        if (gestureRef.current !== 'none' && activeGestureRef.current === 'none') {
            const g = gestureRef.current;
            activeGestureRef.current = g;
            gestureProgressRef.current = 0;
            const d = (g === 'wave' && fbxWaveClipRef.current?.duration != null)
                ? Math.max(1.2, Math.min(4, fbxWaveClipRef.current.duration))
                : getGestureDuration(g);
            gestureDurationRef.current = d;
            gestureRef.current = 'none';
        }

        let activeGesture = activeGestureRef.current;
        let gestureProgress = 0;
        let gestureJumpOffset = 0;

        if (activeGesture !== 'none') {
            gestureProgressRef.current += delta;
            gestureProgress = Math.min(1, gestureProgressRef.current / gestureDurationRef.current);
            if (activeGesture === 'excited') {
                gestureJumpOffset = Math.sin(gestureProgress * Math.PI) * 0.12 * moodProfile.bounce;
            }
        }

        // Showcase sequence (first moments feel lively with Disney-level variety)
        const showcaseElapsed = showcaseStartRef.current !== null ? t - showcaseStartRef.current : 0;
        const inShowcase = !active && animState === 'idle' && showcaseStartRef.current !== null && showcaseElapsed < SHOWCASE_DURATION;
        type ShowcaseActionType = 'walk' | 'run' | 'jump' | 'spin' | 'gesture' | 'wander' | 'sit' | 'sleep' | 'dance' | 'stretch' | 'fly' | 'pirouette' | 'float';
        let showcaseAction: ShowcaseActionType | null = null;
        let showcaseProgress = 0;
        let showcaseGesture: GestureType | null = null;

        if (inShowcase) {
            // In-place only: no walk, run, or wander so avatar stays in frame
            const segments: { duration: number; action: ShowcaseActionType; gesture?: GestureType }[] = [
                { duration: 2.0, action: 'gesture', gesture: 'stretch' },
                { duration: 1.6, action: 'gesture', gesture: 'wave' },
                { duration: 2.0, action: 'gesture', gesture: 'curtsy' },
                { duration: 2.0, action: 'gesture', gesture: 'heart_hands' },
                { duration: 2.0, action: 'gesture', gesture: 'blow_kiss' },
                { duration: 2.2, action: 'gesture', gesture: 'ballet_pose' },
            ];

            let elapsed = showcaseElapsed;
            for (const segment of segments) {
                if (elapsed <= segment.duration) {
                    showcaseAction = segment.action;
                    showcaseProgress = segment.duration > 0 ? elapsed / segment.duration : 0;
                    showcaseGesture = segment.gesture || null;
                    break;
                }
                elapsed -= segment.duration;
            }
        }

        // Movement targeting - NOW WITH FULL 3D WORLD MOVEMENT
        const targetPosition = targetPositionRef.current;

        let shouldWalk = false;
        let shouldRun = false;
        let shouldSit = false;
        let shouldSleep = false;
        let shouldDance = false;
        let shouldFly = false;
        let shouldLieDown = false;
        let shouldCrawl = false;
        let spinOffset = 0;
        let jumpOffset = 0;
        let targetY = FLOOR_Y;

        const cameraDir = tempVecRef.current;
        camera.getWorldDirection(cameraDir);

        // Check if external position was set
        const hasExternalTarget = targetWorldPosRef.current.lengthSq() > 0.001;
        if (hasExternalTarget) {
            targetPosition.copy(targetWorldPosRef.current);
            targetPosition.y = FLOOR_Y;
            // Clear external target after reading
            targetWorldPosRef.current.set(0, 0, 0);
        }

        const followWalkPath = (speed: number) => {
            const path = walkPathRef.current;
            if (path.length < 2) return;
            walkPathProgressRef.current = (walkPathProgressRef.current + delta * speed) % path.length;
            const index = Math.floor(walkPathProgressRef.current);
            const nextIndex = (index + 1) % path.length;
            const segmentT = walkPathProgressRef.current - index;
            const easedT = smoothStep01(segmentT);
            targetPosition.lerpVectors(path[index], path[nextIndex], easedT);
        };

        // Handle different animation states
        if (animState === 'approaching') {
            shouldWalk = true;
            // Move CLOSER to camera (decrease Z, come forward)
            const approachDist = Math.max(MAX_Z, avatarDistanceRef.current - 0.5);
            avatarDistanceRef.current = approachDist;
            targetPosition.x = 0;
            targetPosition.z = approachDist;
        } else if (animState === 'retreating') {
            shouldWalk = true;
            // Move AWAY from camera (increase Z, go backward)
            const retreatDist = Math.min(MIN_Z, avatarDistanceRef.current + 0.5);
            avatarDistanceRef.current = retreatDist;
            targetPosition.x = 0;
            targetPosition.z = retreatDist;
        } else if (animState === 'running' || (inShowcase && showcaseAction === 'run')) {
            shouldRun = true;
            // Run along the plaza path (no random flying around)
            followWalkPath(1.5);
        } else if (animState === 'walking' || (inShowcase && (showcaseAction === 'walk' || showcaseAction === 'wander'))) {
            shouldWalk = true;
            // Walk along a smooth loop for a purposeful stroll
            followWalkPath(0.9);
        } else if (animState === 'flying') {
            shouldFly = true;
            // Flying - soar through the air!
            flyHeightRef.current = THREE.MathUtils.lerp(flyHeightRef.current, 1.5, delta * 2);
            targetY = FLOOR_Y + flyHeightRef.current;

            // Fly in graceful arcs
            const flyAngle = t * 0.5 + roamSeedRef.current;
            const flyRadius = 2;
            targetPosition.x = Math.sin(flyAngle) * flyRadius;
            targetPosition.z = Math.cos(flyAngle) * flyRadius - 2;
        } else if (animState === 'lying_down') {
            shouldLieDown = true;
            targetY = FLOOR_Y - 0.6;
        } else if (animState === 'crawling') {
            shouldCrawl = true;
            const crawlAngle = t * 0.2;
            targetPosition.x = Math.sin(crawlAngle) * 1;
            targetPosition.z = Math.cos(crawlAngle) * 1;
            targetY = FLOOR_Y - 0.3;
        } else if (animState === 'sitting_floor' || (inShowcase && showcaseAction === 'sit')) {
            shouldSit = true;
            targetY = FLOOR_Y - 0.35;
        } else if (animState === 'sleeping' || (inShowcase && showcaseAction === 'sleep')) {
            shouldSleep = true;
            targetY = FLOOR_Y - 0.55;
        } else if (animState === 'floating') {
            // Gentle floating - like underwater or zero-g
            shouldFly = true;
            flyHeightRef.current = THREE.MathUtils.lerp(flyHeightRef.current, 0.5 + Math.sin(t * 0.5) * 0.3, delta);
            targetY = FLOOR_Y + flyHeightRef.current;
        } else if (animState === 'dancing' || (inShowcase && showcaseAction === 'dance')) {
            shouldDance = true;
        } else if (idleActivityRef.current === 'wander') {
            shouldWalk = true;
            followWalkPath(0.6);
        } else {
            // Return to center when idle
            targetPosition.x = THREE.MathUtils.lerp(targetPosition.x, 0, delta * 0.8);
            targetPosition.z = THREE.MathUtils.lerp(targetPosition.z, 0, delta * 0.8);
            flyHeightRef.current = THREE.MathUtils.lerp(flyHeightRef.current, 0, delta * 3);
        }

        targetPosition.y = targetY;

        if (inShowcase && showcaseAction === 'pirouette') {
            spinOffset = showcaseProgress * Math.PI * 6; // 3 full spins
        }
        if (inShowcase && showcaseAction === 'float') {
            shouldFly = true;
            flyHeightRef.current = 0.3 + Math.sin(t * 2) * 0.1;
            targetPosition.y = FLOOR_Y + flyHeightRef.current;
        }

        // Update current position ref for next frame calculations
        if (vrm.scene) {
            currentPositionRef.current.copy(vrm.scene.position);
        }

        if (inShowcase && showcaseAction === 'jump') {
            jumpOffset += Math.sin(showcaseProgress * Math.PI) * 0.22 * moodProfile.bounce;
        }
        if (inShowcase && showcaseAction === 'spin') {
            spinOffset = showcaseProgress * Math.PI * 3; // Full spins
        }
        if (inShowcase && showcaseAction === 'stretch') {
            // Stretch handled in gesture
        }

        jumpOffset += gestureJumpOffset;

        // Walk/run/fly cycle and blend
        const isMoving = shouldWalk || shouldRun || shouldCrawl;
        const moveSpeed = shouldRun ? 2.1 : shouldCrawl ? 0.9 : 1.25;
        if (isMoving) {
            walkCycleRef.current += delta * moveSpeed * moodProfile.walkSpeed;
        } else if (shouldDance) {
            walkCycleRef.current += delta * 1.8; // Dance rhythm
        } else if (shouldFly) {
            walkCycleRef.current += delta * 0.5; // Slow graceful flying cycle
        } else {
            walkCycleRef.current += delta * 0.2;
        }

        walkBlendRef.current = THREE.MathUtils.lerp(walkBlendRef.current, isMoving ? 1 : 0, delta * 3);
        flyBlendRef.current = THREE.MathUtils.lerp(flyBlendRef.current, shouldFly ? 1 : 0, delta * 2);
        const walkBlend = walkBlendRef.current;
        const flyBlend = flyBlendRef.current;
        const walkPhase = walkCycleRef.current * Math.PI * 2;
        const walkBob = isMoving
            ? (Math.abs(Math.sin(walkPhase)) * (shouldRun ? 0.045 : 0.025) + Math.sin(walkPhase * 2) * 0.01) * moodProfile.walkAmp
            : 0;
        const flyBob = shouldFly ? Math.sin(t * 2) * 0.05 : 0;

        // Smooth position update - PHYSICS-BASED for more natural movement
        const positionLerpSpeed = shouldFly ? 2 : shouldSit || shouldSleep || shouldLieDown ? 1.5 : shouldRun ? 4 : 2.5;

        // Calculate velocity for momentum-based movement
        const targetVelocity = tempVec2Ref.current.copy(targetPosition).sub(vrm.scene.position).multiplyScalar(positionLerpSpeed);
        velocityRef.current.lerp(targetVelocity, delta * 5);

        // Apply velocity with damping
        vrm.scene.position.x = THREE.MathUtils.lerp(vrm.scene.position.x, targetPosition.x, delta * positionLerpSpeed);
        vrm.scene.position.z = THREE.MathUtils.lerp(vrm.scene.position.z, targetPosition.z, delta * positionLerpSpeed);
        vrm.scene.position.y = THREE.MathUtils.lerp(vrm.scene.position.y, targetPosition.y + jumpOffset + walkBob + flyBob, delta * 4);

        // Clamp to world bounds
        vrm.scene.position.x = THREE.MathUtils.clamp(vrm.scene.position.x, WORLD_BOUNDS.minX, WORLD_BOUNDS.maxX);
        vrm.scene.position.z = THREE.MathUtils.clamp(vrm.scene.position.z, WORLD_BOUNDS.minZ, WORLD_BOUNDS.maxZ);

        // Update avatar position ref for spotlight tracking
        avatarPositionRef.current.copy(vrm.scene.position);

        // Body facing - ALWAYS face camera when not moving, otherwise face movement direction
        const moveVec = tempVec2Ref.current;
        moveVec.set(targetPosition.x - vrm.scene.position.x, 0, targetPosition.z - vrm.scene.position.z);
        const hasMovement = isMoving && moveVec.lengthSq() > 0.0004;
        let desiredYaw: number;

        if (shouldSleep) {
            // When sleeping, lie sideways toward camera
            const toCamera = moveVec.copy(camera.position).sub(vrm.scene.position).normalize();
            desiredYaw = Math.atan2(toCamera.x, toCamera.z) + facingOffsetRef.current + Math.PI / 2;
        } else if (hasMovement && !shouldDance) {
            desiredYaw = Math.atan2(moveVec.x, moveVec.z) + facingOffsetRef.current;
        } else {
            // ALWAYS face the camera when idle/sitting/dancing
            const toCamera = moveVec.copy(camera.position).sub(vrm.scene.position).normalize();
            desiredYaw = Math.atan2(toCamera.x, toCamera.z) + facingOffsetRef.current;
        }
        desiredYaw += spinOffset;
        vrm.scene.rotation.y = lerpAngle(vrm.scene.rotation.y, desiredYaw, delta * 4);

        // === WALKING/RUNNING ANIMATION ===
        // Skip procedural walking when FBX is driving the skeleton
        if (walkBlend > 0.01 && !fbxDrivingSkeletonRef.current) {
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftFoot = vrm.humanoid.getNormalizedBoneNode('leftFoot');
            const rightFoot = vrm.humanoid.getNormalizedBoneNode('rightFoot');
            const leftToes = vrm.humanoid.getNormalizedBoneNode('leftToes');
            const rightToes = vrm.humanoid.getNormalizedBoneNode('rightToes');
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');
            const leftShoulder = vrm.humanoid.getNormalizedBoneNode('leftShoulder');
            const rightShoulder = vrm.humanoid.getNormalizedBoneNode('rightShoulder');

            const runMult = shouldRun ? 1.4 : 1.0;
            const leftPhase = walkPhase;
            const rightPhase = walkPhase + Math.PI;
            const leftU = (Math.sin(leftPhase) + 1) / 2;
            const rightU = (Math.sin(rightPhase) + 1) / 2;
            const leftSwing = easeInOutCubic(leftU) * 2 - 1;
            const rightSwing = easeInOutCubic(rightU) * 2 - 1;
            const leftLift = Math.max(0, leftSwing);
            const rightLift = Math.max(0, rightSwing);
            const leftPlant = Math.max(0, -leftSwing);
            const rightPlant = Math.max(0, -rightSwing);
            const leftToe = Math.pow(leftLift, 1.4);
            const rightToe = Math.pow(rightLift, 1.4);

            const stride = 0.6 * moodProfile.walkAmp * walkBlend * runMult;
            const kneeLift = 0.9 * moodProfile.walkAmp * walkBlend * runMult;
            const footLift = 0.4 * moodProfile.walkAmp * walkBlend * runMult;
            const armSwing = (shouldRun ? 0.9 : 0.6) * moodProfile.walkAmp * walkBlend;
            const sway = Math.sin(walkPhase) * 0.07 * moodProfile.walkAmp * walkBlend * runMult;
            const twist = Math.cos(walkPhase) * 0.07 * moodProfile.walkAmp * walkBlend * runMult;
            const hipDrop = (rightLift - leftLift) * 0.06 * moodProfile.walkAmp * walkBlend;
            const forwardLean = shouldRun ? 0.18 : 0.08 + Math.abs(leftSwing) * 0.05;
            const lerpSpeed = shouldRun ? 12 : 8;

            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, leftSwing * stride + leftLift * 0.2, delta * lerpSpeed);
                leftLeg.rotation.z = THREE.MathUtils.lerp(leftLeg.rotation.z, -sway * 0.9, delta * 6);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, rightSwing * stride + rightLift * 0.2, delta * lerpSpeed);
                rightLeg.rotation.z = THREE.MathUtils.lerp(rightLeg.rotation.z, sway * 0.9, delta * 6);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, leftLift * kneeLift + leftPlant * 0.1, delta * lerpSpeed);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, rightLift * kneeLift + rightPlant * 0.1, delta * lerpSpeed);
            }
            if (leftFoot) {
                leftFoot.rotation.x = THREE.MathUtils.lerp(leftFoot.rotation.x, leftLift * footLift - leftPlant * 0.25, delta * lerpSpeed);
                leftFoot.rotation.z = THREE.MathUtils.lerp(leftFoot.rotation.z, -sway * 0.7, delta * 6);
            }
            if (rightFoot) {
                rightFoot.rotation.x = THREE.MathUtils.lerp(rightFoot.rotation.x, rightLift * footLift - rightPlant * 0.25, delta * lerpSpeed);
                rightFoot.rotation.z = THREE.MathUtils.lerp(rightFoot.rotation.z, sway * 0.7, delta * 6);
            }
            if (leftToes) {
                leftToes.rotation.x = THREE.MathUtils.lerp(leftToes.rotation.x, leftToe * 0.5, delta * lerpSpeed);
            }
            if (rightToes) {
                rightToes.rotation.x = THREE.MathUtils.lerp(rightToes.rotation.x, rightToe * 0.5, delta * lerpSpeed);
            }

            if (hips) {
                hips.rotation.z = THREE.MathUtils.lerp(hips.rotation.z, sway * 1.1 + hipDrop, delta * 6);
                hips.rotation.y = THREE.MathUtils.lerp(hips.rotation.y, twist * 0.8, delta * 6);
                hips.rotation.x = THREE.MathUtils.lerp(hips.rotation.x, forwardLean * 0.4, delta * 6);
            }
            if (spine) {
                spine.rotation.y = THREE.MathUtils.lerp(spine.rotation.y, twist, delta * 6);
                spine.rotation.z = THREE.MathUtils.lerp(spine.rotation.z, -sway * 0.8, delta * 6);
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, REST_POSE.spine.x + forwardLean, delta * 6);
            }
            if (chest) {
                chest.rotation.y = THREE.MathUtils.lerp(chest.rotation.y, -twist * 0.7, delta * 6);
                chest.rotation.z = THREE.MathUtils.lerp(chest.rotation.z, sway * 0.6, delta * 6);
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, REST_POSE.chest.x - Math.abs(leftSwing) * 0.05, delta * 6);
            }

            if (leftShoulder) {
                leftShoulder.rotation.z = THREE.MathUtils.lerp(leftShoulder.rotation.z, -sway * 0.8, delta * 6);
            }
            if (rightShoulder) {
                rightShoulder.rotation.z = THREE.MathUtils.lerp(rightShoulder.rotation.z, sway * 0.8, delta * 6);
            }

            if (leftArm) {
                const armX = rightSwing * armSwing;
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, REST_POSE.leftUpperArm.x + armX, delta * 8);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, REST_POSE.leftUpperArm.z + (shouldRun ? 0.22 : 0.1) + sway * 0.45, delta * 8);
            }
            if (rightArm) {
                const armX = leftSwing * armSwing;
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, REST_POSE.rightUpperArm.x + armX, delta * 8);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, REST_POSE.rightUpperArm.z - (shouldRun ? 0.22 : 0.1) - sway * 0.45, delta * 8);
            }
            if (leftForearm) {
                const elbowBend = -Math.abs(rightSwing) * (shouldRun ? 0.7 : 0.35) - 0.2;
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, REST_POSE.leftLowerArm.z + elbowBend, delta * 8);
                leftForearm.rotation.x = THREE.MathUtils.lerp(leftForearm.rotation.x, -rightSwing * 0.15, delta * 8);
            }
            if (rightForearm) {
                const elbowBend = Math.abs(leftSwing) * (shouldRun ? 0.7 : 0.35) + 0.2;
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, REST_POSE.rightLowerArm.z + elbowBend, delta * 8);
                rightForearm.rotation.x = THREE.MathUtils.lerp(rightForearm.rotation.x, leftSwing * 0.15, delta * 8);
            }
            if (leftHand) {
                leftHand.rotation.x = THREE.MathUtils.lerp(leftHand.rotation.x, -rightSwing * 0.2, delta * 8);
                leftHand.rotation.y = THREE.MathUtils.lerp(leftHand.rotation.y, sway * 0.4, delta * 8);
                leftHand.rotation.z = THREE.MathUtils.lerp(leftHand.rotation.z, -0.1 + Math.sin(walkPhase + Math.PI / 2) * 0.1, delta * 8);
            }
            if (rightHand) {
                rightHand.rotation.x = THREE.MathUtils.lerp(rightHand.rotation.x, leftSwing * 0.2, delta * 8);
                rightHand.rotation.y = THREE.MathUtils.lerp(rightHand.rotation.y, -sway * 0.4, delta * 8);
                rightHand.rotation.z = THREE.MathUtils.lerp(rightHand.rotation.z, 0.1 - Math.sin(walkPhase + Math.PI / 2) * 0.1, delta * 8);
            }

            if (neck) {
                neck.rotation.y = THREE.MathUtils.lerp(neck.rotation.y, twist * 0.6, delta * 6);
                neck.rotation.x = THREE.MathUtils.lerp(neck.rotation.x, Math.sin(walkPhase * 2) * 0.02, delta * 6);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, Math.sin(walkPhase * 2) * 0.05 * walkBlend - forwardLean * 0.2, delta * 6);
                head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, Math.sin(walkPhase) * 0.06 * walkBlend, delta * 6);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, sway * 0.2, delta * 6);
            }
        }

        // === SITTING ON FLOOR ANIMATION ===
        // Skip procedural sitting when FBX is driving the skeleton
        if (shouldSit && !fbxDrivingSkeletonRef.current) {
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');

            const sitLerp = delta * 3;
            const breathe = Math.sin(t * 1.2) * 0.02;
            const sway = Math.sin(t * 0.5) * 0.03;

            // Legs crossed/bent
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, -1.4, sitLerp);
                leftLeg.rotation.z = THREE.MathUtils.lerp(leftLeg.rotation.z, 0.3, sitLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, -1.4, sitLerp);
                rightLeg.rotation.z = THREE.MathUtils.lerp(rightLeg.rotation.z, -0.3, sitLerp);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, 1.8, sitLerp);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, 1.8, sitLerp);
            }

            // Relaxed upper body
            if (hips) {
                hips.rotation.x = THREE.MathUtils.lerp(hips.rotation.x, 0.2, sitLerp);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, -0.1 + breathe, sitLerp);
                spine.rotation.z = THREE.MathUtils.lerp(spine.rotation.z, sway, sitLerp);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, -0.05, sitLerp);
            }
            if (neck) {
                neck.rotation.x = THREE.MathUtils.lerp(neck.rotation.x, 0.1, sitLerp);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, Math.sin(t * 0.3) * 0.05, sitLerp);
                head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, Math.sin(t * 0.2) * 0.08, sitLerp);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, Math.sin(t * 0.25) * 0.04, sitLerp);
            }

            // Arms resting on knees
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, 0.3, sitLerp);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, -0.8, sitLerp);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, 0.3, sitLerp);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, 0.8, sitLerp);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, -0.6, sitLerp);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, 0.6, sitLerp);
            }
        }

        // === SLEEPING ANIMATION ===
        // Skip procedural sleeping when FBX is driving the skeleton
        if (shouldSleep && !fbxDrivingSkeletonRef.current) {
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');

            const sleepLerp = delta * 2;
            const breathe = Math.sin(t * 0.8) * 0.015;

            // Lying on side
            vrm.scene.rotation.z = THREE.MathUtils.lerp(vrm.scene.rotation.z, Math.PI / 2 * 0.85, sleepLerp);

            // Legs slightly curled
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, -0.4, sleepLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, -0.6, sleepLerp);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, 0.5, sleepLerp);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, 0.8, sleepLerp);
            }

            // Relaxed torso with breathing
            if (hips) {
                hips.rotation.x = THREE.MathUtils.lerp(hips.rotation.x, breathe, sleepLerp);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, breathe * 1.5, sleepLerp);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, breathe * 2, sleepLerp);
            }
            if (neck) {
                neck.rotation.z = THREE.MathUtils.lerp(neck.rotation.z, 0.1, sleepLerp);
            }
            if (head) {
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, 0.15, sleepLerp);
            }

            // One arm under head like a pillow
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, -0.8, sleepLerp);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, 0.5, sleepLerp);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, -1.2, sleepLerp);
                leftForearm.rotation.x = THREE.MathUtils.lerp(leftForearm.rotation.x, 0.3, sleepLerp);
            }
            // Other arm relaxed
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, 0.1, sleepLerp);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, 0.6, sleepLerp);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, 0.3, sleepLerp);
            }
        } else {
            // Reset rotation when not sleeping
            vrm.scene.rotation.z = THREE.MathUtils.lerp(vrm.scene.rotation.z, 0, delta * 3);
        }

        // === DANCING ANIMATION ===
        // Skip procedural dancing when FBX is driving the skeleton (FBX has dance animations)
        if (shouldDance && !fbxDrivingSkeletonRef.current) {
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');

            const danceLerp = delta * 6;
            const beat = walkPhase; // Use walk cycle as dance beat
            const bounce = Math.abs(Math.sin(beat)) * 0.06;
            const hipSway = Math.sin(beat) * 0.15;
            const twist = Math.sin(beat * 0.5) * 0.12;
            const armWave = Math.sin(beat + Math.PI / 4) * 0.5;

            // Bouncy legs
            if (leftLeg) {
                leftLeg.rotation.z = THREE.MathUtils.lerp(leftLeg.rotation.z, hipSway * 0.3, danceLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.z = THREE.MathUtils.lerp(rightLeg.rotation.z, -hipSway * 0.3, danceLerp);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, bounce * 2, danceLerp);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, bounce * 2, danceLerp);
            }

            // Hip sway and bounce
            vrm.scene.position.y = THREE.MathUtils.lerp(vrm.scene.position.y, FLOOR_Y + bounce, delta * 10);
            if (hips) {
                hips.rotation.z = THREE.MathUtils.lerp(hips.rotation.z, hipSway, danceLerp);
                hips.rotation.y = THREE.MathUtils.lerp(hips.rotation.y, twist * 0.5, danceLerp);
            }
            if (spine) {
                spine.rotation.z = THREE.MathUtils.lerp(spine.rotation.z, -hipSway * 0.6, danceLerp);
                spine.rotation.y = THREE.MathUtils.lerp(spine.rotation.y, twist, danceLerp);
            }
            if (chest) {
                chest.rotation.z = THREE.MathUtils.lerp(chest.rotation.z, hipSway * 0.4, danceLerp);
                chest.rotation.y = THREE.MathUtils.lerp(chest.rotation.y, -twist * 0.8, danceLerp);
            }
            if (neck) {
                neck.rotation.y = THREE.MathUtils.lerp(neck.rotation.y, twist * 0.6, danceLerp);
            }
            if (head) {
                head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, Math.sin(beat * 2) * 0.1, danceLerp);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, Math.sin(beat) * 0.08, danceLerp);
            }

            // Waving arms
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, armWave * 0.4, danceLerp);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, REST_POSE.leftUpperArm.z + Math.sin(beat) * 0.4, danceLerp);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, -armWave * 0.4, danceLerp);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, REST_POSE.rightUpperArm.z - Math.sin(beat + Math.PI) * 0.4, danceLerp);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, REST_POSE.leftLowerArm.z - Math.abs(Math.sin(beat)) * 0.5, danceLerp);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, REST_POSE.rightLowerArm.z + Math.abs(Math.sin(beat + Math.PI)) * 0.5, danceLerp);
            }
            if (leftHand) {
                leftHand.rotation.z = THREE.MathUtils.lerp(leftHand.rotation.z, Math.sin(beat * 2) * 0.3, danceLerp);
            }
            if (rightHand) {
                rightHand.rotation.z = THREE.MathUtils.lerp(rightHand.rotation.z, -Math.sin(beat * 2) * 0.3, danceLerp);
            }
        }

        // === FLYING ANIMATION - Disney Superhero Style ===
        // Skip procedural flying when FBX is driving the skeleton
        if (flyBlend > 0.01 && !fbxDrivingSkeletonRef.current) {
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftFoot = vrm.humanoid.getNormalizedBoneNode('leftFoot');
            const rightFoot = vrm.humanoid.getNormalizedBoneNode('rightFoot');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');

            const flyLerp = delta * 4;
            const flyWave = Math.sin(t * 1.5) * 0.1;
            const flyTilt = Math.sin(t * 0.8) * 0.05;

            // Body tilts forward like Superman
            if (hips) {
                hips.rotation.x = THREE.MathUtils.lerp(hips.rotation.x, -0.3 * flyBlend, flyLerp);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, FLYING_POSE.spine.x * flyBlend, flyLerp);
                spine.rotation.z = THREE.MathUtils.lerp(spine.rotation.z, flyTilt * flyBlend, flyLerp);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, FLYING_POSE.chest.x * flyBlend, flyLerp);
            }
            if (neck) {
                neck.rotation.x = THREE.MathUtils.lerp(neck.rotation.x, 0.15 * flyBlend, flyLerp);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, FLYING_POSE.head.x * flyBlend, flyLerp);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, flyWave * 0.5 * flyBlend, flyLerp);
            }

            // Arms stretched out like flying
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, FLYING_POSE.leftUpperArm.x * flyBlend, flyLerp);
                leftArm.rotation.y = THREE.MathUtils.lerp(leftArm.rotation.y, FLYING_POSE.leftUpperArm.y * flyBlend, flyLerp);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, FLYING_POSE.leftUpperArm.z * flyBlend + REST_POSE.leftUpperArm.z * (1 - flyBlend), flyLerp);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, FLYING_POSE.rightUpperArm.x * flyBlend, flyLerp);
                rightArm.rotation.y = THREE.MathUtils.lerp(rightArm.rotation.y, FLYING_POSE.rightUpperArm.y * flyBlend, flyLerp);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, FLYING_POSE.rightUpperArm.z * flyBlend + REST_POSE.rightUpperArm.z * (1 - flyBlend), flyLerp);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, FLYING_POSE.leftLowerArm.z * flyBlend, flyLerp);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, FLYING_POSE.rightLowerArm.z * flyBlend, flyLerp);
            }
            if (leftHand) {
                leftHand.rotation.z = THREE.MathUtils.lerp(leftHand.rotation.z, flyWave * 0.3 * flyBlend, flyLerp);
            }
            if (rightHand) {
                rightHand.rotation.z = THREE.MathUtils.lerp(rightHand.rotation.z, -flyWave * 0.3 * flyBlend, flyLerp);
            }

            // Legs trail behind gracefully
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, FLYING_POSE.leftUpperLeg.x * flyBlend + flyWave * 0.2, flyLerp);
                leftLeg.rotation.z = THREE.MathUtils.lerp(leftLeg.rotation.z, FLYING_POSE.leftUpperLeg.z * flyBlend, flyLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, FLYING_POSE.rightUpperLeg.x * flyBlend - flyWave * 0.2, flyLerp);
                rightLeg.rotation.z = THREE.MathUtils.lerp(rightLeg.rotation.z, FLYING_POSE.rightUpperLeg.z * flyBlend, flyLerp);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, FLYING_POSE.leftLowerLeg.x * flyBlend, flyLerp);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, FLYING_POSE.rightLowerLeg.x * flyBlend, flyLerp);
            }
            if (leftFoot) {
                leftFoot.rotation.x = THREE.MathUtils.lerp(leftFoot.rotation.x, -0.3 * flyBlend, flyLerp);
            }
            if (rightFoot) {
                rightFoot.rotation.x = THREE.MathUtils.lerp(rightFoot.rotation.x, -0.3 * flyBlend, flyLerp);
            }
        }

        // === LYING DOWN ANIMATION (flat on back) ===
        // Skip procedural lying down when FBX is driving the skeleton
        if (shouldLieDown && !fbxDrivingSkeletonRef.current) {
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');

            const lyingLerp = delta * 2;
            const breathe = Math.sin(t * 0.8) * 0.02;

            // Rotate to lie flat
            vrm.scene.rotation.x = THREE.MathUtils.lerp(vrm.scene.rotation.x, Math.PI / 2, lyingLerp);

            // Relaxed pose
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, breathe, lyingLerp);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, breathe * 1.5, lyingLerp);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, 0.1, lyingLerp);
            }
            if (leftArm) {
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, -0.5, lyingLerp);
            }
            if (rightArm) {
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, 0.5, lyingLerp);
            }
            if (leftLeg) {
                leftLeg.rotation.z = THREE.MathUtils.lerp(leftLeg.rotation.z, 0.1, lyingLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.z = THREE.MathUtils.lerp(rightLeg.rotation.z, -0.1, lyingLerp);
            }
        } else if (!shouldSleep) {
            // Reset lying rotation
            vrm.scene.rotation.x = THREE.MathUtils.lerp(vrm.scene.rotation.x, 0, delta * 3);
        }

        // === CRAWLING ANIMATION ===
        // Skip procedural crawling when FBX is driving the skeleton
        if (shouldCrawl && !fbxDrivingSkeletonRef.current) {
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');

            const crawlLerp = delta * 4;
            const crawlPhase = walkPhase;
            const leftCrawl = Math.sin(crawlPhase);
            const rightCrawl = Math.sin(crawlPhase + Math.PI);

            // Body low to ground
            if (hips) {
                hips.rotation.x = THREE.MathUtils.lerp(hips.rotation.x, CRAWLING_POSE.hips.x, crawlLerp);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, CRAWLING_POSE.spine.x, crawlLerp);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, CRAWLING_POSE.chest.x, crawlLerp);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, CRAWLING_POSE.head.x, crawlLerp);
            }

            // Arms reach forward alternately
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, CRAWLING_POSE.leftUpperArm.x + leftCrawl * 0.3, crawlLerp);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, CRAWLING_POSE.leftUpperArm.z, crawlLerp);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, CRAWLING_POSE.rightUpperArm.x + rightCrawl * 0.3, crawlLerp);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, CRAWLING_POSE.rightUpperArm.z, crawlLerp);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, CRAWLING_POSE.leftLowerArm.z, crawlLerp);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, CRAWLING_POSE.rightLowerArm.z, crawlLerp);
            }

            // Legs move opposite to arms
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, -0.8 + rightCrawl * 0.3, crawlLerp);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, -0.8 + leftCrawl * 0.3, crawlLerp);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(leftKnee.rotation.x, 1.2, crawlLerp);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(rightKnee.rotation.x, 1.2, crawlLerp);
            }
        }

        // === IDLE ANIMATION (complex full body) ===
        // Skip procedural idle when FBX is driving the skeleton
        if (!shouldWalk && !fbxDrivingSkeletonRef.current) {
            const phase = idlePhaseRef.current;
            const idleSpeed = moodProfile.idleSpeed;
            const idleAmp = moodProfile.idleAmp;

            const breath = (Math.sin(t * 1.4 * idleSpeed) + 1) * 0.5;
            vrm.scene.scale.setScalar(1 + breath * 0.008 * idleAmp);

            const sway = Math.sin(t * 0.6 * idleSpeed + phase) * 0.03 * idleAmp;
            const lean = Math.sin(t * 0.4 * idleSpeed + phase) * 0.02 * idleAmp;
            const twist = Math.sin(t * 0.5 * idleSpeed) * 0.03 * idleAmp;
            const shoulderRoll = Math.sin(t * 0.7 * idleSpeed + phase) * 0.05 * idleAmp;
            const armSwayX = Math.sin(t * 0.9 * idleSpeed + phase) * 0.07 * idleAmp;
            const armSwayZ = Math.sin(t * 0.7 * idleSpeed) * 0.04 * idleAmp;
            const armReact = armSwayX * 0.12 + armSwayZ * 0.08;

            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const neck = vrm.humanoid.getNormalizedBoneNode('neck');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftFoot = vrm.humanoid.getNormalizedBoneNode('leftFoot');
            const rightFoot = vrm.humanoid.getNormalizedBoneNode('rightFoot');

            if (spine) {
                spine.rotation.z = THREE.MathUtils.lerp(spine.rotation.z, sway + armReact * 0.5, delta * 2.5);
                spine.rotation.y = THREE.MathUtils.lerp(spine.rotation.y, twist, delta * 2);
                spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, REST_POSE.spine.x + lean, delta * 2.5);
            }
            if (chest) {
                chest.rotation.z = THREE.MathUtils.lerp(chest.rotation.z, -sway * 0.7 - armReact * 0.4, delta * 2.5);
                chest.rotation.y = THREE.MathUtils.lerp(chest.rotation.y, -twist * 0.6, delta * 2);
                chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, REST_POSE.chest.x - lean * 0.6, delta * 2.5);
            }
            if (hips) {
                hips.rotation.z = THREE.MathUtils.lerp(hips.rotation.z, -sway * 0.6, delta * 2.5);
                hips.rotation.y = THREE.MathUtils.lerp(hips.rotation.y, twist * 0.4, delta * 2.5);
            }
            if (neck) {
                neck.rotation.y = THREE.MathUtils.lerp(neck.rotation.y, twist * 0.5, delta * 2.5);
                neck.rotation.z = THREE.MathUtils.lerp(neck.rotation.z, shoulderRoll * 0.4, delta * 2.5);
            }
            if (head) {
                const headYaw = Math.sin(t * 0.3 * idleSpeed + phase) * 0.08 * idleAmp;
                const headPitch = Math.sin(t * 0.25 * idleSpeed + phase) * 0.05 * idleAmp;
                const headTilt = Math.sin(t * 0.2 * idleSpeed) * 0.04 * idleAmp;
                head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, headYaw, delta * 2);
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, headPitch, delta * 2);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, headTilt, delta * 1.5);
            }

            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, REST_POSE.leftUpperArm.x + armSwayX, delta * 3);
                leftArm.rotation.z = THREE.MathUtils.lerp(leftArm.rotation.z, REST_POSE.leftUpperArm.z + armSwayZ + shoulderRoll * 0.3, delta * 3);
                rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, REST_POSE.rightUpperArm.x - armSwayX, delta * 3);
                rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, REST_POSE.rightUpperArm.z - armSwayZ - shoulderRoll * 0.3, delta * 3);
            }

            if (leftForearm && rightForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(leftForearm.rotation.z, REST_POSE.leftLowerArm.z + Math.sin(t * 1.3 * idleSpeed) * 0.08 * idleAmp, delta * 3);
                rightForearm.rotation.z = THREE.MathUtils.lerp(rightForearm.rotation.z, REST_POSE.rightLowerArm.z - Math.sin(t * 1.3 * idleSpeed) * 0.08 * idleAmp, delta * 3);
            }

            if (leftHand && rightHand) {
                leftHand.rotation.y = THREE.MathUtils.lerp(leftHand.rotation.y, Math.sin(t * 1.6 * idleSpeed) * 0.12 * idleAmp, delta * 3);
                rightHand.rotation.y = THREE.MathUtils.lerp(rightHand.rotation.y, -Math.sin(t * 1.6 * idleSpeed) * 0.12 * idleAmp, delta * 3);
            }

            if (leftLeg && rightLeg) {
                const legShift = Math.sin(t * 0.5 * idleSpeed + phase) * 0.05 * idleAmp;
                leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, legShift * 0.3, delta * 3);
                rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, -legShift * 0.3, delta * 3);
            }
            if (leftFoot && rightFoot) {
                leftFoot.rotation.z = THREE.MathUtils.lerp(leftFoot.rotation.z, -sway * 0.4, delta * 3);
                rightFoot.rotation.z = THREE.MathUtils.lerp(rightFoot.rotation.z, sway * 0.4, delta * 3);
            }
        } else {
            const scale = THREE.MathUtils.lerp(vrm.scene.scale.x, 1, delta * 3);
            vrm.scene.scale.setScalar(scale);
        }

        // === SHOWCASE PLAYFUL OVERLAY ===
        if (inShowcase && showcaseAction === 'spin') {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (head) {
                head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, Math.sin(showcaseProgress * Math.PI * 4) * 0.2, delta * 4);
            }
        }
        if (inShowcase && showcaseAction === 'gesture' && showcaseGesture && activeGesture === 'none') {
            applyGesture(vrm, showcaseGesture, showcaseProgress, moodProfile.gestureIntensity);
        }

        // === EXTERNAL GESTURE ANIMATION ===
        if (activeGesture !== 'none') {
            applyGesture(vrm, activeGesture, gestureProgress, moodProfile.gestureIntensity);
            if (gestureProgress >= 1) {
                activeGestureRef.current = 'none';
                gestureProgressRef.current = 0;
                // Reset to rest pose
                initializeRestPose(vrm);
                activeGesture = 'none';
            }
        }

        // === BLINKING ===
        blinkTimerRef.current += delta;
        if (!isBlinkingRef.current && blinkTimerRef.current > nextBlinkRef.current) {
            isBlinkingRef.current = true;
            blinkProgressRef.current = 0;
            blinkTimerRef.current = 0;
            nextBlinkRef.current = Math.random() * 4 + 2;
        }

        if (isBlinkingRef.current) {
            blinkProgressRef.current += delta * 8;
            const blinkValue = blinkProgressRef.current < 0.5
                ? blinkProgressRef.current * 2
                : 2 - blinkProgressRef.current * 2;

            if (vrm.expressionManager) {
                vrm.expressionManager.setValue("blink", Math.max(0, Math.min(1, blinkValue)));
            }

            if (blinkProgressRef.current >= 1) {
                isBlinkingRef.current = false;
                if (vrm.expressionManager) {
                    vrm.expressionManager.setValue("blink", 0);
                }
            }
        }

        // === SPEAKING MODE ===
        if (active) {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (head) {
                const talkNod = Math.sin(t * 2.6) * 0.04 * moodProfile.gestureIntensity;
                const talkTilt = Math.sin(t * 3.2) * 0.02 * moodProfile.gestureIntensity;
                head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, talkNod, delta * 5);
                head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, talkTilt, delta * 5);
            }

            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            if (leftArm && rightArm) {
                const gestureWave = Math.sin(t * 2.2) * 0.08 * moodProfile.gestureIntensity;
                leftArm.rotation.x = REST_POSE.leftUpperArm.x + gestureWave * 0.35;
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = REST_POSE.leftUpperArm.z - Math.abs(gestureWave) * 0.15;
                rightArm.rotation.x = REST_POSE.rightUpperArm.x - gestureWave * 0.35;
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = REST_POSE.rightUpperArm.z + Math.abs(gestureWave) * 0.15;
            }

            // Mouth movement: only when audio is actually playing (lip sync from audio or gentle procedural)
            if (vrm.expressionManager) {
                const shouldMoveMouth = active && isAudioPlaying;
                let targetMouth = 0;
                if (shouldMoveMouth) {
                    if (audioAnalyser) {
                        const dataArray = new Uint8Array(audioAnalyser.frequencyBinCount);
                        audioAnalyser.getByteTimeDomainData(dataArray);
                        let sum = 0;
                        for (let i = 0; i < dataArray.length; i++) {
                            const v = (dataArray[i] - 128) / 128;
                            sum += v * v;
                        }
                        const rms = Math.sqrt(sum / dataArray.length);
                        targetMouth = Math.min(rms * 12, 1);
                    } else {
                        targetMouth = 0.25 + 0.35 * Math.abs(Math.sin(t * 9));
                    }
                }
                currentMouthRef.current = THREE.MathUtils.lerp(currentMouthRef.current, targetMouth, delta * (shouldMoveMouth ? 15 : 5));
                setMouthExpression(vrm.expressionManager, currentMouthRef.current, t);
            }
        } else {
            currentMouthRef.current = THREE.MathUtils.lerp(currentMouthRef.current, 0, delta * 5);
            if (vrm.expressionManager) {
                setMouthExpression(vrm.expressionManager, currentMouthRef.current, 0);
            }

            // Random mood changes
            moodTimerRef.current += delta;
            if (moodTimerRef.current > nextMoodRef.current) {
                const moods = ["neutral", "happy", "relaxed"];
                setIdleMood(moods[Math.floor(Math.random() * moods.length)]);
                moodTimerRef.current = 0;
                nextMoodRef.current = Math.random() * 12 + 8;
            }

            // Random activity cycles - keep avatar doing interesting things when not in showcase
            if (!inShowcase && animState === 'idle') {
                idleActivityTimerRef.current += delta;

                // Check if current activity is done
                if (idleActivityRef.current !== 'none') {
                    idleActivityProgressRef.current += delta;
                    if (idleActivityProgressRef.current >= idleActivityDurationRef.current) {
                        idleActivityRef.current = 'none';
                        idleActivityProgressRef.current = 0;
                        flyHeightRef.current = 0; // Reset fly height when activity ends
                    }
                }

                // Start a new random activity
                if (idleActivityRef.current === 'none' && idleActivityTimerRef.current > nextIdleActivityRef.current) {
                    // No wander: avatar stays in frame; occasional gesture or none
                    const activities: Array<'gesture' | 'none'> = ['gesture', 'gesture', 'none', 'gesture', 'none'];
                    const randomActivity = activities[Math.floor(Math.random() * activities.length)];
                    idleActivityRef.current = randomActivity;
                    idleActivityProgressRef.current = 0;

                    if (randomActivity === 'gesture') {
                        const gestures: GestureType[] = [
                            'wave', 'stretch', 'yawn', 'nod', 'clap', 'think',
                            'blow_kiss', 'peace_sign', 'thumbs_up', 'shrug', 'curtsy', 'heart_hands'
                        ];
                        gestureRef.current = gestures[Math.floor(Math.random() * gestures.length)];
                        idleActivityDurationRef.current = 3;
                    }

                    idleActivityTimerRef.current = 0;
                    nextIdleActivityRef.current = 12 + Math.random() * 8; // 12–20s between activities
                }
            }
        }

        // === DERIVED MOTION FOR besty.vrm (no faulty FBX clips) ===
        // All animation is procedural (gestures, idle sway, walk, sit pose) + VRM expression manager (face/mood).
        // Mouth is driven by setMouthExpression (aa/oh/ou) for lip sync.
        fbxExpressionActiveRef.current = null;
        fbxDrivingSkeletonRef.current = false;

        // === EXPRESSIONS ===
        if (vrm.expressionManager) {
            const resetExpressions: VRMExpressionPresetName[] = ["happy", "sad", "angry", "surprised", "neutral", "relaxed"];
            resetExpressions.forEach((exp) => {
                const current = vrm.expressionManager!.getValue(exp) || 0;
                vrm.expressionManager!.setValue(exp, THREE.MathUtils.lerp(current, 0, delta * 3));
            });

            const targetExp = active ? expression : idleMood;
            const mappedExp = EXPRESSION_MAP[targetExp] || "neutral";
            const currentVal = vrm.expressionManager.getValue(mappedExp) || 0;
            const targetIntensity = active
                ? Math.max(0.7, 0.9 * moodProfile.faceIntensity)
                : moodProfile.faceIntensity;
            vrm.expressionManager.setValue(mappedExp, THREE.MathUtils.lerp(currentVal, targetIntensity, delta * 3));
        }

        // GLB morph block removed: expressions come from VRM expressionManager + FBX-driven pose/face only.

        // === LOOK AT ===
        if (vrm.lookAt && lookAtTargetRef.current) {
            const lookMix = 0.5 + 0.5 * Math.sin(t * 0.2 + idlePhaseRef.current);
            const lookAtCamera = active || lookMix < moodProfile.lookAtBias;

            if (lookAtCamera) {
                lookAtTargetRef.current.position.copy(camera.position);
            } else {
                const lookRadius = 1.2;
                const lookAngle = t * 0.25 + roamSeedRef.current;
                lookAtTargetRef.current.position.set(
                    vrm.scene.position.x + Math.cos(lookAngle) * lookRadius,
                    vrm.scene.position.y + 0.9 + Math.sin(lookAngle * 0.6) * 0.2,
                    vrm.scene.position.z + Math.sin(lookAngle) * lookRadius
                );
            }
            lookAtTargetRef.current.updateMatrixWorld(true);
            vrm.lookAt.target = lookAtTargetRef.current;
        }

        vrm.update(delta);
    });

    if (fbxModelRef.current) return <primitive object={fbxModelRef.current} />;
    return vrmRef.current ? <primitive object={vrmRef.current.scene} /> : null;
}

// Get gesture duration based on type
function getGestureDuration(gesture: GestureType): number {
    switch (gesture) {
        case 'wave': return 2.5;
        case 'bow': return 2;
        case 'think': return 3;
        case 'nod': return 1;
        case 'shake_head': return 1.5;
        case 'excited': return 2;
        case 'sad': return 2.5;
        case 'point': return 2;
        case 'jump': return 1.5;
        case 'spin': return 2;
        case 'stretch': return 3;
        case 'yawn': return 2.5;
        case 'laugh': return 2;
        case 'clap': return 2;
        case 'blow_kiss': return 2;
        case 'peace_sign': return 2;
        case 'thumbs_up': return 1.5;
        case 'facepalm': return 2;
        case 'shrug': return 2;
        case 'heart_hands': return 2.5;
        case 'curtsy': return 2.5;
        case 'martial_arts': return 3;
        case 'ballet_pose': return 3;
        case 'superhero_pose': return 2.5;
        default: return 2;
    }
}

// Gesture intensity from progress (0–1): anticipation → main → follow-through (ease-in-out)
function gestureIntensityFromProgress(progress: number): number {
    if (progress <= 0.1) {
        return easeInOutCubic(progress / 0.1) * 0.15;
    }
    if (progress <= 0.7) {
        return 0.15 + easeInOutCubic((progress - 0.1) / 0.6) * 0.85;
    }
    return easeInOutCubic((1 - progress) / 0.3);
}

// Slightly lagged progress for forearm/hand (follow-through settles after upper arm)
function laggedProgress(progress: number, lag: number): number {
    return Math.max(0, Math.min(1, progress - lag));
}

// Apply gesture animation based on progress (0-1)
function applyGesture(vrm: VRM, gesture: GestureType, progress: number, intensity = 1) {
    if (!vrm.humanoid) return;

    const base = gestureIntensityFromProgress(progress);
    const baseLag = gestureIntensityFromProgress(laggedProgress(progress, 0.06));
    const clamp = Math.min(1.2, Math.max(0.4, intensity));
    const gestureIntensity = base * clamp;
    const gestureIntensityForearm = baseLag * clamp;
    const gestureIntensityHand = gestureIntensityFromProgress(laggedProgress(progress, 0.1)) * clamp;

    switch (gesture) {
        case 'wave': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');
            if (rightArm && rightForearm && rightHand) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.35, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.25, gestureIntensity);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -0.9, gestureIntensityForearm);
                const wavePhase = Math.sin(progress * Math.PI * 6) * gestureIntensityHand;
                rightHand.rotation.x = REST_POSE.rightHand.x;
                rightHand.rotation.y = REST_POSE.rightHand.y;
                rightHand.rotation.z = wavePhase * 0.35;
            }
            break;
        }
        case 'bow': {
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (spine && head) {
                const bowAngle = gestureIntensity * 0.5;
                spine.rotation.x = REST_POSE.spine.x + bowAngle;
                head.rotation.x = bowAngle * 0.3;
            }
            break;
        }
        case 'think': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (rightArm && rightForearm && head) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.2, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.4, gestureIntensity);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -1.0, gestureIntensityForearm);
                rightForearm.rotation.x = THREE.MathUtils.lerp(0, -0.35, gestureIntensityForearm);
                head.rotation.z = gestureIntensity * 0.08;
                head.rotation.y = gestureIntensity * 0.1;
            }
            break;
        }
        case 'nod': {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (head) {
                const nodPhase = Math.sin(progress * Math.PI * 4);
                head.rotation.x = nodPhase * 0.15;
            }
            break;
        }
        case 'shake_head': {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            if (head) {
                const shakePhase = Math.sin(progress * Math.PI * 6);
                head.rotation.y = shakePhase * 0.2 * gestureIntensity;
            }
            break;
        }
        case 'excited': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, -0.3, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.2, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.3, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.2, gestureIntensity);
            }
            break;
        }
        case 'sad': {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            if (head && spine) {
                // Droopy pose
                head.rotation.x = gestureIntensity * 0.2;
                spine.rotation.x = REST_POSE.spine.x + gestureIntensity * 0.1;
            }
            break;
        }
        case 'point': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            if (rightArm && rightForearm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.4, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.2, gestureIntensity);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -0.25, gestureIntensityForearm);
            }
            break;
        }
        case 'jump': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, -0.35, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.2, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.35, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.2, gestureIntensity);
            }
            if (leftLeg && rightLeg) {
                // Tuck legs slightly
                leftLeg.rotation.x = THREE.MathUtils.lerp(0, -0.3 * gestureIntensity, gestureIntensity);
                rightLeg.rotation.x = THREE.MathUtils.lerp(0, -0.3 * gestureIntensity, gestureIntensity);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x - 0.1 * gestureIntensity, gestureIntensity);
            }
            break;
        }
        case 'spin': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            if (leftArm && rightArm) {
                leftArm.rotation.x = REST_POSE.leftUpperArm.x;
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.15, gestureIntensity);
                rightArm.rotation.x = REST_POSE.rightUpperArm.x;
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.15, gestureIntensity);
            }
            break;
        }
        case 'stretch': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, -0.25, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.5, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.25, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.5, gestureIntensity);
            }
            if (leftForearm && rightForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, 0, gestureIntensityForearm);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0, gestureIntensityForearm);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x - 0.15 * gestureIntensity, gestureIntensity);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(REST_POSE.chest.x, REST_POSE.chest.x - 0.1 * gestureIntensity, gestureIntensity);
            }
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(0, -0.2 * gestureIntensity, gestureIntensity);
            }
            break;
        }
        case 'yawn': {
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');

            // Natural yawn: head tilts back slightly, whole right arm lifts (shoulder) then elbow bends to bring hand to mouth
            if (head) {
                head.rotation.x = THREE.MathUtils.lerp(0, -0.2 * gestureIntensity, gestureIntensity);
                head.rotation.z = THREE.MathUtils.lerp(0, 0.04 * gestureIntensity, gestureIntensity);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x - 0.08 * gestureIntensity, gestureIntensity);
            }
            // Right arm: lift entire arm from shoulder (x = forward/up), then bend elbow only so hand reaches mouth
            if (rightArm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.08, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.55, gestureIntensity);
            }
            if (rightForearm) {
                // Elbow bend only (flex): hand toward face. Avoid large z which caused "elbows up" look.
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -0.12, gestureIntensityForearm);
                rightForearm.rotation.x = THREE.MathUtils.lerp(0, -0.85, gestureIntensityForearm);
            }
            if (leftArm) {
                leftArm.rotation.x = REST_POSE.leftUpperArm.x;
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = REST_POSE.leftUpperArm.z;
            }
            if (leftForearm) {
                leftForearm.rotation.z = REST_POSE.leftLowerArm.z;
                leftForearm.rotation.x = 0;
            }
            break;
        }
        case 'laugh': {
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');

            // Shaking shoulders, head bobbing
            const laughShake = Math.sin(progress * Math.PI * 8) * gestureIntensity;
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x + 0.1 * gestureIntensity + laughShake * 0.05, gestureIntensity);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(REST_POSE.chest.x, REST_POSE.chest.x - laughShake * 0.08, gestureIntensity);
            }
            if (head) {
                head.rotation.x = laughShake * 0.06;
                head.rotation.z = laughShake * 0.03;
            }
            if (leftArm && rightArm) {
                leftArm.rotation.x = REST_POSE.leftUpperArm.x;
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = REST_POSE.leftUpperArm.z + laughShake * 0.08;
                rightArm.rotation.x = REST_POSE.rightUpperArm.x;
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = REST_POSE.rightUpperArm.z - laughShake * 0.08;
            }
            break;
        }
        case 'clap': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');

            // Clapping motion
            const clapPhase = Math.sin(progress * Math.PI * 6);
            const clapOpen = Math.max(0, clapPhase) * gestureIntensity;

            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, 0.3, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, -0.35 + clapOpen * 0.2, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.3, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.35 - clapOpen * 0.2, gestureIntensity);
            }
            if (leftForearm && rightForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -0.8, gestureIntensityForearm);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0.8, gestureIntensityForearm);
            }
            if (leftHand && rightHand) {
                leftHand.rotation.y = THREE.MathUtils.lerp(0, -0.3, gestureIntensityHand);
                rightHand.rotation.y = THREE.MathUtils.lerp(0, 0.3, gestureIntensityHand);
            }
            break;
        }
        case 'blow_kiss': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');

            // Hand to lips then blow outward
            const blowPhase = progress < 0.5 ? progress * 2 : 2 - progress * 2;
            const extendPhase = progress > 0.5 ? (progress - 0.5) * 2 : 0;

            if (rightArm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.4 - extendPhase * 0.2, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.15 - extendPhase * 0.5, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -1.0 + extendPhase * 0.7, gestureIntensityForearm);
            }
            if (rightHand) {
                rightHand.rotation.x = blowPhase * 0.25 * gestureIntensityHand;
                rightHand.rotation.y = REST_POSE.rightHand.y;
                rightHand.rotation.z = REST_POSE.rightHand.z;
            }
            if (head) {
                head.rotation.z = gestureIntensity * 0.1;
                head.rotation.y = gestureIntensity * 0.15;
            }
            if (chest) {
                chest.rotation.z = gestureIntensity * 0.05;
            }
            break;
        }
        case 'peace_sign': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            if (rightArm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.25, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.25, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -0.9, gestureIntensityForearm);
            }
            if (head) {
                head.rotation.z = gestureIntensity * 0.1;
            }
            break;
        }
        case 'thumbs_up': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            if (rightArm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.35, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.2, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -0.85, gestureIntensityForearm);
            }
            if (head) {
                head.rotation.x = gestureIntensity * 0.1;
            }
            break;
        }
        case 'facepalm': {
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const head = vrm.humanoid.getNormalizedBoneNode('head');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');

            if (rightArm) {
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.4, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.25, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, -1.1, gestureIntensityForearm);
                rightForearm.rotation.x = THREE.MathUtils.lerp(0, -0.25, gestureIntensityForearm);
            }
            if (head) {
                head.rotation.x = gestureIntensity * 0.2;
            }
            if (spine) {
                spine.rotation.x = REST_POSE.spine.x + gestureIntensity * 0.1;
            }
            break;
        }
        case 'shrug': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftShoulder = vrm.humanoid.getNormalizedBoneNode('leftShoulder');
            const rightShoulder = vrm.humanoid.getNormalizedBoneNode('rightShoulder');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            // Shoulders up, palms out
            if (leftShoulder) {
                leftShoulder.rotation.z = THREE.MathUtils.lerp(0, -0.3, gestureIntensity);
            }
            if (rightShoulder) {
                rightShoulder.rotation.z = THREE.MathUtils.lerp(0, 0.3, gestureIntensity);
            }
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, 0.25, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, -0.4, gestureIntensity);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.25, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.4, gestureIntensity);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -0.55, gestureIntensityForearm);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0.55, gestureIntensityForearm);
            }
            if (head) {
                head.rotation.z = gestureIntensity * 0.1;
            }
            break;
        }
        case 'heart_hands': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftHand = vrm.humanoid.getNormalizedBoneNode('leftHand');
            const rightHand = vrm.humanoid.getNormalizedBoneNode('rightHand');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            if (leftArm && rightArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, -0.35, gestureIntensity);
                leftArm.rotation.y = REST_POSE.leftUpperArm.y;
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.2, gestureIntensity);
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.35, gestureIntensity);
                rightArm.rotation.y = REST_POSE.rightUpperArm.y;
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.2, gestureIntensity);
            }
            if (leftForearm && rightForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -0.5, gestureIntensity);
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0.5, gestureIntensity);
            }
            if (leftHand && rightHand) {
                leftHand.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftHand.z, 0.35, gestureIntensity);
                rightHand.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightHand.z, -0.35, gestureIntensity);
            }
            if (head) {
                head.rotation.x = gestureIntensity * -0.1;
            }
            break;
        }
        case 'curtsy': {
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const rightKnee = vrm.humanoid.getNormalizedBoneNode('rightLowerLeg');
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            // Elegant curtsy
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(0, -0.4, gestureIntensity);
                leftLeg.rotation.z = THREE.MathUtils.lerp(0, 0.2, gestureIntensity);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(0, -0.2, gestureIntensity);
                rightLeg.rotation.z = THREE.MathUtils.lerp(0, -0.3, gestureIntensity);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(0, 0.6, gestureIntensity);
            }
            if (rightKnee) {
                rightKnee.rotation.x = THREE.MathUtils.lerp(0, 0.8, gestureIntensity);
            }
            if (leftArm) {
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, -0.8, gestureIntensity);
            }
            if (rightArm) {
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.8, gestureIntensity);
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x + 0.2, gestureIntensity);
            }
            if (head) {
                head.rotation.x = gestureIntensity * 0.15;
            }
            break;
        }
        case 'martial_arts': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');

            // Dynamic martial arts stance
            const kickPhase = Math.sin(progress * Math.PI * 2);

            if (hips) {
                hips.rotation.y = gestureIntensity * 0.3;
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x + 0.1, gestureIntensity);
            }
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, 0.5, gestureIntensity);
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, -0.5, gestureIntensity);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.3 + kickPhase * 0.3, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.2, gestureIntensity);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -1.2, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0.8, gestureIntensity);
            }
            if (leftLeg) {
                leftLeg.rotation.z = THREE.MathUtils.lerp(0, 0.3, gestureIntensity);
            }
            if (rightLeg) {
                rightLeg.rotation.x = THREE.MathUtils.lerp(0, -0.5 + kickPhase * 0.3, gestureIntensity);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(0, 0.4, gestureIntensity);
            }
            break;
        }
        case 'ballet_pose': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const leftKnee = vrm.humanoid.getNormalizedBoneNode('leftLowerLeg');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            // Graceful arabesque
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x - 0.15, gestureIntensity);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(REST_POSE.chest.x, REST_POSE.chest.x - 0.1, gestureIntensity);
            }
            if (head) {
                head.rotation.x = gestureIntensity * -0.1;
                head.rotation.z = gestureIntensity * 0.05;
            }
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, -0.3, gestureIntensity);
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, 0.6, gestureIntensity);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, -0.5, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, -0.8, gestureIntensity);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -0.3, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 0.2, gestureIntensity);
            }
            if (leftLeg) {
                leftLeg.rotation.x = THREE.MathUtils.lerp(0, 0.5, gestureIntensity); // Leg back
            }
            if (rightLeg) {
                rightLeg.rotation.z = THREE.MathUtils.lerp(0, -0.1, gestureIntensity);
            }
            if (leftKnee) {
                leftKnee.rotation.x = THREE.MathUtils.lerp(0, 0.2, gestureIntensity);
            }
            break;
        }
        case 'superhero_pose': {
            const leftArm = vrm.humanoid.getNormalizedBoneNode('leftUpperArm');
            const rightArm = vrm.humanoid.getNormalizedBoneNode('rightUpperArm');
            const leftForearm = vrm.humanoid.getNormalizedBoneNode('leftLowerArm');
            const rightForearm = vrm.humanoid.getNormalizedBoneNode('rightLowerArm');
            const spine = vrm.humanoid.getNormalizedBoneNode('spine');
            const chest = vrm.humanoid.getNormalizedBoneNode('chest');
            const hips = vrm.humanoid.getNormalizedBoneNode('hips');
            const leftLeg = vrm.humanoid.getNormalizedBoneNode('leftUpperLeg');
            const rightLeg = vrm.humanoid.getNormalizedBoneNode('rightUpperLeg');
            const head = vrm.humanoid.getNormalizedBoneNode('head');

            // Power pose - hands on hips, chest out
            if (hips) {
                hips.rotation.y = gestureIntensity * 0.1;
            }
            if (spine) {
                spine.rotation.x = THREE.MathUtils.lerp(REST_POSE.spine.x, REST_POSE.spine.x - 0.1, gestureIntensity);
            }
            if (chest) {
                chest.rotation.x = THREE.MathUtils.lerp(REST_POSE.chest.x, REST_POSE.chest.x - 0.15, gestureIntensity);
            }
            if (head) {
                head.rotation.x = gestureIntensity * -0.1;
            }
            if (leftArm) {
                leftArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.x, 0.4, gestureIntensity);
                leftArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftUpperArm.z, -0.6, gestureIntensity);
            }
            if (rightArm) {
                rightArm.rotation.x = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.x, 0.4, gestureIntensity);
                rightArm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightUpperArm.z, 0.6, gestureIntensity);
            }
            if (leftForearm) {
                leftForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.leftLowerArm.z, -1.2, gestureIntensity);
            }
            if (rightForearm) {
                rightForearm.rotation.z = THREE.MathUtils.lerp(REST_POSE.rightLowerArm.z, 1.2, gestureIntensity);
            }
            if (leftLeg) {
                leftLeg.rotation.z = THREE.MathUtils.lerp(0, 0.15, gestureIntensity);
            }
            if (rightLeg) {
                rightLeg.rotation.z = THREE.MathUtils.lerp(0, -0.15, gestureIntensity);
            }
            break;
        }
    }
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

const VRMAvatarVisualizer = forwardRef<VRMAvatarHandle, VRMAvatarVisualizerProps>(({
    audioElementId = "assistant-audio",
    active = false,
    isAudioPlaying, // when undefined, VRMAvatar uses active so mouth can still move if parent doesn't pass it
    height = 480,
    expression = "neutral",
    followCursor = true,
    onFollowCursorToggle,
    gesture: externalGesture,
    animationState: externalAnimState,
    isAgentZeroActive = false,
}, ref) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const [zoom, setZoom] = useState(1);
    const analyserRef = useRef<AnalyserNode | null>(null);
    const audioCtxRef = useRef<AudioContext | null>(null);

    // Animation control refs (shared with inner component)
    const gestureRef = useRef<GestureType>('none');
    const animationStateRef = useRef<AnimationState>('idle');
    const targetZRef = useRef(2);
    const targetWorldPosRef = useRef(new THREE.Vector3(0, 0, 0));
    const avatarDistanceRef = useRef(0); // Distance from camera origin
    const avatarPositionRef = useRef(new THREE.Vector3(0, FLOOR_Y, 0)); // Current avatar position for spotlight

    // Expose control methods via ref
    useImperativeHandle(ref, () => ({
        triggerGesture: (gesture: GestureType) => {
            gestureRef.current = gesture;
        },
        setAnimationState: (state: AnimationState) => {
            animationStateRef.current = state;
        },
        approachCamera: () => {
            animationStateRef.current = 'approaching';
            setTimeout(() => {
                if (animationStateRef.current === 'approaching') {
                    animationStateRef.current = 'idle';
                }
            }, 2500);
        },
        retreatFromCamera: () => {
            animationStateRef.current = 'retreating';
            setTimeout(() => {
                if (animationStateRef.current === 'retreating') {
                    animationStateRef.current = 'idle';
                }
            }, 2500);
        },
        sitOnFloor: () => {
            animationStateRef.current = 'sitting_floor';
        },
        sitOnChair: () => {
            animationStateRef.current = 'sitting_floor';
        },
        useComputer: () => {
            animationStateRef.current = 'sitting_floor';
        },
        wearHeadphones: () => {
            // No dedicated state; keep current
        },
        removeHeadphones: () => {
            // No dedicated state; keep current
        },
        sleep: () => {
            animationStateRef.current = 'sleeping';
        },
        dance: () => {
            animationStateRef.current = 'dancing';
            setTimeout(() => {
                if (animationStateRef.current === 'dancing') {
                    animationStateRef.current = 'idle';
                }
            }, 6000);
        },
        run: () => {
            animationStateRef.current = 'running';
            setTimeout(() => {
                if (animationStateRef.current === 'running') {
                    animationStateRef.current = 'idle';
                }
            }, 5000);
        },
        standUp: () => {
            animationStateRef.current = 'idle';
        },
        fly: () => {
            animationStateRef.current = 'flying';
            setTimeout(() => {
                if (animationStateRef.current === 'flying') {
                    animationStateRef.current = 'idle';
                }
            }, 6000);
        },
        lieDown: () => {
            animationStateRef.current = 'lying_down';
        },
        crawl: () => {
            animationStateRef.current = 'crawling';
            setTimeout(() => {
                if (animationStateRef.current === 'crawling') {
                    animationStateRef.current = 'idle';
                }
            }, 4000);
        },
        moveToPosition: (x: number, z: number) => {
            targetWorldPosRef.current.set(
                THREE.MathUtils.clamp(x, WORLD_BOUNDS.minX, WORLD_BOUNDS.maxX),
                FLOOR_Y,
                THREE.MathUtils.clamp(z, WORLD_BOUNDS.minZ, WORLD_BOUNDS.maxZ)
            );
            animationStateRef.current = 'walking';
            setTimeout(() => {
                if (animationStateRef.current === 'walking') {
                    animationStateRef.current = 'idle';
                }
            }, 3000);
        },
        setDistance: (distance: number) => {
            avatarDistanceRef.current = THREE.MathUtils.clamp(distance, MIN_Z, MAX_Z);
        }
    }), []);

    // Agent Zero: when enabled, avatar stays standing/idle (no sitting); when disabled, ensure idle
    useEffect(() => {
        if (!isAgentZeroActive) {
            animationStateRef.current = 'idle';
        }
    }, [isAgentZeroActive]);

    // Handle external gesture prop
    useEffect(() => {
        if (externalGesture && externalGesture !== 'none') {
            gestureRef.current = externalGesture;
        }
    }, [externalGesture]);

    // Handle external animation state prop
    useEffect(() => {
        if (externalAnimState) {
            animationStateRef.current = externalAnimState;
        }
    }, [externalAnimState]);

    // Audio analysis for lip sync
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

    // Handle wheel zoom
    useEffect(() => {
        const container = containerRef.current;
        if (!container) return;

        const handleWheel = (e: WheelEvent) => {
            if (e.ctrlKey || e.metaKey || e.shiftKey) {
                e.preventDefault();
                const delta = e.deltaY > 0 ? -0.1 : 0.1;
                setZoom((prev) => Math.min(Math.max(prev + delta, 0.5), 3));
            }
        };

        container.addEventListener("wheel", handleWheel, { passive: false });
        return () => container.removeEventListener("wheel", handleWheel);
    }, []);

    return (
        <div
            ref={containerRef}
            className="relative w-full overflow-hidden rounded-xl bg-gradient-to-b from-slate-900/50 via-slate-800/50 to-slate-900/50 backdrop-blur-sm group"
            style={{ height }}
        >
            {/* 3D Canvas */}
            <Canvas
                camera={{ position: [0, 0.2, 2], fov: 40 }}
                gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
                style={{ background: "#0a0e14" }}
            >
                <SceneWithTime active={active} avatarPositionRef={avatarPositionRef} />
                <VRMAvatar
                    vrmUrl="/avatar/besty.vrm"
                    active={active}
                    isAudioPlaying={isAudioPlaying ?? active}
                    expression={expression}
                    followCursor={followCursor}
                    audioAnalyser={analyserRef.current}
                    zoom={zoom}
                    gestureRef={gestureRef}
                    animationStateRef={animationStateRef}
                    targetZRef={targetZRef}
                    targetWorldPosRef={targetWorldPosRef}
                    avatarDistanceRef={avatarDistanceRef}
                    avatarPositionRef={avatarPositionRef}
                    isAgentZeroActive={isAgentZeroActive}
                />

                <OrbitControls
                    enablePan
                    enableZoom={false}
                    enableRotate={false}
                    screenSpacePanning
                    panSpeed={0.7}
                    mouseButtons={{ LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN }}
                    target={[0, 0, 0]}
                />
            </Canvas>

            {/* Status Overlay */}
            <div className="absolute top-4 left-4 pointer-events-none z-10">
                <div className="flex items-center gap-2 bg-black/30 backdrop-blur-sm rounded-full px-3 py-1.5 border border-white/10">
                    <div className={`w-2 h-2 rounded-full ${active ? 'bg-pink-400 animate-pulse' : 'bg-emerald-400'}`} />
                    <span className="text-[10px] font-medium text-white/70 tracking-wide uppercase">
                        Avatar {active ? 'Speaking' : 'Idle'}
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
                        onClick={() => setZoom((z) => Math.min(z + 0.2, 3))}
                        className="p-2 text-white/70 hover:bg-white/10 transition-colors"
                        title="Zoom In"
                    >
                        <ZoomIn size={16} />
                    </button>
                    <div className="h-px bg-white/10 w-full" />
                    <button
                        onClick={() => setZoom((z) => Math.max(z - 0.2, 0.5))}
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
});

VRMAvatarVisualizer.displayName = 'VRMAvatarVisualizer';

export default VRMAvatarVisualizer;
