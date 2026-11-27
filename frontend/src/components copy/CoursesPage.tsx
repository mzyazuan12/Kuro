import { useState, useEffect, useMemo } from 'react';
import { BookOpen, FileText, GraduationCap, Award, Download, ChevronRight, Clock, Lock, CheckCircle2, ArrowLeft, HelpCircle, Play, Share, Calendar } from 'lucide-react';
import { useUser } from '@supabase/auth-helpers-react';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { MathMarkdown } from './MathMarkdown';
import GraphBackground from './GraphBackground';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '../utils/cn';
import { useSearchParams, useNavigate } from 'react-router-dom';

interface CourseModule {
  module_number: number;
  module_title: string;
  module_description: string;
  notes?: {
    content: string;
    key_concepts?: string[];
    examples?: string[];
  };
  quiz?: {
    title: string;
    questions: Array<{
      question: string;
      options: Record<string, string>;
      correct_answer: string;
      explanation: string;
    }>;
  };
}

interface Course {
  id: string;
  course_title: string;
  course_description: string;
  estimated_hours?: number;
  modules?: CourseModule[];
  final_exam?: {
    title: string;
    questions: Array<{
      question: string;
      options: Record<string, string>;
      correct_answer: string;
      explanation: string;
    }>;
    passing_score_percentage: number;
  };
  certificate_template?: {
    title: string;
    text: string;
    date_format: string;
  };
  createdAt?: string;
}

interface CourseProgress {
  completedNotes: Set<number>;
  completedQuizzes: Set<number>;
  completedExam: boolean;
  quizAnswers: Record<number, Record<number, string>>;
  examAnswers: Record<number, string>;
}

