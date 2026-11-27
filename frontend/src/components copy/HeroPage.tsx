import React, { useRef, useState, useEffect, useMemo, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { motion, useScroll, useTransform, useInView, useMotionValue, useMotionTemplate } from 'framer-motion';
import {
  ArrowRight, Play, Sparkles, Brain, Zap, GraduationCap, Globe, Code, Copy, 
  MessageSquare, Search, Layers, CheckCircle2, Video, BookOpen, FileCode, 
  Mic, PanelRight, ChevronRight
} from 'lucide-react';
import { useUser } from '@supabase/auth-helpers-react';

import { VideoLoadingAnimation } from './VideoLoadingAnimation';
import { FlashcardLoadingAnimation } from './FlashcardLoadingAnimation';
import { ExamLoadingAnimation } from './ExamLoadingAnimation';
import { WebSearchAnimation } from './WebSearchAnimation';

function cn(...classes: (string | undefined | null | false)[]) {
  return classes.filter(Boolean).join(' ');
}

interface Particle {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  size: number;
  opacity: number;
}

function Interactive3DBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const mouseRef = useRef({ x: 0, y: 0 });
  const particlesRef = useRef<Particle[]>([]);
  const animationRef = useRef<number>();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    const count = 150;
    particlesRef.current = Array.from({ length: count }, () => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      z: Math.random() * 1000,
      vx: (Math.random() - 0.5) * 0.3,
      vy: (Math.random() - 0.5) * 0.3,
      size: Math.random() * 2 + 1,
      opacity: Math.random() * 0.5 + 0.2,
    }));

    const handleMouseMove = (e: MouseEvent) => {
      mouseRef.current = { x: e.clientX, y: e.clientY };
    };
    window.addEventListener('mousemove', handleMouseMove);

    const animate = () => {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.1)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      particlesRef.current.forEach((p, i) => {
        const dx = mouseRef.current.x - p.x;
        const dy = mouseRef.current.y - p.y;
        const dist = Math.sqrt(dx * dx + dy * dy);

        if (dist < 200) {
          p.vx -= (dx / dist) * 0.02;
          p.vy -= (dy / dist) * 0.02;
        }

        p.x += p.vx;
        p.y += p.vy;
        p.z -= 0.5;

        p.vx *= 0.99;
        p.vy *= 0.99;

        if (p.x < 0) p.x = canvas.width;
        if (p.x > canvas.width) p.x = 0;
        if (p.y < 0) p.y = canvas.height;
        if (p.y > canvas.height) p.y = 0;
        if (p.z < 0) p.z = 1000;

        const scale = 1000 / (1000 + p.z);
        const size = p.size * scale;
        const opacity = p.opacity * scale;

        ctx.beginPath();
        ctx.arc(p.x, p.y, size, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255, 255, 255, ${opacity})`;
        ctx.fill();

        particlesRef.current.forEach((p2, j) => {
          if (i >= j) return;
          const d = Math.sqrt((p.x - p2.x) ** 2 + (p.y - p2.y) ** 2);
          if (d < 120) {
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(p2.x, p2.y);
            ctx.strokeStyle = `rgba(255, 255, 255, ${0.1 * (1 - d / 120)})`;
            ctx.stroke();
          }
        });
      });

      animationRef.current = requestAnimationFrame(animate);
    };

    animate();

    return () => {
      window.removeEventListener('resize', resize);
      window.removeEventListener('mousemove', handleMouseMove);
      if (animationRef.current) cancelAnimationFrame(animationRef.current);
    };
  }, []);

  return (
    <div className="fixed inset-0 z-0">
      <canvas ref={canvasRef} className="w-full h-full" />
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-black/30 to-black pointer-events-none" />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_0%,black_70%)] pointer-events-none" />
    </div>
  );
}

function GlowCard({ children, className }: { children: React.ReactNode; className?: string }) {
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);
  const background = useMotionTemplate`radial-gradient(400px circle at ${mouseX}px ${mouseY}px, rgba(255,255,255,0.06), transparent 80%)`;

  function handleMouseMove({ currentTarget, clientX, clientY }: React.MouseEvent) {
    const { left, top } = currentTarget.getBoundingClientRect();
    mouseX.set(clientX - left);
    mouseY.set(clientY - top);
  }

  return (
    <motion.div
      onMouseMove={handleMouseMove}
      className={cn("group relative rounded-2xl border border-white/10 bg-black/40 backdrop-blur-xl overflow-hidden", className)}
    >
      <motion.div
        className="pointer-events-none absolute -inset-px rounded-2xl opacity-0 transition duration-300 group-hover:opacity-100"
        style={{ background }}
      />
      {children}
    </motion.div>
  );
}

function HorizontalScrollSection() {
  const containerRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"]
  });

  const x = useTransform(scrollYProgress, [0, 1], ["0%", "-85%"]);

  const features = [
    {
      title: "Video Generation",
      description: "Watch concepts come to life with procedurally generated Manim animations",
      icon: Video,
      gradient: "from-white/10 to-white/5",
      demo: <VideoLoadingAnimation onComplete={() => {}} sessionId="demo" demoMode={true} />
    },
    {
      title: "Deep Research",
      description: "Autonomous agents that crawl, analyze, and synthesize information from the web",
      icon: Globe,
      gradient: "from-white/10 to-white/5",
      demo: (
        <div className="p-4">
          <WebSearchAnimation
            prompt="Latest advances in quantum computing 2025"
            sources={[
              { domain: "arxiv.org", url: "https://arxiv.org" },
              { domain: "nature.com", url: "https://nature.com" },
              { domain: "ieee.org", url: "https://ieee.org" },
              { domain: "mit.edu", url: "https://mit.edu" },
            ]}
          />
        </div>
      )
    },
    {
      title: "Flashcard Engine",
      description: "Extract key concepts and generate spaced repetition cards automatically",
      icon: Layers,
      gradient: "from-white/10 to-white/5",
      demo: <FlashcardLoadingAnimation durationMs={8000} />
    },
    {
      title: "Practice Exams",
      description: "AI-generated assessments tailored to your curriculum with detailed explanations",
      icon: GraduationCap,
      gradient: "from-white/10 to-white/5",
      demo: <ExamLoadingAnimation />
    },
  ];

  return (
    <section ref={containerRef} className="relative h-[400vh]">
        <div className="sticky top-0 h-screen flex items-center overflow-hidden">
          <motion.div ref={scrollRef} style={{ x }} className="flex gap-8 px-8">

          <div className="flex-shrink-0 w-[40vw] flex flex-col justify-center pr-12">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
            >
              <span className="text-xs font-mono uppercase tracking-[0.3em] text-white/40 mb-4 block">Features</span>
              <h2 className="text-5xl md:text-6xl font-bold tracking-tight text-white mb-6">
                Everything you need.<br />
                <span className="text-white/40">Nothing you don't.</span>
              </h2>
              <p className="text-lg text-white/50 max-w-md">
                Kuro combines multiple AI capabilities into one unified platform. Each feature is designed to work seamlessly together.
              </p>
            </motion.div>
          </div>

          {features.map((feature, idx) => (
            <GlowCard key={idx} className="flex-shrink-0 w-[500px] h-[600px] flex flex-col">
              <div className={`h-[350px] bg-gradient-to-br ${feature.gradient} overflow-hidden`}>
                <div className="w-full h-full flex items-center justify-center p-4 scale-90">
                  {feature.demo}
                </div>
              </div>
              <div className="flex-1 p-8 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-3 mb-4">
                    <div className="p-2 rounded-lg bg-white/5 border border-white/10">
                      <feature.icon className="w-5 h-5 text-white/70" />
                    </div>
                    <span className="text-xs font-mono text-white/30 uppercase tracking-wider">0{idx + 1}</span>
                  </div>
                  <h3 className="text-2xl font-semibold text-white mb-3">{feature.title}</h3>
                  <p className="text-white/50 leading-relaxed">{feature.description}</p>
                </div>
                <div className="flex items-center gap-2 text-white/40 text-sm group cursor-pointer hover:text-white/60 transition-colors">
                  <span>Learn more</span>
                  <ChevronRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                </div>
              </div>
            </GlowCard>
          ))}
        </motion.div>
      </div>
    </section>
  );
}

function AnimatedCounter({ value, suffix = "" }: { value: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true });
  const [count, setCount] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    
    const duration = 2000;
    const steps = 60;
    const increment = value / steps;
    let current = 0;
    
    const timer = setInterval(() => {
      current += increment;
      if (current >= value) {
        setCount(value);
        clearInterval(timer);
      } else {
        setCount(Math.floor(current));
      }
    }, duration / steps);

    return () => clearInterval(timer);
  }, [isInView, value]);

  return (
    <span ref={ref} className="tabular-nums">
      {count.toLocaleString()}{suffix}
    </span>
  );
}

function StatsSection() {
  const stats = [
    { value: 50000, suffix: "+", label: "Videos Generated" },
    { value: 2, suffix: "M+", label: "Flashcards Created" },
    { value: 98, suffix: "%", label: "Accuracy Rate" },
    { value: 150, suffix: "+", label: "Countries" },
  ];

  return (
    <section className="py-32 relative">
      <div className="max-w-7xl mx-auto px-6">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8 md:gap-4">
          {stats.map((stat, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: idx * 0.1 }}
              viewport={{ once: true }}
              className="text-center"
            >
              <div className="text-5xl md:text-6xl font-bold text-white mb-2">
                <AnimatedCounter value={stat.value} suffix={stat.suffix} />
              </div>
              <div className="text-sm text-white/40 uppercase tracking-wider">{stat.label}</div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function ModeShowcase() {
  const modes = [
    { icon: MessageSquare, name: "Chat", desc: "Natural conversation with AI" },
    { icon: Brain, name: "Think", desc: "Extended reasoning mode" },
    { icon: Video, name: "Video", desc: "Generate educational videos" },
    { icon: Layers, name: "Flashcards", desc: "Create study cards" },
    { icon: GraduationCap, name: "Exams", desc: "Practice assessments" },
    { icon: BookOpen, name: "Courses", desc: "Build learning paths" },
    { icon: Globe, name: "Research", desc: "Deep web analysis" },
    { icon: Code, name: "Code", desc: "Generate applications" },
    { icon: Copy, name: "Clone", desc: "Recreate websites" },
    { icon: Search, name: "Search", desc: "Real-time web search" },
    { icon: FileCode, name: "MCP", desc: "Tool integrations" },
    { icon: Mic, name: "Voice", desc: "Voice conversation" },
  ];

  return (
    <section className="py-32 relative overflow-hidden">
      <div className="absolute inset-0 bg-gradient-to-b from-black via-white/[0.02] to-black" />
      
      <div className="max-w-7xl mx-auto px-6 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <span className="text-xs font-mono uppercase tracking-[0.3em] text-white/40 mb-4 block">Modes</span>
          <h2 className="text-4xl md:text-5xl font-bold text-white mb-4">
            12 Specialized Modes
          </h2>
          <p className="text-lg text-white/50 max-w-2xl mx-auto">
            Each mode adapts the AI's behavior and interface for your specific task
          </p>
        </motion.div>

        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          {modes.map((mode, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.4, delay: idx * 0.05 }}
              viewport={{ once: true }}
              whileHover={{ scale: 1.05, y: -5 }}
              className="group relative"
            >
              <GlowCard className="p-6 text-center cursor-pointer">
                <div className="w-12 h-12 mx-auto mb-4 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center group-hover:bg-white/10 transition-colors">
                  <mode.icon className="w-6 h-6 text-white/70" />
                </div>
                <h3 className="text-sm font-medium text-white mb-1">{mode.name}</h3>
                <p className="text-xs text-white/40">{mode.desc}</p>
              </GlowCard>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function CodePreviewSection() {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const codeLines = [
    { indent: 0, text: 'from manim import *', delay: 0 },
    { indent: 0, text: '', delay: 0.1 },
    { indent: 0, text: 'class NeuralNetwork(Scene):', delay: 0.2 },
    { indent: 1, text: 'def construct(self):', delay: 0.3 },
    { indent: 2, text: 'layers = [4, 6, 6, 2]', delay: 0.4 },
    { indent: 2, text: 'network = self.create_network(layers)', delay: 0.5 },
    { indent: 2, text: 'self.play(Create(network))', delay: 0.6 },
    { indent: 2, text: 'self.animate_forward_pass(network)', delay: 0.7 },
  ];

  return (
    <section ref={ref} className="py-32 relative">
      <div className="max-w-7xl mx-auto px-6">
        <div className="grid md:grid-cols-2 gap-16 items-center">
          <motion.div
            initial={{ opacity: 0, x: -50 }}
            animate={isInView ? { opacity: 1, x: 0 } : {}}
            transition={{ duration: 0.8 }}
          >
            <span className="text-xs font-mono uppercase tracking-[0.3em] text-white/40 mb-4 block">Code Mode</span>
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              From prompt<br />to production
            </h2>
            <p className="text-lg text-white/50 mb-8 leading-relaxed">
              Generate full applications from natural language. Create Next.js projects, clone websites, 
              or build interactive visualizations with Manim—all from a single prompt.
            </p>
            <div className="flex flex-wrap gap-3">
              {['Next.js', 'React', 'Three.js', 'Manim', 'HTML/CSS'].map((tech) => (
                <span key={tech} className="px-4 py-2 rounded-full bg-white/5 border border-white/10 text-sm text-white/60">
                  {tech}
                </span>
              ))}
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 50 }}
            animate={isInView ? { opacity: 1, x: 0 } : {}}
            transition={{ duration: 0.8, delay: 0.2 }}
          >
            <GlowCard className="overflow-hidden">
              <div className="flex items-center gap-2 px-4 py-3 border-b border-white/10 bg-white/5">
                <div className="flex gap-1.5">
                  <div className="w-3 h-3 rounded-full bg-white/20" />
                  <div className="w-3 h-3 rounded-full bg-white/20" />
                  <div className="w-3 h-3 rounded-full bg-white/20" />
                </div>
                <span className="text-xs text-white/40 ml-2">neural_network.py</span>
              </div>
              <div className="p-6 font-mono text-sm">
                {codeLines.map((line, idx) => (
                  <motion.div
                    key={idx}
                    initial={{ opacity: 0, x: -20 }}
                    animate={isInView ? { opacity: 1, x: 0 } : {}}
                    transition={{ duration: 0.4, delay: line.delay + 0.3 }}
                    className="leading-7"
                    style={{ paddingLeft: `${line.indent * 24}px` }}
                  >
                    {line.text ? (
                      <span className={line.text.startsWith('class') || line.text.startsWith('def') ? 'text-white/90' : 'text-white/60'}>
                        {line.text}
                      </span>
                    ) : (
                      <span>&nbsp;</span>
                    )}
                  </motion.div>
                ))}
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={isInView ? { opacity: [0, 1, 0] } : {}}
                  transition={{ duration: 1, repeat: Infinity, delay: 1.5 }}
                  className="inline-block w-2 h-5 bg-white/60 ml-1"
                />
              </div>
            </GlowCard>
          </motion.div>
        </div>
      </div>
    </section>
  );
}

function ScienceCard({ title, subtitle, desc }: { title: string; subtitle: string; desc: string }) {
  return (
    <GlowCard className="p-8 h-full">
      <div className="h-12 w-12 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center mb-6">
        <Brain className="w-6 h-6 text-white/60" />
      </div>
      <h3 className="text-xl font-semibold text-white mb-1">{title}</h3>
      <div className="text-xs font-mono text-white/40 mb-4 uppercase tracking-wider">{subtitle}</div>
      <p className="text-white/50 leading-relaxed text-sm">{desc}</p>
    </GlowCard>
  );
}

function ScienceSection() {
  return (
    <section className="py-32 relative">
      <div className="absolute inset-0 bg-gradient-to-b from-black via-white/[0.01] to-black" />
      
      <div className="max-w-7xl mx-auto px-6 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className="mb-16"
        >
          <span className="text-xs font-mono uppercase tracking-[0.3em] text-white/40 mb-4 block">Research</span>
          <h2 className="text-4xl md:text-5xl font-bold text-white mb-4">
            Built on Cognitive Science
          </h2>
          <p className="text-lg text-white/50 max-w-lg">
            Productivity isn't magic. It's applied psychology.
          </p>
        </motion.div>

        <div className="grid md:grid-cols-3 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0 }}
            viewport={{ once: true }}
          >
            <ScienceCard
              title="Dual Coding Theory"
              subtitle="Paivio, 1971"
              desc="The brain processes visual and verbal information through separate channels. Combining dynamic video with audio explanation doubles retention pathways."
            />
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.1 }}
            viewport={{ once: true }}
          >
            <ScienceCard
              title="Active Recall"
              subtitle="Ebbinghaus, 1885"
              desc="Passive reading is inefficient. Our flashcard and exam algorithms force your brain to retrieve information at the moment you're about to forget it."
            />
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            viewport={{ once: true }}
          >
            <ScienceCard
              title="Bloom's 2 Sigma"
              subtitle="Benjamin Bloom, 1984"
              desc="Students with 1-on-1 tutoring perform two standard deviations better than classroom instruction. Kuro democratizes this personalized attention."
            />
          </motion.div>
        </div>
      </div>
    </section>
  );
}

function TargetUsersSection() {
  const users = [
    {
      title: "Students",
      description: "From high school to graduate studies. Generate flashcards, practice exams, and video explanations for any subject.",
      icon: GraduationCap,
    },
    {
      title: "Educators",
      description: "Create course materials, lesson plans, and assessments in minutes instead of hours.",
      icon: BookOpen,
    },
    {
      title: "Developers",
      description: "Generate code, clone websites, and build applications with natural language prompts.",
      icon: Code,
    },
    {
      title: "Researchers",
      description: "Deep research mode synthesizes information from multiple sources with citations.",
      icon: Search,
    },
  ];

  return (
    <section className="py-32 relative">
      <div className="max-w-7xl mx-auto px-6">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <span className="text-xs font-mono uppercase tracking-[0.3em] text-white/40 mb-4 block">For Everyone</span>
          <h2 className="text-4xl md:text-5xl font-bold text-white mb-4">
            Built for how you work
          </h2>
        </motion.div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {users.map((user, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: idx * 0.1 }}
              viewport={{ once: true }}
            >
              <GlowCard className="p-8 h-full">
                <div className="w-14 h-14 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-center mb-6">
                  <user.icon className="w-7 h-7 text-white/60" />
                </div>
                <h3 className="text-xl font-semibold text-white mb-3">{user.title}</h3>
                <p className="text-white/50 leading-relaxed">{user.description}</p>
              </GlowCard>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function FinalCTA() {
  const user = useUser();

  return (
    <section className="py-32 relative overflow-hidden">
      <div className="absolute inset-0">
        <div className="absolute inset-0 bg-gradient-to-t from-black via-black to-transparent" />
        <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-white/5 blur-[120px] rounded-full" />
      </div>
      
      <div className="max-w-4xl mx-auto px-6 text-center relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
        >
          <div className="w-20 h-20 mx-auto mb-8 rounded-2xl bg-white/10 border border-white/20 flex items-center justify-center">
            <Sparkles className="w-10 h-10 text-white" />
          </div>
          <h2 className="text-5xl md:text-6xl font-bold text-white mb-6">
            Ready to accelerate?
          </h2>
          <p className="text-xl text-white/50 mb-10 max-w-2xl mx-auto">
            Kuro is in <span className="text-white font-medium">Alpha</span>. 
            All features are free for early testers.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              to={user ? '/chat' : '/sign-in'}
              className="group inline-flex items-center gap-3 h-14 px-10 rounded-full bg-white text-black font-semibold hover:bg-white/90 transition-all hover:scale-105"
            >
              Start Learning Now
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Link>
            <a
              href="#features"
              className="inline-flex items-center gap-2 h-14 px-10 rounded-full border border-white/20 text-white font-medium hover:bg-white/5 transition-colors"
            >
              <Play className="w-5 h-5" />
              Watch Demo
            </a>
          </div>
        </motion.div>
      </div>
    </section>
  );
}

export function HeroPage() {
  const user = useUser();
  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ["start start", "end start"]
  });

  const heroOpacity = useTransform(scrollYProgress, [0, 0.5], [1, 0]);
  const heroScale = useTransform(scrollYProgress, [0, 0.5], [1, 0.95]);
  const heroY = useTransform(scrollYProgress, [0, 0.5], [0, -50]);

  return (
    <div className="bg-black min-h-screen text-white font-sans selection:bg-white/20">
      <Interactive3DBackground />

      <nav className="fixed top-0 inset-x-0 z-50 h-20 flex items-center border-b border-white/5 bg-black/60 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto w-full px-6 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-white rounded-lg flex items-center justify-center text-black font-bold text-base">K</div>
            <span className="font-semibold text-lg tracking-tight">Kuro</span>
            <span className="px-2.5 py-1 rounded-full bg-white/10 border border-white/10 text-[10px] font-medium tracking-widest text-white/70 uppercase">Alpha</span>
          </div>
          <div className="flex items-center gap-4">
            <Link to={user ? '/chat' : '/sign-in'} className="text-sm font-medium text-white/60 hover:text-white transition-colors hidden sm:block">
              {user ? 'Dashboard' : 'Sign In'}
            </Link>
            <Link
              to={user ? '/chat' : '/sign-in'}
              className="px-6 py-2.5 rounded-full bg-white text-black text-sm font-semibold hover:bg-white/90 transition-colors"
            >
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      <header ref={heroRef} className="relative min-h-screen flex items-center justify-center px-6 pt-20">
        <motion.div
          style={{ opacity: heroOpacity, scale: heroScale, y: heroY }}
          className="max-w-5xl mx-auto text-center relative z-10"
        >
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-white/20 bg-white/5 backdrop-blur-sm text-white/70 text-sm font-medium mb-8"
          >
            <Sparkles className="w-4 h-4" />
            <span>Reinventing Computer-Aided Instruction</span>
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.1 }}
            className="text-6xl md:text-8xl lg:text-9xl font-bold tracking-tighter mb-8"
          >
            Knowledge,<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-white via-white/80 to-white/60">
              Rendered.
            </span>
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="text-xl md:text-2xl text-white/50 max-w-2xl mx-auto mb-12 leading-relaxed"
          >
            A multi-modal learning engine. Generate videos, research reports, and practice exams instantly from your prompts.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            className="flex flex-col sm:flex-row items-center justify-center gap-4"
          >
            <Link
              to={user ? '/chat' : '/sign-in'}
              className="group h-14 px-10 rounded-full bg-white text-black font-semibold flex items-center gap-3 hover:scale-105 transition-all"
            >
              Try Alpha Free
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Link>
            <a
              href="#features"
              className="h-14 px-10 rounded-full border border-white/20 text-white hover:bg-white/5 transition-colors flex items-center gap-3"
            >
              <Play className="w-5 h-5" />
              Watch Demo
            </a>
          </motion.div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 1, delay: 0.5 }}
          className="absolute bottom-10 left-1/2 -translate-x-1/2"
        >
          <motion.div
            animate={{ y: [0, 10, 0] }}
            transition={{ duration: 2, repeat: Infinity }}
            className="flex flex-col items-center gap-2 text-white/30"
          >
            <span className="text-xs uppercase tracking-widest">Scroll to explore</span>
            <div className="w-6 h-10 rounded-full border-2 border-white/20 flex justify-center pt-2">
              <motion.div
                animate={{ y: [0, 12, 0], opacity: [1, 0, 1] }}
                transition={{ duration: 2, repeat: Infinity }}
                className="w-1.5 h-1.5 rounded-full bg-white/40"
              />
            </div>
          </motion.div>
        </motion.div>
      </header>

      <div id="features">
        <HorizontalScrollSection />
      </div>
      
      <StatsSection />
      <ModeShowcase />
      <CodePreviewSection />
      <TargetUsersSection />
      <ScienceSection />
      <FinalCTA />

      <footer className="py-12 border-t border-white/5">
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex flex-col md:flex-row justify-between items-center gap-6">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-white rounded-lg flex items-center justify-center text-black font-bold text-sm">K</div>
              <span className="font-medium">Kuro</span>
            </div>
            <div className="flex gap-8 text-sm text-white/40">
              <a href="#" className="hover:text-white/60 transition-colors">Privacy</a>
              <a href="#" className="hover:text-white/60 transition-colors">Terms</a>
              <a href="#" className="hover:text-white/60 transition-colors">Twitter</a>
              <a href="#" className="hover:text-white/60 transition-colors">GitHub</a>
            </div>
            <p className="text-sm text-white/30">&copy; 2025 Kuro Inc.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
