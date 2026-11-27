import React, { useRef, useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { motion, useScroll, useTransform, useMotionValue, useMotionTemplate } from 'framer-motion';
import {
  ArrowRight, Play, Sparkles, Brain, Zap, GraduationCap, Globe, Code, Copy,
  MessageSquare, Search, Layers, CheckCircle2, Video, BookOpen, FileCode,
  Mic, ChevronRight, Terminal, Cpu, Star,
  Shield, Zap as ZapIcon, Activity
} from 'lucide-react';
import { useUser } from '@supabase/auth-helpers-react';

import { VideoLoadingAnimation } from './VideoLoadingAnimation';
import { FlashcardLoadingAnimation } from './FlashcardLoadingAnimation';
import { ExamLoadingAnimation } from './ExamLoadingAnimation';
import { WebSearchAnimation } from './WebSearchAnimation';
import AIOrbVisualizer from './AIOrbVisualizer';
import GraphBackground from './GraphBackground';
import { KuroLogo } from './KuroLogo';
import { cn } from '../utils/cn';

function GlowCard({ children, className }: { children: React.ReactNode; className?: string }) {
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);
  const background = useMotionTemplate`radial-gradient(600px circle at ${mouseX}px ${mouseY}px, rgba(255,255,255,0.06), transparent 80%)`;

  function handleMouseMove({ currentTarget, clientX, clientY }: React.MouseEvent) {
    const { left, top } = currentTarget.getBoundingClientRect();
    mouseX.set(clientX - left);
    mouseY.set(clientY - top);
  }

  return (
    <motion.div
      onMouseMove={handleMouseMove}
      className={cn(
        "group relative rounded-2xl border border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl overflow-hidden",
        "hover:border-gray-300 dark:hover:border-white/10 transition-colors duration-200",
        className
      )}
    >
      <motion.div
        className="pointer-events-none absolute -inset-px rounded-2xl opacity-0 transition duration-500 group-hover:opacity-100"
        style={{ background }}
      />
      {children}
    </motion.div>
  );
}