export function CoursesPage() {
  const { conversations } = useChatStore();
  const { addCertificate } = useUIStore();
  const user = useUser();
  const [courses, setCourses] = useState<Course[]>([]);
  const [selectedCourse, setSelectedCourse] = useState<Course | null>(null);
  const [selectedModule, setSelectedModule] = useState<number | null>(null);
  const [showExam, setShowExam] = useState(false);
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const getCourseProgress = (courseId: string): CourseProgress => {
    const stored = localStorage.getItem(`course_progress_${courseId}`);
    if (stored) {
      try {
        const parsed = JSON.parse(stored);
        return {
          completedNotes: new Set(parsed.completedNotes || parsed.completedModules || []),
          completedQuizzes: new Set(parsed.completedQuizzes || []),
          completedExam: parsed.completedExam || false,
          quizAnswers: parsed.quizAnswers || {},
          examAnswers: parsed.examAnswers || {},
        };
      } catch {
        return { completedNotes: new Set(), completedQuizzes: new Set(), completedExam: false, quizAnswers: {}, examAnswers: {} };
      }
    }
    return { completedNotes: new Set(), completedQuizzes: new Set(), completedExam: false, quizAnswers: {}, examAnswers: {} };
  };

  const [courseProgress, setCourseProgress] = useState<CourseProgress>(() => {
    if (selectedCourse) return getCourseProgress(selectedCourse.id);
    return { completedNotes: new Set(), completedQuizzes: new Set(), completedExam: false, quizAnswers: {}, examAnswers: {} };
  });

  const saveCourseProgress = (courseId: string, progress: CourseProgress) => {
    localStorage.setItem(
      `course_progress_${courseId}`,
      JSON.stringify({
        completedNotes: Array.from(progress.completedNotes),
        completedQuizzes: Array.from(progress.completedQuizzes),
        completedExam: progress.completedExam,
        quizAnswers: progress.quizAnswers,
        examAnswers: progress.examAnswers,
      })
    );
  };

  useEffect(() => {
    const extractedCourses: Course[] = [];
    conversations.forEach(conv => {
      conv.messages?.forEach(msg => {
        if (msg.role === 'assistant' && (msg as any).course) {
          extractedCourses.push({
            id: msg.id || crypto.randomUUID(),
            ...(msg as any).course,
            createdAt: msg.timestamp,
          });
        }
      });
    });
    setCourses(extractedCourses);

    const courseId = searchParams.get('courseId');
    if (courseId && extractedCourses.length > 0) {
      const course = extractedCourses.find(c => c.id === courseId);
      if (course) {
        setSelectedCourse(course);
        setCourseProgress(getCourseProgress(course.id));
        navigate('/courses', { replace: true });
      }
    }
  }, [conversations, searchParams, navigate]);

  useEffect(() => {
    if (selectedCourse) {
      setCourseProgress(getCourseProgress(selectedCourse.id));
    }
  }, [selectedCourse]);

  const handleDownloadCourse = (course: Course) => {
    const blob = new Blob([JSON.stringify(course, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${course.course_title.replace(/[^a-z0-9]/gi, '_')}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const isModuleUnlocked = (moduleNumber: number): boolean => {
    if (moduleNumber === 1) return true;
    return courseProgress.completedNotes.has(moduleNumber - 1);
  };

  const isExamUnlocked = (): boolean => {
    if (!selectedCourse || !selectedCourse.modules) return false;
    const totalModules = selectedCourse.modules.length;
    return courseProgress.completedQuizzes.size === totalModules;
  };

  const handleQuizSubmit = (moduleNumber: number, answers: Record<number, string>) => {
    if (!selectedCourse) return;
    const module = selectedCourse.modules?.find(m => m.module_number === moduleNumber);
    if (!module || !module.quiz) return;

    let correctCount = 0;
    module.quiz.questions.forEach((q, idx) => {
      if (answers[idx] === q.correct_answer) correctCount++;
    });

    const passingScore = Math.ceil((module.quiz.questions.length * 70) / 100);
    const passed = correctCount >= passingScore;

    const newProgress = {
      ...courseProgress,
      quizAnswers: { ...courseProgress.quizAnswers, [moduleNumber]: answers },
      completedQuizzes: passed 
        ? new Set([...courseProgress.completedQuizzes, moduleNumber])
        : courseProgress.completedQuizzes,
    };
    setCourseProgress(newProgress);
    saveCourseProgress(selectedCourse.id, newProgress);

    return { passed, correctCount, totalQuestions: module.quiz.questions.length };
  };

  const handleNotesComplete = (moduleNumber: number) => {
    if (!selectedCourse) return;
    const newProgress = {
      ...courseProgress,
      completedNotes: new Set([...courseProgress.completedNotes, moduleNumber]),
    };
    setCourseProgress(newProgress);
    saveCourseProgress(selectedCourse.id, newProgress);
  };

  const calculateOverallProgress = () => {
    if (!selectedCourse || !selectedCourse.modules) return 0;
    const totalModules = selectedCourse.modules.length;
    const notesWeight = 0.4;
    const quizzesWeight = 0.5;
    const examWeight = 0.1;
    
    const notesProgress = (courseProgress.completedNotes.size / totalModules) * notesWeight;
    const quizzesProgress = (courseProgress.completedQuizzes.size / totalModules) * quizzesWeight;
    const examProgress = courseProgress.completedExam ? examWeight : 0;
    
    return Math.round((notesProgress + quizzesProgress + examProgress) * 100);
  };

  const handleExamSubmit = (answers: Record<number, string>) => {
    if (!selectedCourse || !selectedCourse.final_exam) return;

    let correctCount = 0;
    selectedCourse.final_exam.questions.forEach((q, idx) => {
      if (answers[idx] === q.correct_answer) correctCount++;
    });

    const passingScore = Math.ceil(
      (selectedCourse.final_exam.questions.length * selectedCourse.final_exam.passing_score_percentage) / 100
    );
    const passed = correctCount >= passingScore;

    if (passed) {
      const newProgress = { ...courseProgress, completedExam: true, examAnswers: answers };
      setCourseProgress(newProgress);
      saveCourseProgress(selectedCourse.id, newProgress);
      
      addCertificate({
        userName: user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'Student',
        courseName: selectedCourse.course_title,
        date: new Date().toLocaleDateString('en-US', { 
          year: 'numeric', 
          month: 'long', 
          day: 'numeric' 
        })
      });
    }

    return { passed, correctCount, totalQuestions: selectedCourse.final_exam.questions.length };
  };

  const currentModule = useMemo(() => {
    if (selectedModule !== null && selectedCourse?.modules) {
      return selectedCourse.modules.find(m => m.module_number === selectedModule) || null;
    }
    return null;
  }, [selectedModule, selectedCourse]);

  return (
    <GraphBackground className="h-screen font-sans text-gray-900 dark:text-white overflow-hidden">
      <div className="flex h-full w-full bg-white dark:bg-[#050505] overflow-hidden">
        {/* Sidebar 1: My Courses */}
        <motion.div 
          initial={{ x: -320, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          className="w-[280px] shrink-0 flex flex-col border-r border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl"
        >
          <div className="p-5 flex flex-col gap-4">
            <div className="flex items-center justify-between pl-1">
              <span className="font-semibold text-lg tracking-tight text-gray-900 dark:text-white/90 flex items-center gap-2">
                <BookOpen className="w-5 h-5 text-gray-900 dark:text-white" />
                My Courses
              </span>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-gray-100 dark:bg-white/10 text-gray-600 dark:text-white/40 border border-gray-200 dark:border-white/10">
                {courses.length}
              </span>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto px-3 space-y-1 aesthetic-scrollbar">
            {courses.length === 0 ? (
              <div className="p-8 text-center">
                <p className="text-xs text-gray-500 dark:text-white/30 italic">
                  No courses found.
                </p>
              </div>
            ) : (
              courses.map((course) => (
                <button
                  key={course.id}
                  onClick={() => {
                    setSelectedCourse(course);
                    setCourseProgress(getCourseProgress(course.id));
                    setSelectedModule(null);
                    setShowExam(false);
                  }}
                  className={cn(
                    "w-full text-left px-3 py-3 rounded-xl transition-all duration-200 group border border-transparent",
                    selectedCourse?.id === course.id
                      ? "bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white border-gray-300 dark:border-white/5 shadow-sm"
                      : "text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                  )}
                >
                  <div className="font-semibold text-[13px] truncate mb-0.5">
                    {course.course_title}
                  </div>
                  <div className="text-[11px] opacity-60 line-clamp-1">
                    {course.course_description}
                  </div>
                </button>
              ))
            )}
          </div>

          {/* Schedule Navigation */}
          <div className="p-4 border-t border-gray-200 dark:border-white/5">
            <button
              onClick={() => navigate('/schedule')}
              className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
            >
              <Calendar className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
              <span>Canvas Schedule</span>
            </button>
          </div>
        </motion.div>

        {/* Sidebar 2: Course Content */}
        <AnimatePresence mode="wait">
          {selectedCourse && (
            <motion.div 
              initial={{ x: -20, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: -20, opacity: 0 }}
              className="w-[300px] shrink-0 flex flex-col border-r border-gray-200 dark:border-white/5 bg-gray-50/50 dark:bg-black/20 backdrop-blur-xl"
            >
              <div className="p-6 border-b border-gray-200 dark:border-white/5">
                  <h2 className="font-bold text-base text-gray-900 dark:text-white mb-3 line-clamp-1">
                    {selectedCourse.course_title}
                  </h2>
                  <div className="space-y-3">
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-gray-500 dark:text-white/40">
                        <span>Course Progress</span>
                        <span>{calculateOverallProgress()}%</span>
                      </div>
                        <div className="h-2 bg-gray-200 dark:bg-white/10 rounded-full overflow-hidden">
                          <motion.div 
                            className="h-full bg-gray-900 dark:bg-white"
                            initial={{ width: 0 }}
                            animate={{ width: `${calculateOverallProgress()}%` }}
                          />
                        </div>
                      </div>
                      <div className="flex gap-4 text-[10px]">
                        <div className="flex items-center gap-1.5">
                          <div className="w-2 h-2 rounded-full bg-gray-400 dark:bg-white/40" />
                          <span className="text-gray-500 dark:text-white/40">Notes: {courseProgress.completedNotes.size}/{selectedCourse.modules?.length || 0}</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <div className="w-2 h-2 rounded-full bg-gray-900 dark:bg-white" />
                          <span className="text-gray-500 dark:text-white/40">Quizzes: {courseProgress.completedQuizzes.size}/{selectedCourse.modules?.length || 0}</span>
                        </div>
                      </div>
                  </div>
                </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-1.5 aesthetic-scrollbar">
                <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 px-2 mb-2 uppercase tracking-widest">
                  Modules
                </div>
                  {selectedCourse.modules?.map((module) => {
                    const isUnlocked = isModuleUnlocked(module.module_number);
                    const notesCompleted = courseProgress.completedNotes.has(module.module_number);
                    const quizPassed = courseProgress.completedQuizzes.has(module.module_number);
                    const isSelected = selectedModule === module.module_number && !showExam;

                    return (
                      <div key={module.module_number} className="space-y-1">
                        <button
                          onClick={() => isUnlocked && (setSelectedModule(module.module_number), setShowExam(false))}
                          disabled={!isUnlocked}
                          className={cn(
                            "w-full text-left px-3 py-2.5 rounded-lg text-sm transition-all duration-200 flex items-center gap-3 group border border-transparent",
                            !isUnlocked
                              ? "opacity-30 cursor-not-allowed"
                              : isSelected
                                ? "bg-white dark:bg-white/10 border-gray-200 dark:border-white/10 text-gray-900 dark:text-white shadow-sm"
                                : "text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5"
                          )}
                        >
                            <div className={cn(
                              "w-6 h-6 rounded flex items-center justify-center shrink-0 text-[10px] font-bold border transition-colors",
                              isSelected ? "bg-gray-900 dark:bg-white border-gray-900 dark:border-white text-white dark:text-black" :
                              quizPassed ? "bg-gray-100 dark:bg-white/10 border-gray-300 dark:border-white/20 text-gray-900 dark:text-white" :
                              notesCompleted ? "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10 text-gray-500 dark:text-white/40" :
                              "bg-gray-100 dark:bg-white/5 border-gray-200 dark:border-white/10"
                            )}>
                              {!isUnlocked ? <Lock className="w-3 h-3" /> : quizPassed ? <CheckCircle2 className="w-3.5 h-3.5" /> : module.module_number}
                            </div>
                            <span className="font-medium truncate flex-1">{module.module_title}</span>
                            {notesCompleted && !quizPassed && (
                              <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 dark:bg-white/10 text-gray-500 dark:text-white/40">NOTES</span>
                            )}
                            {quizPassed && (
                              <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-900 dark:bg-white text-white dark:text-black">PASSED</span>
                            )}
                        </button>

                      {isSelected && module.quiz && (
                        <div className="ml-9 border-l border-gray-200 dark:border-white/10 pl-3 py-1 space-y-1">
                          <button
                            onClick={() => (setSelectedModule(module.module_number), setShowExam(false))}
                            className={cn(
                              "w-full text-left px-3 py-1.5 rounded-md text-[13px] flex items-center gap-2 transition-colors",
                              courseProgress.completedQuizzes.has(module.module_number)
                                ? "text-gray-900 dark:text-white bg-gray-100 dark:bg-white/5"
                                : "text-gray-500 dark:text-white/40 hover:bg-gray-100 dark:hover:bg-white/5"
                            )}
                          >
                            <HelpCircle className="w-3.5 h-3.5 opacity-60" />
                            <span>Module Quiz</span>
                            {courseProgress.completedQuizzes.has(module.module_number) && <CheckCircle2 className="w-3 h-3 ml-auto" />}
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}

                {selectedCourse.final_exam && (
                  <div className="mt-6 pt-4 border-t border-gray-200 dark:border-white/10">
                    <button
                      onClick={() => isExamUnlocked() && (setShowExam(true), setSelectedModule(null))}
                      disabled={!isExamUnlocked()}
                      className={cn(
                        "w-full text-left px-3 py-3 rounded-xl transition-all duration-200 flex items-center gap-3 group border",
                        !isExamUnlocked()
                          ? "opacity-30 cursor-not-allowed border-transparent"
                          : showExam
                            ? "bg-gray-900 dark:bg-white text-white dark:text-black border-gray-900 dark:border-white shadow-lg"
                            : "bg-gray-100 dark:bg-white/5 border-gray-200 dark:border-white/10 text-gray-900 dark:text-white hover:bg-gray-200 dark:hover:bg-white/10"
                      )}
                    >
                      <Award className="w-5 h-5 shrink-0" />
                      <div className="flex-1">
                        <div className="font-bold text-[13px]">Final Assessment</div>
                        <div className="text-[10px] opacity-60">Ready to certify</div>
                      </div>
                      <ChevronRight className={cn("w-4 h-4 transition-transform", showExam && "rotate-90")} />
                    </button>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main Workspace Area */}
        <div className="flex-1 flex flex-col min-w-0 bg-transparent overflow-hidden">
          <AnimatePresence mode="wait">
            {selectedCourse ? (
              <motion.div 
                key={selectedCourse.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className="flex-1 overflow-y-auto aesthetic-scrollbar"
              >
                <div className="max-w-4xl mx-auto px-8 py-12">
                  {/* Page Header */}
                  <div className="mb-12">
                    <div className="flex items-center justify-between mb-8">
                      <button
                        onClick={() => navigate('/chat')}
                        className="flex items-center gap-2 text-[13px] font-medium text-gray-500 dark:text-white/40 hover:text-gray-900 dark:hover:text-white transition-colors"
                      >
                        <ArrowLeft className="w-4 h-4" />
                        Back to Chat
                      </button>
                      <button
                        onClick={() => handleDownloadCourse(selectedCourse)}
                        className="flex items-center gap-2 px-4 py-2 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-[13px] font-semibold hover:opacity-90 transition-opacity"
                      >
                        <Download className="w-4 h-4" />
                        Export Course
                      </button>
                    </div>

                    <div className="space-y-4">
                      <h1 className="text-4xl font-bold text-gray-900 dark:text-white tracking-tight">
                        {selectedCourse.course_title}
                      </h1>
                      <p className="text-lg text-gray-600 dark:text-white/50 max-w-2xl font-medium leading-relaxed">
                        {selectedCourse.course_description}
                      </p>
                      
                      <div className="flex items-center gap-4 pt-2">
                        {selectedCourse.estimated_hours && (
                          <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-600 dark:text-white/60 text-[11px] font-bold uppercase tracking-wider">
                            <Clock className="w-3.5 h-3.5" />
                            {selectedCourse.estimated_hours} Hours
                          </div>
                        )}
                        <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-gray-900/5 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-900 dark:text-white text-[11px] font-bold uppercase tracking-wider">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          {selectedCourse.modules?.length || 0} Modules
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Dynamic Content */}
                  <AnimatePresence mode="wait">
                    {currentModule && !showExam ? (
                      <motion.div
                          key={`module-${selectedModule}`}
                          initial={{ opacity: 0, y: 20 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, scale: 0.98 }}
                        >
                          <ModuleContent
                            module={currentModule}
                            courseProgress={courseProgress}
                            onQuizSubmit={handleQuizSubmit}
                            onNotesComplete={handleNotesComplete}
                            isUnlocked={isModuleUnlocked(selectedModule!)}
                          />
                        </motion.div>
                    ) : showExam && selectedCourse.final_exam ? (
                      <motion.div
                        key="exam"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.98 }}
                      >
                        <ExamContent
                          exam={selectedCourse.final_exam}
                          courseProgress={courseProgress}
                          onExamSubmit={handleExamSubmit}
                          isUnlocked={isExamUnlocked()}
                        />
                      </motion.div>
                    ) : courseProgress.completedExam && selectedCourse.certificate_template ? (
                      <motion.div
                        key="certificate"
                        initial={{ opacity: 0, scale: 0.95 }}
                        animate={{ opacity: 1, scale: 1 }}
                      >
                        <CertificateContent certificate={selectedCourse.certificate_template} />
                      </motion.div>
                    ) : (
                      <div className="py-24 flex flex-col items-center justify-center text-center bg-gray-50/50 dark:bg-white/[0.02] border-2 border-dashed border-gray-200 dark:border-white/10 rounded-3xl">
                        <div className="w-16 h-16 bg-gray-900/5 dark:bg-white/5 rounded-2xl flex items-center justify-center mb-6 border border-gray-200 dark:border-white/10">
                          <Play className="w-8 h-8 text-gray-900 dark:text-white fill-gray-900 dark:fill-white" />
                        </div>
                        <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">Ready to Start Learning?</h3>
                        <p className="text-gray-500 dark:text-white/40 max-w-xs font-medium mb-8">
                          Choose a module from the list to begin your educational journey.
                        </p>
                      </div>
                    )}
                  </AnimatePresence>
                </div>
              </motion.div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
                <div className="w-20 h-20 bg-gray-100 dark:bg-white/5 rounded-3xl flex items-center justify-center mb-8 border border-gray-200 dark:border-white/10">
                  <BookOpen className="w-10 h-10 text-gray-900 dark:text-white" />
                </div>
                <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-3 tracking-tight">
                  Your Learning Dashboard
                </h2>
                <p className="text-lg text-gray-500 dark:text-white/40 max-w-md font-medium leading-relaxed mb-10">
                  Select a course from your library to resume or start a new chat to generate something fresh.
                </p>
                <button
                  onClick={() => navigate('/chat')}
                  className="px-8 py-3.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl font-bold transition-all shadow-lg active:scale-95"
                >
                  Start New Course
                </button>
              </div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </GraphBackground>
  );
}

function ModuleContent({ module, courseProgress, onQuizSubmit, onNotesComplete, isUnlocked }: any) {
  const [quizAnswers, setQuizAnswers] = useState<Record<number, string>>({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [quizResult, setQuizResult] = useState<any>(null);
  const quizCompleted = courseProgress.completedQuizzes.has(module.module_number);
  const notesCompleted = courseProgress.completedNotes.has(module.module_number);

  if (!isUnlocked) return null;

  const handleQuizSubmit = () => {
    const result = onQuizSubmit(module.module_number, quizAnswers);
    if (result) {
      setQuizResult(result);
      setQuizSubmitted(true);
    }
  };

  return (
    <div className="space-y-12">
      <section className="bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-2xl p-8 md:p-10 shadow-sm">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-10 h-10 bg-gray-100 dark:bg-white/5 rounded-xl flex items-center justify-center border border-gray-200 dark:border-white/10">
            <FileText className="w-5 h-5 text-gray-900 dark:text-white" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Study Notes</h2>
        </div>

        <div className="prose prose-zinc dark:prose-invert max-w-none prose-headings:font-bold prose-p:text-gray-600 dark:prose-p:text-white/70 prose-strong:text-gray-900 dark:prose-strong:text-white">
          <MathMarkdown content={module.notes?.content || ''} />
        </div>

        {module.notes?.key_concepts && (
          <div className="mt-12 grid grid-cols-1 md:grid-cols-2 gap-4">
            {module.notes.key_concepts.map((concept: string, i: number) => (
              <div key={i} className="flex items-start gap-3 p-4 bg-gray-50 dark:bg-white/[0.02] border border-gray-200 dark:border-white/5 rounded-xl group transition-colors">
                <div className="w-5 h-5 rounded-full bg-gray-900 dark:bg-white text-white dark:text-black flex items-center justify-center text-[10px] font-bold mt-0.5 shrink-0">
                  {i + 1}
                </div>
                <span className="text-sm font-medium text-gray-700 dark:text-white/80 leading-relaxed">
                  {concept}
                </span>
              </div>
            ))}
          </div>
        )}

          <div className="mt-12 pt-8 border-t border-gray-100 dark:border-white/5 flex justify-end">
            <button
              onClick={() => onNotesComplete(module.module_number)}
              disabled={notesCompleted}
              className={cn(
                "flex items-center gap-2 px-6 py-3 rounded-xl font-bold text-[13px] transition-all",
                notesCompleted
                  ? "bg-gray-100 dark:bg-white/10 border border-gray-200 dark:border-white/10 text-gray-900 dark:text-white cursor-default"
                  : "bg-gray-900 dark:bg-white text-white dark:text-black hover:opacity-90 shadow-md active:scale-95"
              )}
            >
              {notesCompleted ? (
                <><CheckCircle2 className="w-4 h-4" /> Notes Completed</>
              ) : (
                <>Mark as Studied <ChevronRight className="w-4 h-4" /></>
              )}
            </button>
          </div>
      </section>

      {module.quiz && (
        <section className="bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-2xl p-8 md:p-10 shadow-sm">
          <div className="flex items-center gap-3 mb-10">
            <div className="w-10 h-10 bg-gray-100 dark:bg-white/5 rounded-xl flex items-center justify-center border border-gray-200 dark:border-white/10">
              <GraduationCap className="w-5 h-5 text-gray-900 dark:text-white" />
            </div>
            <div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Module Quiz</h2>
              <p className="text-sm text-gray-500 dark:text-white/40 font-medium">Verify your understanding</p>
            </div>
          </div>

          <div className="space-y-10">
            {module.quiz.questions.map((q: any, qIdx: number) => {
              const selectedAnswer = quizAnswers[qIdx];
              const showAnswer = quizCompleted || (quizSubmitted && quizResult);

              return (
                <div key={qIdx} className="space-y-5">
                  <div className="flex gap-4">
                    <span className="flex-shrink-0 w-7 h-7 rounded-lg bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 flex items-center justify-center text-[11px] font-bold text-gray-500 dark:text-white/40">
                      Q{qIdx + 1}
                    </span>
                    <h4 className="text-lg font-semibold text-gray-900 dark:text-white leading-tight">
                      <MathMarkdown content={q.question} />
                    </h4>
                  </div>

                  <div className="grid grid-cols-1 gap-2.5 ml-11">
                    {Object.entries(q.options).map(([key, value]: any) => {
                      const isSelected = selectedAnswer === key;
                      const isCorrect = q.correct_answer === key;
                      const showCorrect = showAnswer && isCorrect;
                      const showIncorrect = showAnswer && isSelected && !isCorrect;

                      return (
                        <button
                          key={key}
                          onClick={() => !showAnswer && setQuizAnswers({ ...quizAnswers, [qIdx]: key })}
                          className={cn(
                            "flex items-center gap-4 p-4 rounded-xl border transition-all text-left",
                            !showAnswer 
                              ? isSelected 
                                ? "bg-gray-100 dark:bg-white/10 border-gray-900 dark:border-white text-gray-900 dark:text-white" 
                                : "bg-white dark:bg-white/[0.02] border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20"
                              : showCorrect
                                ? "bg-gray-100 dark:bg-white/10 border-gray-900 dark:border-white text-gray-900 dark:text-white"
                                : showIncorrect
                                  ? "bg-gray-100 dark:bg-white/5 border-gray-400 text-gray-500 line-through opacity-50"
                                  : "opacity-40 border-gray-200 dark:border-white/10"
                          )}
                        >
                          <div className={cn(
                            "w-6 h-6 rounded-md flex items-center justify-center text-[11px] font-bold border transition-colors",
                            showCorrect ? "bg-gray-900 dark:bg-white border-gray-900 dark:border-white text-white dark:text-black" :
                            showIncorrect ? "bg-gray-400 border-gray-400 text-white" :
                            isSelected ? "bg-gray-900 dark:bg-white border-gray-900 dark:border-white text-white dark:text-black" : "bg-gray-100 dark:bg-white/5 border-gray-300 dark:border-white/10"
                          )}>
                            {key}
                          </div>
                          <span className="text-[13px] font-medium leading-relaxed">
                            <MathMarkdown content={value} />
                          </span>
                        </button>
                      );
                    })}
                  </div>

                  {showAnswer && q.explanation && (
                    <div className="ml-11 p-4 bg-gray-50 dark:bg-white/[0.02] border border-gray-200 dark:border-white/5 rounded-xl">
                      <div className="text-[12px] font-medium text-gray-500 dark:text-white/40 leading-relaxed">
                        <span className="font-bold text-gray-900 dark:text-white mr-2">Explanation:</span>
                        <MathMarkdown content={q.explanation} />
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <div className="mt-12 flex flex-col items-center pt-8 border-t border-gray-100 dark:border-white/5">
            {!quizSubmitted && !quizCompleted ? (
              <button
                onClick={handleQuizSubmit}
                disabled={Object.keys(quizAnswers).length !== module.quiz.questions.length}
                className="px-10 py-3.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl font-bold text-[13px] hover:opacity-90 transition-opacity disabled:opacity-20 active:scale-95"
              >
                Submit Quiz
              </button>
            ) : quizResult && (
              <div className={cn(
                "w-full p-6 rounded-2xl border flex flex-col items-center text-center",
                quizResult.passed ? "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10 text-gray-900 dark:text-white" : "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10 text-gray-500"
              )}>
                <h3 className="text-xl font-bold mb-1">{quizResult.passed ? 'Well done!' : 'Keep practicing'}</h3>
                <p className="text-sm opacity-80 mb-6">Score: {quizResult.correctCount} / {quizResult.totalQuestions}</p>
                {!quizResult.passed && (
                  <button onClick={() => { setQuizSubmitted(false); setQuizResult(null); setQuizAnswers({}); }} className="px-6 py-2 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-xs font-bold hover:opacity-90 transition-colors">Retry Quiz</button>
                )}
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}

function ExamContent({ exam, courseProgress, onExamSubmit, isUnlocked }: any) {
  const [examAnswers, setExamAnswers] = useState<Record<number, string>>({});
  const [examSubmitted, setExamSubmitted] = useState(false);
  const [examResult, setExamResult] = useState<any>(null);

  if (!isUnlocked) return null;

  const handleExamSubmit = () => {
    const result = onExamSubmit(examAnswers);
    if (result) {
      setExamResult(result);
      setExamSubmitted(true);
    }
  };

  return (
    <div className="space-y-12">
      <div className="text-center space-y-3 mb-12">
        <h2 className="text-4xl font-bold text-gray-900 dark:text-white">{exam.title}</h2>
        <p className="text-gray-500 dark:text-white/40 font-medium">Certification assessment • {exam.passing_score_percentage}% passing score required</p>
      </div>

      <div className="space-y-8">
        {exam.questions.map((q: any, qIdx: number) => {
          const selectedAnswer = examAnswers[qIdx];
          const showAnswer = courseProgress.completedExam || (examSubmitted && examResult);

          return (
            <div key={qIdx} className="bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-2xl p-8">
              <h4 className="text-xl font-bold text-gray-900 dark:text-white mb-8">
                <MathMarkdown content={q.question} />
              </h4>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {Object.entries(q.options).map(([key, value]: any) => {
                  const isSelected = selectedAnswer === key;
                  const isCorrect = q.correct_answer === key;
                  const showCorrect = showAnswer && isCorrect;
                  const showIncorrect = showAnswer && isSelected && !isCorrect;

                  return (
                    <button
                      key={key}
                      onClick={() => !showAnswer && setExamAnswers({ ...examAnswers, [qIdx]: key })}
                      className={cn(
                        "flex items-center gap-4 p-4 rounded-xl border-2 transition-all text-left",
                        !showAnswer
                          ? isSelected 
                            ? "bg-gray-100 dark:bg-white/10 border-gray-900 dark:border-white"
                            : "bg-white dark:bg-white/5 border-transparent hover:border-gray-200 dark:hover:border-white/10"
                          : showCorrect
                            ? "bg-gray-100 dark:bg-white/10 border-gray-900 dark:border-white"
                            : showIncorrect
                              ? "bg-gray-100 dark:bg-white/5 border-gray-400 opacity-50"
                              : "opacity-30 border-transparent"
                      )}
                    >
                      <div className={cn(
                        "w-7 h-7 rounded-lg flex items-center justify-center font-bold text-xs shrink-0 transition-colors",
                        showCorrect ? "bg-gray-900 dark:bg-white text-white dark:text-black" :
                        showIncorrect ? "bg-gray-400 text-white" :
                        isSelected ? "bg-gray-900 dark:bg-white text-white dark:text-black" : "bg-gray-100 dark:bg-white/10 text-gray-400"
                      )}>
                        {key}
                      </div>
                      <span className="text-[13px] font-semibold"><MathMarkdown content={value} /></span>
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      <div className="pt-12 pb-24 flex flex-col items-center">
        {!examSubmitted && !courseProgress.completedExam ? (
          <button
            onClick={handleExamSubmit}
            disabled={Object.keys(examAnswers).length !== exam.questions.length}
            className="px-12 py-4 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl font-bold text-[15px] hover:opacity-90 transition-all shadow-xl active:scale-95 disabled:opacity-20"
          >
            Submit Final Assessment
          </button>
        ) : examResult && (
          <motion.div initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} className={cn("w-full p-12 rounded-3xl border-2 text-center", examResult.passed ? "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10" : "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10")}>
            <div className={cn("w-20 h-20 rounded-2xl mx-auto mb-8 flex items-center justify-center", examResult.passed ? "bg-gray-900 dark:bg-white text-white dark:text-black shadow-lg" : "bg-gray-400 text-white shadow-lg")}>
              {examResult.passed ? <Award className="w-10 h-10" /> : <HelpCircle className="w-10 h-10" />}
            </div>
            <h3 className="text-4xl font-bold text-gray-900 dark:text-white mb-2">{examResult.passed ? 'Congratulations!' : 'Almost there'}</h3>
            <p className="text-gray-500 dark:text-white/40 font-bold mb-10">Score: {Math.round((examResult.correctCount / examResult.totalQuestions) * 100)}%</p>
            {!examResult.passed && (
              <button onClick={() => { setExamSubmitted(false); setExamResult(null); setExamAnswers({}); }} className="px-10 py-3 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl font-bold hover:opacity-90 transition-colors">Review Material & Retry</button>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}

function CertificateContent({ certificate }: any) {
  const user = useUser();
  const userName = user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'Course Scholar';

  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.9 }} 
      animate={{ opacity: 1, scale: 1 }} 
      className="max-w-4xl mx-auto py-12"
    >
      <div className="relative p-[2px] rounded-[40px] bg-gradient-to-br from-gray-200 via-gray-400 to-gray-200 dark:from-white/10 dark:via-white/30 dark:to-white/10 shadow-[0_32px_64px_-16px_rgba(0,0,0,0.2)] dark:shadow-[0_32px_64px_-16px_rgba(0,0,0,0.5)]">
        <div className="bg-white dark:bg-[#080808] rounded-[38px] overflow-hidden relative">
          {/* Decorative background elements */}
          <div className="absolute top-0 right-0 w-96 h-96 bg-gray-900/5 dark:bg-white/5 rounded-full -mr-48 -mt-48 blur-3xl" />
          <div className="absolute bottom-0 left-0 w-96 h-96 bg-gray-900/5 dark:bg-white/5 rounded-full -ml-48 -mb-48 blur-3xl" />
          
          <div className="relative z-10 p-12 md:p-24 flex flex-col items-center text-center space-y-12">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="space-y-4"
            >
              <div className="w-20 h-20 bg-gray-900 dark:bg-white rounded-2xl mx-auto flex items-center justify-center shadow-2xl mb-8">
                <Award className="w-10 h-10 text-white dark:text-black" />
              </div>
              <span className="text-gray-400 dark:text-white/30 font-bold uppercase tracking-[0.5em] text-[10px]">
                Certificate of Achievement
              </span>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="space-y-6"
            >
              <p className="text-gray-500 dark:text-white/40 text-sm font-medium italic">This is to certify that</p>
              <h3 className="text-5xl md:text-6xl font-bold text-gray-900 dark:text-white tracking-tight">
                {userName}
              </h3>
              <p className="text-gray-500 dark:text-white/40 text-sm font-medium">has successfully completed the course</p>
              <h2 className="text-3xl md:text-4xl font-bold text-gray-900 dark:text-white max-w-2xl mx-auto leading-tight">
                {certificate.title}
              </h2>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="w-full max-w-md h-px bg-gradient-to-r from-transparent via-gray-200 dark:via-white/10 to-transparent mx-auto"
            />

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
              className="pt-4 flex flex-col md:flex-row items-center justify-center gap-12 md:gap-24"
            >
              <div className="space-y-1">
                <span className="text-[10px] font-bold text-gray-400 dark:text-white/30 uppercase tracking-widest block">Issue Date</span>
                <span className="text-sm font-bold text-gray-900 dark:text-white">
                  {new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
                </span>
              </div>
              <div className="space-y-1">
                <span className="text-[10px] font-bold text-gray-400 dark:text-white/30 uppercase tracking-widest block">Verification ID</span>
                <span className="text-sm font-mono font-bold text-gray-900 dark:text-white">
                  CERT-{crypto.randomUUID().slice(0, 8).toUpperCase()}
                </span>
              </div>
            </motion.div>
          </div>

          {/* Bottom decorative bar */}
          <div className="h-2 bg-gradient-to-r from-gray-200 via-gray-900 to-gray-200 dark:from-white/10 dark:via-white dark:to-white/10" />
        </div>
      </div>

      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.6 }}
        className="mt-12 flex justify-center gap-4"
      >
        <button className="flex items-center gap-2 px-8 py-4 bg-gray-900 dark:bg-white text-white dark:text-black rounded-2xl font-bold text-sm transition-all hover:scale-105 active:scale-95 shadow-2xl">
          <Download className="w-4 h-4" />
          Download PDF
        </button>
        <button className="flex items-center gap-2 px-8 py-4 bg-gray-100 dark:bg-white/5 text-gray-900 dark:text-white rounded-2xl font-bold text-sm hover:bg-gray-200 dark:hover:bg-white/10 transition-all">
          <Share className="w-4 h-4" />
          Share Achievement
        </button>
      </motion.div>
    </motion.div>
  );
}
