import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Float, PerspectiveCamera, Environment, Grid } from '@react-three/drei';
import * as THREE from 'three';

const ParticleGraph = () => {
  const { mouse, viewport } = useThree();
  const meshRef = useRef<THREE.Points>(null);
  
  const count = 2000;
  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 15;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 10;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 5;
    }
    return pos;
  }, []);

  useFrame((state) => {
    if (!meshRef.current) return;
    
    const time = state.clock.getElapsedTime();
    const pos = meshRef.current.geometry.attributes.position.array as Float32Array;
    
    for (let i = 0; i < count; i++) {
      const i3 = i * 3;
      // Slight movement
      pos[i3 + 1] += Math.sin(time + pos[i3]) * 0.002;
    }
    meshRef.current.geometry.attributes.position.needsUpdate = true;
    
    // Rotation based on mouse
    meshRef.current.rotation.x = THREE.MathUtils.lerp(meshRef.current.rotation.x, mouse.y * 0.1, 0.05);
    meshRef.current.rotation.y = THREE.MathUtils.lerp(meshRef.current.rotation.y, mouse.x * 0.1, 0.05);
  });

  return (
    <points ref={meshRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.015}
        color="#ffffff"
        transparent
        opacity={0.4}
        sizeAttenuation
      />
    </points>
  );
};

const FloatingModel = ({ scrollY }: { scrollY: number }) => {
  const meshRef = useRef<THREE.Group>(null);
  const { viewport } = useThree();

  useFrame((state) => {
    if (!meshRef.current) return;
    const time = state.clock.getElapsedTime();
    
    // Position based on scroll
    const targetY = (scrollY / 1000) % 5 - 2.5;
    const targetX = Math.sin(scrollY / 500) * 2;
    
    meshRef.current.position.y = THREE.MathUtils.lerp(meshRef.current.position.y, -targetY, 0.05);
    meshRef.current.position.x = THREE.MathUtils.lerp(meshRef.current.position.x, targetX, 0.05);
    
    meshRef.current.rotation.x += 0.005;
    meshRef.current.rotation.y += 0.005;
  });

  return (
    <Float speed={2} rotationIntensity={1} floatIntensity={1}>
      <group ref={meshRef}>
        {/* Abstract 3D shapes representing 'Agent Zero' or tech */}
        <mesh>
          <octahedronGeometry args={[0.5, 0]} />
          <meshStandardMaterial color="#ffffff" wireframe />
        </mesh>
        <mesh position={[0.4, 0.4, 0]}>
          <boxGeometry args={[0.2, 0.2, 0.2]} />
          <meshStandardMaterial color="#888888" />
        </mesh>
      </group>
    </Float>
  );
};

export const ThreeBackground = ({ scrollY }: { scrollY: number }) => {
  return (
    <div className="fixed inset-0 z-0 pointer-events-none bg-black">
      <Canvas>
        <PerspectiveCamera makeDefault position={[0, 0, 5]} />
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} intensity={1} color="#ffffff" />
        
        <ParticleGraph />
        <FloatingModel scrollY={scrollY} />
        
        {/* Interactive Grid */}
        <Grid
          infiniteGrid
          fadeDistance={30}
          fadeStrength={5}
          sectionSize={1.5}
          sectionThickness={1}
          sectionColor="#333333"
          cellColor="#111111"
        />
        
        <Environment preset="night" />
      </Canvas>
    </div>
  );
};