function DashboardPreview() {
  return (
    <div className="relative w-full max-w-6xl mx-auto mt-20 px-4">
      <div className="relative group">
        <GlowCard className="relative aspect-[16/10] w-full shadow-xl overflow-hidden">
          <div className="flex h-full">
            <div className="w-16 md:w-64 border-r border-gray-200 dark:border-white/5 bg-gray-100/50 dark:bg-black/40 p-4 flex flex-col gap-6">
              <div className="flex items-center gap-3 px-2">
                <div className="w-8 h-8 rounded-lg bg-gray-200 dark:bg-white/10" />
                <div className="hidden md:block w-24 h-4 bg-gray-200 dark:bg-white/10 rounded" />
              </div>
              <div className="space-y-2">
                {[1, 2, 3, 4, 5].map(i => (
                  <div key={i} className="flex items-center gap-3 px-2 py-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/5 transition-colors">
                    <div className="w-5 h-5 rounded bg-gray-200 dark:bg-white/10" />
                    <div className="hidden md:block flex-1 h-3 bg-gray-200/80 dark:bg-white/5 rounded" />
                  </div>
                ))}
              </div>
            </div>
            <div className="flex-1 bg-white dark:bg-[#050505] p-6 md:p-8 space-y-8">
              <div className="flex justify-between items-center">
                <div className="space-y-2">
                  <div className="w-48 h-8 bg-gray-200 dark:bg-white/10 rounded-lg" />
                  <div className="w-32 h-4 bg-gray-100 dark:bg-white/5 rounded" />
                </div>
                <div className="flex gap-2">
                  <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-white/10" />
                  <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-white/10" />
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {[1, 2, 3].map(i => (
                  <div key={i} className="aspect-square rounded-xl bg-gray-50 dark:bg-white/[0.03] border border-gray-200 dark:border-white/5 p-4 space-y-4">
                    <div className="w-10 h-10 rounded-xl bg-gray-200 dark:bg-white/10" />
                    <div className="space-y-2">
                      <div className="w-full h-3 bg-gray-200 dark:bg-white/10 rounded" />
                      <div className="w-2/3 h-3 bg-gray-100 dark:bg-white/5 rounded" />
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex-1 rounded-xl bg-gray-50/80 dark:bg-white/[0.02] border border-gray-200 dark:border-white/5 p-6 relative overflow-hidden">
                <div className="space-y-4 relative">
                  <div className="w-full h-4 bg-gray-200 dark:bg-white/10 rounded" />
                  <div className="w-5/6 h-4 bg-gray-100 dark:bg-white/5 rounded" />
                  <div className="w-4/5 h-4 bg-gray-200 dark:bg-white/10 rounded" />
                </div>
              </div>
            </div>
          </div>
        </GlowCard>
      </div>
    </div>
  );
}

function VoiceAssistantSection() {
  return (
    <section className="py-32 md:py-48 relative overflow-hidden border-t border-gray-200 dark:border-white/5">
      <div className="max-w-7xl mx-auto px-6 relative z-10">
        <div className="grid md:grid-cols-2 gap-24 items-center">
          <div className="order-2 md:order-1">
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              whileInView={{ opacity: 1, scale: 1 }}
              transition={{ duration: 1 }}
              viewport={{ once: true }}
              className="relative aspect-square flex items-center justify-center"
            >
              <div className="w-full h-full p-12">
                <AIOrbVisualizer active={true} height="100%" />
              </div>
              <motion.div
                animate={{ y: [0, -10, 0] }}
                transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
                className="absolute top-1/4 -right-8 p-4 rounded-xl bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 backdrop-blur-xl"
              >
                <Mic className="w-5 h-5 text-gray-600 dark:text-white/60 mb-2" />
                <span className="text-xs font-mono text-gray-500 dark:text-white/60">Voice Active</span>
              </motion.div>
            </motion.div>
          </div>
          <div className="order-1 md:order-2">
            <motion.div
              initial={{ opacity: 0, x: 50 }}
              whileInView={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.8 }}
              viewport={{ once: true }}
            >
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-600 dark:text-white/70 text-xs font-medium mb-6 uppercase tracking-widest">
                Real-time Interaction
              </div>
              <h2 className="text-4xl md:text-6xl font-medium text-gray-900 dark:text-white mb-6 tracking-tight" data-huohuo-target>
                Kuro Voice.<br />
                <span className="text-gray-500 dark:text-white/30">Just talk to it.</span>
              </h2>
              <p className="text-lg text-gray-600 dark:text-white/50 mb-10 leading-relaxed">
                Experience ultra-low latency voice interaction. Kuro understands context, follows complex instructions, and can even operate your computer while you talk.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                {[
                  { icon: ZapIcon, title: "50ms Latency", desc: "Instant response times" },
                  { icon: Brain, title: "Context Aware", desc: "Remembers prior history" },
                  { icon: Shield, title: "Privacy First", desc: "Encrypted voice data" },
                  { icon: Activity, title: "Live Sync", desc: "Real-time visual feedback" }
                ].map((item, i) => (
                  <div key={i} className="space-y-3">
                    <div className="w-10 h-10 rounded-xl bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center">
                      <item.icon className="w-5 h-5 text-gray-700 dark:text-white/70" />
                    </div>
                    <h4 className="text-base font-semibold text-gray-900 dark:text-white">{item.title}</h4>
                    <p className="text-sm text-gray-500 dark:text-white/40">{item.desc}</p>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </section>
  );
}

function ClassroomSection() {
  return (
    <section className="py-32 md:py-48 relative overflow-hidden border-t border-gray-200 dark:border-white/5">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
          >
            <h2 className="text-4xl md:text-6xl font-medium text-gray-900 dark:text-white mb-4 tracking-tight" data-huohuo-target>
              Autonomous Classroom.
            </h2>
            <p className="text-lg text-gray-600 dark:text-white/40 max-w-3xl mx-auto">
              The first AI-driven learning environment that creates personalized courses, practice exams, and animated lectures from your requests.
            </p>
          </motion.div>
        </div>
        <div className="grid md:grid-cols-3 gap-8">
          {[
            { title: "Animated Lectures", desc: "Concepts explained through procedurally generated Manim animations that adapt to your level.", icon: Video, delay: 0 },
            { title: "Adaptive Exams", desc: "Practice assessments that identify your weaknesses and focus on the areas you need to improve.", icon: GraduationCap, delay: 0.1 },
            { title: "Study Schedule", desc: "Dynamic scheduling that integrates with your life to ensure you master any subject efficiently.", icon: BookOpen, delay: 0.2 }
          ].map((item, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: item.delay }}
              viewport={{ once: true }}
            >
              <GlowCard className="h-full flex flex-col group/card">
                <div className="aspect-video relative overflow-hidden bg-gray-100 dark:bg-white/5">
                  <div className="absolute inset-0 flex items-center justify-center">
                    <Play className="w-12 h-12 text-gray-400 dark:text-white/20 group-hover/card:scale-110 group-hover/card:text-white/40 transition-all" />
                  </div>
                  <div className="absolute bottom-0 inset-x-0 h-1 bg-gray-200 dark:bg-white/10">
                    <motion.div animate={{ width: ["0%", "100%", "0%"] }} transition={{ duration: 5, repeat: Infinity }} className="h-full bg-gray-400 dark:bg-white/30" />
                  </div>
                </div>
                <div className="p-6 space-y-4">
                  <div className="w-12 h-12 rounded-xl bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center">
                    <item.icon className="w-6 h-6 text-gray-700 dark:text-white/70" />
                  </div>
                  <h3 className="text-xl font-semibold text-gray-900 dark:text-white">{item.title}</h3>
                  <p className="text-gray-600 dark:text-white/50 leading-relaxed text-sm">{item.desc}</p>
                </div>
              </GlowCard>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function AgentZeroSection() {
  return (
    <section id="agent-zero" className="py-32 md:py-48 relative overflow-hidden border-t border-gray-200 dark:border-white/5">
      <div className="max-w-7xl mx-auto px-6">
        <div className="grid md:grid-cols-2 gap-24 items-center">
          <motion.div
            initial={{ opacity: 0, x: -50 }}
            whileInView={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
          >
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-500 dark:text-white/50 text-xs font-medium mb-6">
              <Terminal className="w-3 h-3" />
              <span>v1.0.0 Stable</span>
            </div>
            <h2 className="text-4xl md:text-6xl font-medium text-gray-900 dark:text-white mb-6 tracking-tight" data-huohuo-target>
              Agent Zero.
            </h2>
            <p className="text-lg text-gray-600 dark:text-white/50 mb-10 leading-relaxed">
              The world's most capable autonomous agent. It doesn't just chat—it performs tasks across your entire system, from web navigation to complex file operations.
            </p>
            <div className="space-y-5">
              {[
                { title: "Native File Control", desc: "Read, write, and manage files securely" },
                { title: "Autonomous Browser", desc: "Navigate the web like a human would" },
                { title: "Code Execution", desc: "Run and debug applications in real-time" },
                { title: "Universal Integration", desc: "Connect with any tool via MCP protocol" }
              ].map((item, i) => (
                <div key={i} className="flex gap-4">
                  <div className="mt-1 w-6 h-6 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center flex-shrink-0">
                    <CheckCircle2 className="w-3.5 h-3.5 text-gray-500 dark:text-white/50" />
                  </div>
                  <div>
                    <h4 className="text-base font-semibold text-gray-900 dark:text-white">{item.title}</h4>
                    <p className="text-sm text-gray-500 dark:text-white/40">{item.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            whileInView={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className="relative"
          >
            <GlowCard className="aspect-square flex items-center justify-center p-12">
              <div className="relative w-full h-full flex items-center justify-center">
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 30, repeat: Infinity, ease: "linear" }}
                  className="absolute inset-0 border-2 border-dashed border-gray-200 dark:border-white/10 rounded-full"
                />
                <motion.div
                  animate={{ rotate: -360 }}
                  transition={{ duration: 25, repeat: Infinity, ease: "linear" }}
                  className="absolute inset-12 border border-gray-200 dark:border-white/5 rounded-full"
                />
                <motion.div
                  animate={{ scale: [1, 1.05, 1] }}
                  transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
                  className="z-10 text-center"
                >
                  <Cpu className="w-20 h-20 text-gray-700 dark:text-white mb-4 mx-auto" />
                  <div className="text-2xl font-semibold text-gray-900 dark:text-white tracking-wide">AGENT ZERO</div>
                  <div className="text-xs font-medium text-gray-500 dark:text-white/30 mt-2 uppercase tracking-wider">Autonomous Core</div>
                </motion.div>
                {[0, 90, 180, 270].map((angle, i) => (
                  <motion.div
                    key={i}
                    className="absolute w-2.5 h-2.5 rounded-full bg-gray-400 dark:bg-white/40"
                    animate={{ rotate: 360, x: Math.cos(angle * Math.PI / 180) * 140, y: Math.sin(angle * Math.PI / 180) * 140 }}
                    transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                  />
                ))}
              </div>
            </GlowCard>
          </motion.div>
        </div>
      </div>
    </section>
  );
}

function HorizontalScrollSection() {
  const user = useUser();
  const containerRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"]
  });

  const x = useTransform(scrollYProgress, [0, 1], ["0%", "-85%"]);

  // Fix: Add a wheel listener to prevent vertical scroll when in the sticky zone
  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;

    const handleWheel = (e: WheelEvent) => {
      // Logic to determine if we should lock scroll
      // For now, standard sticky behavior is usually expected,
      // but if the user wants strictly horizontal feel, we can tweak it.
      // e.preventDefault(); // This would break the vertical scroll that drives the horizontal transform
    };

    // element.addEventListener('wheel', handleWheel, { passive: false });
    // return () => element.removeEventListener('wheel', handleWheel);
  }, []);

  const features = [
    {
      title: "Video Generation",
      description: "Watch concepts come to life with procedurally generated Manim animations that visualize abstract ideas instantly.",
      icon: Video,
      gradient: "from-blue-500/20 to-cyan-500/20",
      demo: <VideoLoadingAnimation onComplete={() => {}} sessionId="demo" demoMode={true} />
    },
    {
      title: "Deep Research",
      description: "Autonomous agents that crawl, analyze, and synthesize information from across the entire web in seconds.",
      icon: Globe,
      gradient: "from-purple-500/20 to-pink-500/20",
      demo: (
        <div className="p-4 w-full">
          <WebSearchAnimation
            prompt="Latest advances in AI 2026"
            sources={[
              { domain: "openai.com", url: "https://openai.com" },
              { domain: "google.com", url: "https://google.com" },
              { domain: "arxiv.org", url: "https://arxiv.org" },
              { domain: "mit.edu", url: "https://mit.edu" },
            ]}
          />
        </div>
      )
    },
    {
      title: "Flashcard Engine",
      description: "Transform any document or conversation into a structured spaced-repetition system automatically.",
      icon: Layers,
      gradient: "from-orange-500/20 to-red-500/20",
      demo: <FlashcardLoadingAnimation durationMs={8000} />
    },
    {
      title: "Practice Exams",
      description: "AI-generated assessments tailored to your exact learning path with step-by-step reasoning for every answer.",
      icon: GraduationCap,
      gradient: "from-green-500/20 to-emerald-500/20",
      demo: <ExamLoadingAnimation />
    },
  ];

  return (
    <section ref={containerRef} className="relative h-[600vh] bg-white dark:bg-[#050505]">
      <div className="sticky top-0 h-screen flex items-center overflow-hidden">
        <div className="absolute inset-0 flex items-center justify-center opacity-[0.03] dark:opacity-[0.02] pointer-events-none select-none">
          <span className="text-[40vw] font-black tracking-tighter uppercase whitespace-nowrap text-gray-900 dark:text-white">Capabilities</span>
        </div>
        <motion.div ref={scrollRef} style={{ x }} className="flex gap-16 px-24 items-center h-full">
          <div className="flex-shrink-0 w-[50vw] flex flex-col justify-center">
            <motion.div initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }} viewport={{ once: true }}>
              <span className="text-xs font-medium uppercase tracking-widest text-gray-500 dark:text-white/30 mb-6 block">Unrivaled Power</span>
              <h2 className="text-5xl md:text-8xl font-medium tracking-tight text-gray-900 dark:text-white mb-8 leading-[0.9]" data-huohuo-target>
                Everything<br />
                <span className="text-gray-500 dark:text-white/20">Integrated.</span>
              </h2>
              <p className="text-xl text-gray-600 dark:text-white/40 max-w-xl leading-relaxed">
                Kuro isn't just a chatbot. It's an entire ecosystem of autonomous tools designed to augment human intelligence.
              </p>
            </motion.div>
          </div>
          {features.map((feature, idx) => (
            <GlowCard key={idx} className="flex-shrink-0 w-[560px] h-[700px] flex flex-col hover:scale-[1.01] transition-transform duration-300">
              <div className={`h-[420px] bg-gradient-to-br ${feature.gradient} overflow-hidden relative group`}>
                <div className="absolute inset-0 bg-white/80 dark:bg-black/40 backdrop-blur-[2px]" />
                <div className="w-full h-full flex items-center justify-center p-8 relative z-10 transition-transform duration-500 group-hover:scale-105">
                  {feature.demo}
                </div>
              </div>
              <div className="flex-1 p-8 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-4 mb-4">
                    <div className="p-3 rounded-xl bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                      <feature.icon className="w-6 h-6 text-gray-700 dark:text-white/80" />
                    </div>
                    <span className="text-xs font-medium text-gray-400 dark:text-white/20 uppercase tracking-widest">Protocol 0{idx + 1}</span>
                  </div>
                  <h3 className="text-2xl font-semibold text-gray-900 dark:text-white mb-4" data-huohuo-target>{feature.title}</h3>
                  <p className="text-base text-gray-600 dark:text-white/50 leading-relaxed">{feature.description}</p>
                </div>
                <div className="flex items-center gap-3 text-gray-500 dark:text-white/30 text-sm font-medium group/link cursor-pointer hover:text-gray-900 dark:hover:text-white transition-colors">
                  <span className="uppercase tracking-widest">System Documentation</span>
                  <ChevronRight className="w-4 h-4 group-hover/link:translate-x-2 transition-transform" />
                </div>
              </div>
            </GlowCard>
          ))}
          <div className="flex-shrink-0 w-[40vw] flex flex-col items-center justify-center">
            <motion.div initial={{ opacity: 0, scale: 0.9 }} whileInView={{ opacity: 1, scale: 1 }} className="text-center" viewport={{ once: true }}>
              <div className="w-20 h-20 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center mx-auto mb-6">
                <Sparkles className="w-8 h-8 text-gray-500 dark:text-white/40" />
              </div>
              <h3 className="text-2xl font-semibold text-gray-900 dark:text-white mb-3">Ready for more?</h3>
              <p className="text-gray-600 dark:text-white/40 mb-8 text-sm">Discover the full potential of Agent Zero.</p>
              <Link
                to={user ? '/chat' : '/sign-in'}
                className="inline-flex items-center gap-2 px-8 py-3.5 rounded-xl bg-gray-900 dark:bg-white text-white dark:text-gray-900 font-semibold hover:opacity-90 transition-opacity"
              >
                Get Started
                <ArrowRight className="w-4 h-4" />
              </Link>
            </motion.div>
          </div>
        </motion.div>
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
    <section className="py-32 md:py-48 relative overflow-hidden border-t border-gray-200 dark:border-white/5 bg-gray-50/50 dark:bg-[#050505]">
      <div className="max-w-7xl mx-auto px-6 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <span className="text-xs font-medium uppercase tracking-widest text-gray-500 dark:text-white/30 mb-4 block">Modality</span>
          <h2 className="text-4xl md:text-6xl font-medium text-gray-900 dark:text-white mb-6 tracking-tight" data-huohuo-target>
            12 Specialized Modes
          </h2>
          <p className="text-lg text-gray-600 dark:text-white/40 max-w-2xl mx-auto">
            Kuro transforms its entire interface and logic based on the specific task you're performing.
          </p>
        </motion.div>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          {modes.map((mode, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: idx * 0.04 }}
              viewport={{ once: true }}
              whileHover={{ y: -4, scale: 1.02 }}
              className="group"
            >
              <GlowCard className="p-6 text-center cursor-pointer h-full flex flex-col justify-center">
                <div className="w-14 h-14 mx-auto mb-4 rounded-xl bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center group-hover:bg-gray-200 dark:group-hover:bg-white/10 transition-colors duration-200">
                  <mode.icon className="w-7 h-7 text-gray-700 dark:text-white/70 group-hover:text-gray-900 dark:group-hover:text-white transition-colors" />
                </div>
                <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-1">{mode.name}</h3>
                <p className="text-xs text-gray-500 dark:text-white/30 leading-snug">{mode.desc}</p>
              </GlowCard>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function TestimonialsSection() {
  const testimonials = [
    { name: "Alex Chen", role: "Software Engineer", content: "Agent Zero handled my entire dev environment setup via voice. Genuinely felt like the future.", avatar: "AC" },
    { name: "Sarah Jenkins", role: "Medical Student", content: "The autonomous classroom created a 4-week pathology course for me with animations. It saved my finals.", avatar: "SJ" },
    { name: "Marcus Thorne", role: "Researcher", content: "The deep research mode crawls sources I didn't even know existed. The synthesis is top-tier.", avatar: "MT" },
    { name: "Elena Rossi", role: "Product Designer", content: "Cloning websites into working React code in seconds is a game changer for prototyping.", avatar: "ER" }
  ];

  return (
    <section className="py-32 md:py-48 relative border-t border-gray-200 dark:border-white/5 bg-white dark:bg-[#050505]">
      <div className="max-w-7xl mx-auto px-6">
        <div className="flex flex-col md:flex-row justify-between items-end gap-12 mb-16">
          <div>
            <span className="text-xs font-medium uppercase tracking-widest text-gray-500 dark:text-white/30 mb-4 block">Social Proof</span>
            <h2 className="text-4xl md:text-6xl font-medium text-gray-900 dark:text-white tracking-tight" data-huohuo-target>
              Loved by<br />
              <span className="text-gray-500 dark:text-white/20">Innovators.</span>
            </h2>
          </div>
          <div className="flex gap-4 items-center">
            <div className="flex -space-x-3">
              {[1, 2, 3, 4, 5].map(i => (
                <div key={i} className="w-10 h-10 rounded-full border-2 border-white dark:border-[#050505] bg-gray-200 dark:bg-white/10 flex items-center justify-center text-xs font-semibold text-gray-500 dark:text-white/40">
                  {i}
                </div>
              ))}
            </div>
            <div className="text-right">
              <div className="text-xl font-semibold text-gray-900 dark:text-white">50k+</div>
              <div className="text-xs text-gray-500 dark:text-white/30 uppercase tracking-widest font-medium">Active Users</div>
            </div>
          </div>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {testimonials.map((t, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, scale: 0.98 }}
              whileInView={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: i * 0.08 }}
              viewport={{ once: true }}
            >
              <GlowCard className="p-6 h-full flex flex-col justify-between">
                <div>
                  <div className="flex gap-1 mb-4">
                    {[1, 2, 3, 4, 5].map(s => <Star key={s} className="w-4 h-4 text-amber-400 dark:text-amber-500/80 fill-amber-400 dark:fill-amber-500/50" />)}
                  </div>
                  <p className="text-base text-gray-700 dark:text-white/70 italic leading-relaxed mb-6">"{t.content}"</p>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center font-semibold text-gray-600 dark:text-white/40 text-sm">
                    {t.avatar}
                  </div>
                  <div>
                    <div className="font-semibold text-gray-900 dark:text-white text-sm">{t.name}</div>
                    <div className="text-xs text-gray-500 dark:text-white/30 uppercase tracking-wider">{t.role}</div>
                  </div>
                </div>
              </GlowCard>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function HeroPage() {
  const user = useUser();
  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress: heroScrollProgress } = useScroll({
    target: heroRef,
    offset: ["start start", "end start"]
  });
  const heroOpacity = useTransform(heroScrollProgress, [0, 0.7], [1, 0]);
  const heroScale = useTransform(heroScrollProgress, [0, 0.7], [1, 0.96]);
  const heroY = useTransform(heroScrollProgress, [0, 0.7], [0, -60]);

  return (
    <div className="dark min-h-screen">
      <GraphBackground className="min-h-screen font-sans text-gray-900 dark:text-white dark:selection:bg-white/20 selection:bg-gray-900/20">
        <div className="flex min-h-screen flex-col bg-white dark:bg-[#050505] overflow-x-hidden">

          <nav className="fixed top-0 inset-x-0 z-[100] h-16 flex items-center border-b border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl">
            <div className="max-w-7xl mx-auto w-full px-6 flex justify-between items-center">
              <div className="flex items-center gap-3">
                <KuroLogo size={28} />
                <span className="font-medium text-lg tracking-tight text-gray-900 dark:text-white/90">Kuro</span>
                <span className="px-2.5 py-1 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/5 text-[10px] font-medium text-gray-500 dark:text-white/50 uppercase tracking-wider hidden sm:inline-block">
                  Autonomous
                </span>
              </div>
              <div className="flex items-center gap-4">
                <Link
                  to={user ? '/chat' : '/sign-in'}
                  className="text-sm font-medium text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white transition-colors hidden sm:block"
                >
                  {user ? 'Dashboard' : 'Sign In'}
                </Link>
                <Link
                  to={user ? '/chat' : '/sign-in'}
                  className="group flex items-center gap-2 px-5 py-2.5 text-sm font-medium bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 text-gray-900 dark:text-white/90 rounded-xl transition-all duration-200 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10"
                >
                  Launch Platform
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
                </Link>
              </div>
            </div>
          </nav>

          <header ref={heroRef} className="relative min-h-[100vh] flex flex-col items-center justify-center px-6 pt-24 pb-16">
            <motion.div
              style={{ opacity: heroOpacity, scale: heroScale, y: heroY }}
              className="max-w-3xl mx-auto text-center relative z-20"
            >
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-gray-200 dark:border-white/5 bg-gray-100 dark:bg-white/5 text-gray-500 dark:text-white/50 text-xs font-medium mb-8"
              >
                <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 dark:bg-emerald-400 animate-pulse" />
                <span>Kuro Network Online</span>
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 24 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.1, ease: [0.23, 1, 0.32, 1] }}
                className="text-4xl md:text-5xl font-medium tracking-tight mb-6"
                data-huohuo-target
              >
                <span className="shimmer-text">How can we help you today?</span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.2 }}
                className="text-lg text-gray-600 dark:text-white/50 max-w-xl mx-auto mb-10 leading-relaxed"
              >
                The ultimate autonomous platform. From Voice AI to Agent Zero, Kuro orchestrates the future of computing.
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.35 }}
                className="flex flex-col sm:flex-row items-center justify-center gap-4"
              >
                <Link
                  to={user ? '/chat' : '/sign-in'}
                  className="group flex items-center gap-2 w-full sm:w-auto justify-center px-6 py-3.5 rounded-xl bg-gray-900 dark:bg-white text-white dark:text-gray-900 font-medium text-sm hover:opacity-90 transition-opacity border border-gray-900 dark:border-white"
                >
                  {user ? 'Open Chat' : 'Get Started'}
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
                </Link>
                <a
                  href="#agent-zero"
                  className="flex items-center gap-2 px-6 py-3.5 rounded-xl border border-gray-200 dark:border-white/5 bg-gray-100 dark:bg-white/5 text-gray-700 dark:text-white/80 font-medium text-sm hover:bg-gray-200 dark:hover:bg-white/10 transition-colors"
                >
                  System Overview
                </a>
              </motion.div>
            </motion.div>

            <motion.div style={{ opacity: heroOpacity, y: heroY }} className="w-full relative z-10 mt-16">
              <DashboardPreview />
            </motion.div>

            <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-20">
              <motion.div
                animate={{ y: [0, 8, 0] }}
                transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
                className="flex flex-col items-center gap-3 text-gray-400 dark:text-white/20"
              >
                <div className="w-px h-20 bg-gradient-to-b from-transparent via-currentColor to-transparent" />
                <span className="text-[10px] uppercase tracking-widest font-medium">Scroll</span>
              </motion.div>
            </div>
          </header>

      <div id="voice">
        <VoiceAssistantSection />
      </div>

      <div id="agent-zero">
        <AgentZeroSection />
      </div>

      <div id="classroom">
        <ClassroomSection />
      </div>

      <div id="features">
        <HorizontalScrollSection />
      </div>
      
      <ModeShowcase />

      <TestimonialsSection />
      
      <section className="py-32 md:py-48 border-t border-gray-200 dark:border-white/5 bg-gray-50/50 dark:bg-[#030303]">
        <div className="max-w-7xl mx-auto px-6 text-center">
          <motion.div
            initial={{ opacity: 0, scale: 0.98 }}
            whileInView={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl md:text-6xl font-medium text-gray-900 dark:text-white mb-12 tracking-tight" data-huohuo-target>Enterprise Grade.</h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              {[
                { label: "Network Uptime", value: "99.99%" },
                { label: "Global Latency", value: "<45ms" },
                { label: "Data Security", value: "E2EE" },
                { label: "Agent Speed", value: "10x" }
              ].map((stat, i) => (
                <div key={i} className="p-8 rounded-2xl bg-white dark:bg-white/[0.02] border border-gray-200 dark:border-white/5 shadow-sm">
                  <div className="text-3xl md:text-4xl font-semibold text-gray-900 dark:text-white mb-2">{stat.value}</div>
                  <div className="text-xs text-gray-500 dark:text-white/20 uppercase tracking-widest font-medium">{stat.label}</div>
                </div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      <footer className="py-24 border-t border-gray-200 dark:border-white/5 bg-white dark:bg-[#050505] relative overflow-hidden">
        <div className="max-w-7xl mx-auto px-6 relative z-10">
          <div className="flex flex-col md:flex-row justify-between items-start gap-16">
            <div className="max-w-sm">
              <div className="flex items-center gap-3 mb-6">
                <KuroLogo size={28} />
                <span className="font-semibold text-xl tracking-tight text-gray-900 dark:text-white">Kuro</span>
              </div>
              <p className="text-gray-600 dark:text-white/30 text-sm leading-relaxed mb-8">
                Empowering the next generation of autonomous computing. Built for developers, researchers, and learners of the future.
              </p>
              <div className="flex gap-3">
                {[1, 2, 3, 4].map(i => (
                  <div key={i} className="w-9 h-9 rounded-lg border border-gray-200 dark:border-white/10 flex items-center justify-center hover:bg-gray-100 dark:hover:bg-white/5 transition-colors cursor-pointer">
                    <div className="w-3 h-3 bg-gray-400 dark:bg-white/20 rounded-sm" />
                  </div>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-12 md:gap-16">
              <div className="space-y-4">
                <h4 className="text-xs font-semibold text-gray-900 dark:text-white uppercase tracking-widest">Core System</h4>
                <ul className="space-y-3 text-sm text-gray-500 dark:text-white/30">
                  <li><a href="#agent-zero" className="hover:text-gray-900 dark:hover:text-white transition-colors">Agent Zero</a></li>
                  <li><a href="#voice" className="hover:text-gray-900 dark:hover:text-white transition-colors">Voice Modality</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">MCP Integration</a></li>
                  <li><a href="#classroom" className="hover:text-gray-900 dark:hover:text-white transition-colors">Classroom</a></li>
                </ul>
              </div>
              <div className="space-y-4">
                <h4 className="text-xs font-semibold text-gray-900 dark:text-white uppercase tracking-widest">Platform</h4>
                <ul className="space-y-3 text-sm text-gray-500 dark:text-white/30">
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Open Source</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Documentation</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">API Reference</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Status</a></li>
                </ul>
              </div>
              <div className="space-y-4">
                <h4 className="text-xs font-semibold text-gray-900 dark:text-white uppercase tracking-widest">Company</h4>
                <ul className="space-y-3 text-sm text-gray-500 dark:text-white/30">
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Vision</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Changelog</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Contact</a></li>
                  <li><a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Careers</a></li>
                </ul>
              </div>
            </div>
          </div>
          <div className="mt-16 pt-8 border-t border-gray-200 dark:border-white/5 flex flex-col md:flex-row justify-between items-center gap-6">
            <div className="flex items-center gap-4">
              <p className="text-xs text-gray-500 dark:text-white/20 uppercase tracking-widest font-medium">&copy; 2026 Kuro</p>
              <div className="w-1 h-1 rounded-full bg-gray-300 dark:bg-white/10" />
              <p className="text-xs text-gray-500 dark:text-white/20 uppercase tracking-widest font-medium">Built for the future</p>
            </div>
            <div className="flex gap-8 text-xs text-gray-500 dark:text-white/20 uppercase tracking-widest font-medium">
              <a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Privacy</a>
              <a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Security</a>
              <a href="#" className="hover:text-gray-900 dark:hover:text-white transition-colors">Terms</a>
            </div>
          </div>
        </div>
      </footer>
        </div>
      </GraphBackground>
    </div>
  );
}
