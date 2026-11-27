import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Message } from '../types';
import { CheckCircle2, BookOpen, ChevronRight } from 'lucide-react';
import { cn } from '../utils/cn';

interface CourseCompletionProps {
  message: Message;
}

export function CourseCompletion({ message }: CourseCompletionProps) {
  const navigate = useNavigate();
  const course = (message as any).course;
  
  if (!course) {
    return null;
  }

  const courseTitle = course.course_title || 'Course';
  const courseId = message.id || crypto.randomUUID();

  const handleViewCourse = () => {
    navigate(`/courses?courseId=${encodeURIComponent(courseId)}`);
  };

  return (
    <div className="mt-6 p-6 bg-gray-50 dark:bg-white/[0.02] border border-gray-200 dark:border-white/10 rounded-2xl transition-all hover:border-gray-900/40 dark:hover:border-white/20">
      <div className="flex items-start gap-4">
        <div className="w-10 h-10 rounded-xl bg-gray-900 dark:bg-white text-white dark:text-black flex items-center justify-center shrink-0 shadow-lg">
          <BookOpen className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-gray-500 dark:text-white/40">New Course Available</span>
            <CheckCircle2 className="w-3 h-3 text-gray-900 dark:text-white" />
          </div>
          <h3 className="text-base font-bold text-gray-900 dark:text-white mb-2 truncate">
            {courseTitle}
          </h3>
          <p className="text-sm text-gray-500 dark:text-white/40 mb-5 line-clamp-2 leading-relaxed">
            Your comprehensive learning path has been generated. You can now access the modules, study notes, and final assessment.
          </p>
          <button
            onClick={handleViewCourse}
            className="flex items-center gap-2 px-5 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black text-[13px] font-bold rounded-lg transition-all hover:opacity-90 active:scale-95 group"
          >
            <span>Enter Classroom</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
          </button>
        </div>
      </div>
    </div>
  );
}
