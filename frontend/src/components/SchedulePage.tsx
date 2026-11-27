import { useState, useEffect, useMemo } from 'react';
import {
  Calendar,
  ChevronLeft,
  ChevronRight,
  Clock,
  Bell,
  Link2,
  AlertCircle,
  FileText,
  Video,
  GraduationCap,
  ExternalLink,
  Mail,
  Phone,
  RefreshCw,
  X,
  Loader2,
  LogOut,
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '../utils/cn';
import { useUser } from '@supabase/auth-helpers-react';
import GraphBackground from './GraphBackground';
import { useNavigate } from 'react-router-dom';

// Discord icon component
const DiscordIcon = ({ className }: { className?: string }) => (
  <svg className={className} viewBox="0 0 24 24" fill="currentColor">
    <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028 14.09 14.09 0 0 0 1.226-1.994.076.076 0 0 0-.041-.106 13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.892.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z" />
  </svg>
);

interface CanvasCourse {
  id: number;
  name: string;
  course_code: string;
  enrollment_term_id: number;
  start_at: string | null;
  end_at: string | null;
  workflow_state: string;
}

interface CanvasAssignment {
  id: number;
  name: string;
  description: string;
  due_at: string | null;
  points_possible: number;
  course_id: number | string;
  course_name?: string;
  submission_types: string[];
  has_submitted_submissions: boolean;
  locked_for_user: boolean;
  html_url: string;
}

interface CanvasCalendarEvent {
  id: string;
  title: string;
  start_at: string;
  end_at: string | null;
  description: string;
  location_name?: string;
  context_code?: string;
  course_id?: string | null;
  html_url: string;
}

interface CanvasGrade {
  course_id: string;
  course_name: string;
  course_code: string;
  current_score: number | null;
  current_grade: string | null;
  final_score: number | null;
  final_grade: string | null;
  html_url: string;
}


interface NotificationSettings {
  email: boolean;
  emailAddress: string;
  discord: boolean;
  discordWebhook: string;
  sms: boolean;
  phoneNumber: string;
  reminderHours: number[];
}

// Helper to generate consistent colors for course IDs
const getCourseColor = (courseId: string | number) => {
  const colors = [
    '#3B82F6', // Blue
    '#10B981', // Emerald
    '#8B5CF6', // Violet
    '#F59E0B', // Amber
    '#EC4899', // Pink
    '#EF4444', // Red
    '#6366F1', // Indigo
    '#14B8A6', // Teal
  ];
  // Simple hash to pick a color based on ID
  const idStr = String(courseId);
  let hash = 0;
  for (let i = 0; i < idStr.length; i++) {
    hash = idStr.charCodeAt(i) + ((hash << 5) - hash);
  }
  return colors[Math.abs(hash) % colors.length];
};

// Semester Sorting Logic
const sortCoursesByTerm = (courses: CanvasCourse[]) => {
  const termOrder: { [key: string]: number } = { SPRING: 1, SUMMER: 2, FALL: 3 };
  
  return [...courses].sort((a, b) => {
    // Extract "26 SPRING" vs "25 FALL" from name
    // Regex looks for "YY SEASON" pattern
    const getTermValue = (name: string) => {
      const match = name.match(/^(\d{2})\s+(SPRING|SUMMER|FALL)/i);
      if (!match) return -1; // Put unknown terms at the bottom
      
      const year = parseInt(match[1]); // e.g., 26
      const season = termOrder[match[2].toUpperCase()] || 0;
      
      // Create a score: Year * 10 + Season (e.g., 261 if 26 SPRING, 253 if 25 FALL)
      return (year * 10) + season;
    };

    return getTermValue(b.name) - getTermValue(a.name); // Descending order (newest first)
  });
};

export function SchedulePage() {
  const user = useUser();
  const navigate = useNavigate();

  // Canvas state
  const [isCanvasConnected, setIsCanvasConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [canvasError, setCanvasError] = useState<string | null>(null);
  const [courses, setCourses] = useState<CanvasCourse[]>([]);
  const [assignments, setAssignments] = useState<CanvasAssignment[]>([]);
  const [calendarEvents, setCalendarEvents] = useState<CanvasCalendarEvent[]>([]);
  const [grades, setGrades] = useState<CanvasGrade[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedCourseId, setSelectedCourseId] = useState<string | null>(null);
  const [isSyncing, setIsSyncing] = useState(false);
  const [lastSynced, setLastSynced] = useState<Date | null>(null);

  // Calendar state
  const [currentDate, setCurrentDate] = useState(new Date());
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);
  const [viewMode, setViewMode] = useState<'month' | 'week'>('month');

  // UI state
  const [showSettings, setShowSettings] = useState(false);
  const [showConnectModal, setShowConnectModal] = useState(false);
  const [canvasApiUrl, setCanvasApiUrl] = useState('');
  const [calendarFeedUrl, setCalendarFeedUrl] = useState('');
  const [showCourseModal, setShowCourseModal] = useState(false);
  const [activeCourseId, setActiveCourseId] = useState<string | null>(null);
  const [courseModalTab, setCourseModalTab] = useState<'assignments' | 'grades'>('assignments');
  const [creditHoursByCourse, setCreditHoursByCourse] = useState<Record<string, number>>({});

  // Notification settings
  const [notificationSettings, setNotificationSettings] = useState<NotificationSettings>({
    email: false,
    emailAddress: '',
    discord: false,
    discordWebhook: '',
    sms: false,
    phoneNumber: '',
    reminderHours: [24, 1], // 24 hours and 1 hour before
  });

  // Load saved settings
  useEffect(() => {
    if (!user?.id) return;

    const savedSettings = localStorage.getItem(`canvas_settings_${user.id}`);
    if (savedSettings) {
      const parsed = JSON.parse(savedSettings);
      setNotificationSettings(parsed.notifications || notificationSettings);
      setIsCanvasConnected(parsed.isConnected || false);
      if (parsed.lastSynced) {
        setLastSynced(new Date(parsed.lastSynced));
      }
    }

    // Check if Canvas is connected
    checkCanvasConnection();
  }, [user?.id]);

  const checkCanvasConnection = async () => {
    if (!user?.id) return;

    try {
      const response = await fetch('/api/canvas/status', {
        headers: { 'X-User-ID': user.id }
      });

      if (response.ok) {
        const data = await response.json();
        setIsCanvasConnected(data.connected);
        if (data.connected) {
          fetchCanvasData();
        }
      }
    } catch (error) {
      console.error('Error checking Canvas connection:', error);
    }
  };

  const connectCanvas = async () => {
    if (!user?.id || !canvasApiUrl) return;

    setIsConnecting(true);
    setCanvasError(null);

    try {
      const response = await fetch('/api/canvas/connect', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': user.id
        },
        body: JSON.stringify({
          api_url: canvasApiUrl,
          ...(calendarFeedUrl.trim() && { calendar_feed_url: calendarFeedUrl.trim() })
        })
      });

      if (response.ok) {
        setIsCanvasConnected(true);
        setShowConnectModal(false);
        setCanvasApiUrl('');
        setCalendarFeedUrl('');
        fetchCanvasData();
        saveSettings();
      } else {
        const error = await response.json();
        setCanvasError(error.detail || 'Failed to connect to Canvas. A browser window will open for login.');
      }
    } catch (error) {
      setCanvasError('Network error. Please try again.');
    } finally {
      setIsConnecting(false);
    }
  };

  const disconnectCanvas = async () => {
    if (!user?.id) return;

    try {
      await fetch('/api/canvas/disconnect', {
        method: 'POST',
        headers: { 'X-User-ID': user.id }
      });

      setIsCanvasConnected(false);
      setCourses([]);
      setAssignments([]);
      saveSettings();
    } catch (error) {
      console.error('Error disconnecting Canvas:', error);
    }
  };

  const fetchCanvasData = async () => {
    if (!user?.id) return;

    setIsLoading(true);

    try {
      const [coursesRes, assignmentsRes, gradesRes] = await Promise.all([
        fetch('/api/canvas/courses', { headers: { 'X-User-ID': user.id } }),
        fetch('/api/canvas/assignments', { headers: { 'X-User-ID': user.id } }),
        fetch('/api/canvas/grades', { headers: { 'X-User-ID': user.id } }),
      ]);

      if (coursesRes.ok) {
        const coursesData = await coursesRes.json();
        setCourses(coursesData.courses || []);
      }

      if (assignmentsRes.ok) {
        const assignmentsData = await assignmentsRes.json();
        setAssignments(assignmentsData.assignments || []);
      }

      if (gradesRes.ok) {
        const gradesData = await gradesRes.json();
        setGrades(gradesData.grades || []);
      }

      setLastSynced(new Date());
      saveSettings();
    } catch (error) {
      console.error('Error fetching Canvas data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchCalendarEventsForRange = async (start: Date, end: Date) => {
    if (!user?.id || !isCanvasConnected) return;

    const startStr = start.toISOString().split('T')[0];
    const endStr = end.toISOString().split('T')[0];

    try {
      const res = await fetch(`/api/canvas/events?start_date=${encodeURIComponent(startStr)}&end_date=${encodeURIComponent(endStr)}`, {
        headers: { 'X-User-ID': user.id }
      });
      if (!res.ok) return;
      const data = await res.json();
      setCalendarEvents((data.events || []) as CanvasCalendarEvent[]);
    } catch (error) {
      console.error('Error fetching Canvas calendar events:', error);
    }
  };

  const syncCanvasData = async () => {
    setIsSyncing(true);
    await fetchCanvasData();
    setIsSyncing(false);
  };

  const saveSettings = () => {
    if (!user?.id) return;

    localStorage.setItem(`canvas_settings_${user.id}`, JSON.stringify({
      notifications: notificationSettings,
      isConnected: isCanvasConnected,
      lastSynced: lastSynced?.toISOString()
    }));
  };

  const saveNotificationSettings = async () => {
    if (!user?.id) return;

    try {
      await fetch('/api/canvas/notifications', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': user.id
        },
        body: JSON.stringify(notificationSettings)
      });

      saveSettings();
      setShowSettings(false);
    } catch (error) {
      console.error('Error saving notification settings:', error);
    }
  };

  // Calendar helpers
  const getDaysInMonth = (date: Date) => {
    const year = date.getFullYear();
    const month = date.getMonth();
    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    const daysInMonth = lastDay.getDate();
    const startingDay = firstDay.getDay();

    const days: (Date | null)[] = [];

    // Add empty cells for days before the first day of the month
    for (let i = 0; i < startingDay; i++) {
      days.push(null);
    }

    // Add days of the month
    for (let i = 1; i <= daysInMonth; i++) {
      days.push(new Date(year, month, i));
    }

    return days;
  };

  const getMonthRange = (date: Date) => {
    const year = date.getFullYear();
    const month = date.getMonth();
    const start = new Date(year, month, 1);
    const end = new Date(year, month + 1, 0);
    return { start, end };
  };

  const getEventsForDate = (date: Date) => {
    const dateStr = date.toISOString().split('T')[0];

    const assignmentsForDate = assignments.filter(a => {
      if (!a.due_at) return false;
      return a.due_at.split('T')[0] === dateStr;
    });

    const eventsForDate = calendarEvents.filter(e => {
      if (!e.start_at) return false;
      if (e.html_url?.includes('/assignments/')) return false;
      return e.start_at.split('T')[0] === dateStr;
    });

    return { assignments: assignmentsForDate, events: eventsForDate };
  };

  const getUpcomingAssignments = () => {
    const now = new Date();
    return assignments
      .filter(a => a.due_at && new Date(a.due_at) > now)
      .sort((a, b) => new Date(a.due_at!).getTime() - new Date(b.due_at!).getTime())
      .slice(0, 10);
  };

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit'
    });
  };

  const isToday = (date: Date) => {
    const today = new Date();
    return date.toDateString() === today.toDateString();
  };

  const isPast = (dateStr: string) => {
    return new Date(dateStr) < new Date();
  };

  const gradePointsFromPercent = (percent: number) => {
    if (percent >= 93) return 4.0;
    if (percent >= 90) return 3.7;
    if (percent >= 87) return 3.3;
    if (percent >= 83) return 3.0;
    if (percent >= 80) return 2.7;
    if (percent >= 77) return 2.3;
    if (percent >= 73) return 2.0;
    if (percent >= 70) return 1.7;
    if (percent >= 67) return 1.3;
    if (percent >= 63) return 1.0;
    if (percent >= 60) return 0.7;
    return 0.0;
  };

  const gradePointsFromLetter = (grade: string) => {
    const g = grade.trim().toUpperCase();
    const map: Record<string, number> = {
      'A+': 4.0,
      'A': 4.0,
      'A-': 3.7,
      'B+': 3.3,
      'B': 3.0,
      'B-': 2.7,
      'C+': 2.3,
      'C': 2.0,
      'C-': 1.7,
      'D+': 1.3,
      'D': 1.0,
      'D-': 0.7,
      'F': 0.0,
    };
    return map[g] ?? null;
  };

  const getCreditHoursKey = (courseId: string) => {
    const uid = user?.id || 'anon';
    return `canvas_credit_hours_${uid}_${courseId}`;
  };

  const getCreditHours = (courseId: string) => {
    const fromState = creditHoursByCourse[courseId];
    if (typeof fromState === 'number' && Number.isFinite(fromState) && fromState > 0) return fromState;
    const raw = localStorage.getItem(getCreditHoursKey(courseId));
    const parsed = raw ? Number(raw) : NaN;
    if (Number.isFinite(parsed) && parsed > 0) return parsed;
    return 3;
  };

  const setCreditHours = (courseId: string, hours: number) => {
    const safe = Number.isFinite(hours) && hours > 0 ? hours : 3;
    setCreditHoursByCourse((prev) => ({ ...prev, [courseId]: safe }));
    localStorage.setItem(getCreditHoursKey(courseId), String(safe));
  };

  const getProjectedGradePoints = (g: CanvasGrade) => {
    if (typeof g.current_score === 'number' && Number.isFinite(g.current_score)) {
      return gradePointsFromPercent(g.current_score);
    }
    if (g.current_grade) {
      return gradePointsFromLetter(g.current_grade);
    }
    return null;
  };

  const getProjectedGpa = (courseIds?: string[]) => {
    let totalPoints = 0;
    let totalHours = 0;
    for (const g of grades) {
      if (courseIds && !courseIds.includes(g.course_id)) continue;
      const gp = getProjectedGradePoints(g);
      if (gp === null) continue;
      const hours = getCreditHours(g.course_id);
      totalPoints += gp * hours;
      totalHours += hours;
    }
    if (totalHours <= 0) return null;
    return totalPoints / totalHours;
  };

  // Use Sorted Courses
  const sortedCourses = useMemo(() => sortCoursesByTerm(courses), [courses]);

  const days = useMemo(() => getDaysInMonth(currentDate), [currentDate]);
  const upcomingAssignments = useMemo(() => getUpcomingAssignments(), [assignments]);

  const monthYear = currentDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

  useEffect(() => {
    const { start, end } = getMonthRange(currentDate);
    fetchCalendarEventsForRange(start, end);
  }, [currentDate, isCanvasConnected, user?.id]);

  return (
    <GraphBackground className="h-screen w-full overflow-hidden font-sans text-gray-900 dark:text-white bg-white dark:bg-[#050505]">
      <div className="flex h-full w-full overflow-hidden">
        {/* Sidebar */}
        <div className="w-[280px] shrink-0 flex flex-col border-r border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl">
          <div className="p-5 flex flex-col gap-4">
            <div className="flex items-center justify-between pl-1">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-300 dark:ring-white/10 flex items-center justify-center shadow-lg">
                  <Calendar className="w-4 h-4 text-gray-900 dark:text-white" />
                </div>
                <span className="font-medium text-lg tracking-tight text-gray-900 dark:text-white/90">
                  Schedule
                </span>
              </div>
            </div>

            {isCanvasConnected ? (
              <button
                onClick={syncCanvasData}
                disabled={isSyncing}
                className="group flex items-center gap-2 w-full px-3 py-2.5 text-sm font-medium bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 text-gray-900 dark:text-white/90 rounded-xl transition-all duration-200 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 shadow-sm"
              >
                <RefreshCw className={cn("w-4 h-4", isSyncing && "animate-spin")} />
                <span>{isSyncing ? 'Syncing...' : 'Sync Canvas'}</span>
              </button>
            ) : (
              <button
                onClick={() => setShowConnectModal(true)}
                className="group flex items-center gap-2 w-full px-3 py-2.5 text-sm font-medium bg-gray-900 dark:bg-white text-white dark:text-black hover:opacity-90 rounded-xl transition-all duration-200 shadow-lg"
              >
                <Link2 className="w-4 h-4" />
                <span>Connect Canvas</span>
              </button>
            )}
          </div>

          {/* Courses List */}
          <div className="flex-1 overflow-y-auto px-3 pb-2 aesthetic-scrollbar">
            <div className="px-3 mb-2 text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
              Your Courses
            </div>

            {isLoading ? (
              <div className="p-4 flex items-center justify-center">
                <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
              </div>
            ) : courses.length === 0 ? (
              <div className="p-4 text-center text-xs text-gray-500 dark:text-white/30 italic">
                {isCanvasConnected ? 'No courses found' : 'Connect Canvas to see courses'}
              </div>
            ) : (
              <div className="space-y-0.5">
                {sortedCourses.map((course) => (
                  <div
                    key={course.id}
                    onClick={() => {
                      const cid = String(course.id);
                      setSelectedCourseId(cid);
                      setActiveCourseId(cid);
                      setCourseModalTab('assignments');
                      setShowCourseModal(true);
                      setCreditHoursByCourse((prev) => ({ ...prev, [cid]: getCreditHours(cid) }));
                    }}
                    className={cn(
                      "group relative flex flex-col items-start w-full px-3 py-3 rounded-xl transition-all duration-200 border cursor-pointer",
                      selectedCourseId === String(course.id)
                        ? "border-blue-500 bg-blue-50 dark:bg-blue-900/20 text-gray-900 dark:text-white/90"
                        : "border-transparent text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                    )}
                  >
                    <div className="flex items-center gap-2 w-full mb-1">
                      {/* Color Dot */}
                      <div 
                        className="w-3 h-3 rounded-full shrink-0" 
                        style={{ backgroundColor: getCourseColor(course.id) }} 
                      />
                      <span className="text-[13px] font-medium truncate flex-1">
                        {course.name}
                      </span>
                    </div>
                    <div className="text-[10px] opacity-50 ml-5">
                      {course.course_code}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Upcoming Assignments */}
            {upcomingAssignments.length > 0 && (
              <div className="mt-6 pt-4 border-t border-gray-200 dark:border-white/5">
                <div className="px-3 mb-2 text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                  Upcoming Due
                </div>
                <div className="space-y-0.5">
                  {upcomingAssignments.slice(0, 5).map((assignment) => (
                    <a
                      key={assignment.id}
                      href={assignment.html_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="group relative flex flex-col items-start w-full px-3 py-2.5 rounded-xl transition-all duration-200 border border-transparent text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                    >
                      <span className="text-[12px] font-medium truncate w-full mb-0.5">
                        {assignment.name}
                      </span>
                      <div className="flex items-center gap-2 text-[10px] opacity-60">
                        <Clock className="w-2.5 h-2.5" />
                        {assignment.due_at && formatDate(assignment.due_at)}
                      </div>
                    </a>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="p-4 border-t border-gray-200 dark:border-white/5 space-y-2">
            <button
              onClick={() => setShowSettings(true)}
              className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
            >
              <Bell className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
              <span>Notification Settings</span>
            </button>
            {isCanvasConnected && (
              <button
                onClick={disconnectCanvas}
                className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-red-500/70 hover:text-red-500 hover:bg-red-500/5 rounded-lg transition-all duration-200 group"
              >
                <LogOut className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                <span>Disconnect Canvas</span>
              </button>
            )}
            <button
              onClick={() => navigate('/courses')}
              className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
            >
              <GraduationCap className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
              <span>Back to Courses</span>
            </button>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-w-0 bg-transparent relative h-full overflow-hidden">
          {/* Header */}
          <div className="shrink-0 p-6 z-20 border-b border-gray-100 dark:border-white/5 bg-white/50 dark:bg-[#050505]/50 backdrop-blur-md">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h1 className="text-2xl font-medium text-gray-900 dark:text-white tracking-tight">
                  <span className="shimmer-text">{monthYear}</span>
                </h1>
                {lastSynced && (
                  <p className="text-xs text-gray-500 dark:text-white/40 mt-1">
                    Last synced: {lastSynced.toLocaleString()}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-2">
                <div className="flex items-center bg-gray-100 dark:bg-white/5 rounded-lg p-1">
                  <button
                    onClick={() => setViewMode('month')}
                    className={cn(
                      "px-3 py-1.5 text-xs font-medium rounded-md transition-colors",
                      viewMode === 'month'
                        ? "bg-white dark:bg-white/10 text-gray-900 dark:text-white shadow-sm"
                        : "text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white"
                    )}
                  >
                    Month
                  </button>
                  <button
                    onClick={() => setViewMode('week')}
                    className={cn(
                      "px-3 py-1.5 text-xs font-medium rounded-md transition-colors",
                      viewMode === 'week'
                        ? "bg-white dark:bg-white/10 text-gray-900 dark:text-white shadow-sm"
                        : "text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white"
                    )}
                  >
                    Week
                  </button>
                </div>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1))}
                    className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/5 transition-colors"
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </button>
                  <button
                    onClick={() => setCurrentDate(new Date())}
                    className="px-3 py-1.5 text-xs font-medium text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-colors"
                  >
                    Today
                  </button>
                  <button
                    onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1))}
                    className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/5 transition-colors"
                  >
                    <ChevronRight className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Calendar Grid */}
          <div className="flex-1 overflow-y-auto p-6 aesthetic-scrollbar">
            {!isCanvasConnected ? (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <div className="w-20 h-20 bg-gray-100 dark:bg-white/5 rounded-3xl flex items-center justify-center mb-8 border border-gray-200 dark:border-white/10">
                  <Calendar className="w-10 h-10 text-gray-900 dark:text-white" />
                </div>
                <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-3 tracking-tight">
                  Connect Your Canvas Account
                </h2>
                <p className="text-lg text-gray-500 dark:text-white/40 max-w-md font-medium leading-relaxed mb-10">
                  Link your Canvas LMS account to see your classes, assignments, and calendar events all in one place.
                </p>
                <button
                  onClick={() => setShowConnectModal(true)}
                  className="px-8 py-3.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl font-bold transition-all shadow-lg active:scale-95"
                >
                  Connect Canvas
                </button>
              </div>
            ) : (
              <div className="bg-white dark:bg-[#0A0A0A] rounded-2xl border border-gray-200 dark:border-white/10 overflow-hidden">
                {/* Day Headers */}
                <div className="grid grid-cols-7 border-b border-gray-200 dark:border-white/10">
                  {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((day) => (
                    <div key={day} className="py-3 text-center text-xs font-semibold text-gray-500 dark:text-white/40 uppercase tracking-wider">
                      {day}
                    </div>
                  ))}
                </div>

                {/* Calendar Days */}
                <div className="grid grid-cols-7">
                  {days.map((day, index) => {
                    if (!day) {
                      return (
                        <div
                          key={`empty-${index}`}
                          className="min-h-[120px] border-b border-r border-gray-100 dark:border-white/5 bg-gray-50/50 dark:bg-white/[0.01]"
                        />
                      );
                    }

                    const { assignments: dayAssignments, events: dayEvents } = getEventsForDate(day);
                    const hasItems = dayAssignments.length > 0 || dayEvents.length > 0;

                    return (
                      <button
                        key={day.toISOString()}
                        onClick={() => setSelectedDate(day)}
                        className={cn(
                          "min-h-[120px] p-2 border-b border-r border-gray-100 dark:border-white/5 text-left transition-colors hover:bg-gray-50 dark:hover:bg-white/[0.02]",
                          isToday(day) && "bg-gray-100/50 dark:bg-white/[0.03]",
                          selectedDate?.toDateString() === day.toDateString() && "ring-2 ring-inset ring-gray-900 dark:ring-white"
                        )}
                      >
                        <div className={cn(
                          "text-sm font-medium mb-2",
                          isToday(day) ? "text-gray-900 dark:text-white" : "text-gray-600 dark:text-white/60"
                        )}>
                          {day.getDate()}
                        </div>

                        {hasItems && (
                          <div className="space-y-1">
                            {dayAssignments.slice(0, 2).map((assignment) => (
                              <div
                                key={assignment.id}
                                className={cn("text-[10px] px-1.5 py-0.5 rounded truncate text-white", assignment.due_at && isPast(assignment.due_at) && "opacity-60 line-through")}
                                style={{ backgroundColor: getCourseColor(assignment.course_id) }}
                              >
                                {assignment.name}
                              </div>
                            ))}
                            {dayEvents.slice(0, 2).map((event) => (
                              <div
                                key={event.id}
                                className="text-[10px] px-1.5 py-0.5 rounded truncate"
                                style={{
                                  backgroundColor: event.course_id ? getCourseColor(event.course_id) : '#10B981',
                                  color: '#fff'
                                }}
                              >
                                {event.title}
                              </div>
                            ))}
                            {(dayAssignments.length + dayEvents.length) > 2 && (
                              <div className="text-[9px] text-gray-500 dark:text-white/40 px-1.5">
                                +{dayAssignments.length + dayEvents.length - 2} more
                              </div>
                            )}
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Day Detail Sidebar */}
        <AnimatePresence>
          {selectedDate && (
            <motion.div
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 360, opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              className="shrink-0 flex flex-col border-l border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl overflow-hidden"
            >
              <div className="p-5 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-gray-900 dark:text-white">
                    {selectedDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
                  </h3>
                  <p className="text-xs text-gray-500 dark:text-white/40 mt-0.5">
                    {isToday(selectedDate) ? 'Today' : selectedDate.toLocaleDateString('en-US', { year: 'numeric' })}
                  </p>
                </div>
                <button
                  onClick={() => setSelectedDate(null)}
                  className="p-1.5 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-4 aesthetic-scrollbar">
                {(() => {
                  const { assignments: dayAssignments, events: dayEvents } = getEventsForDate(selectedDate);

                  if (dayAssignments.length === 0 && dayEvents.length === 0) {
                    return (
                      <div className="text-center py-12">
                        <div className="w-12 h-12 bg-gray-100 dark:bg-white/5 rounded-xl flex items-center justify-center mx-auto mb-3">
                          <Calendar className="w-6 h-6 text-gray-400 dark:text-white/30" />
                        </div>
                        <p className="text-sm text-gray-500 dark:text-white/40">No events or assignments</p>
                      </div>
                    );
                  }

                  return (
                    <>
                      {dayAssignments.length > 0 && (
                        <div>
                          <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest mb-2">
                            Assignments Due
                          </div>
                          <div className="space-y-2">
                            {dayAssignments.map((assignment) => (
                              <a
                                key={assignment.id}
                                href={assignment.html_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="block p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20 transition-colors group"
                              >
                                <div className="flex items-start justify-between gap-3">
                                  <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 mb-1">
                                      <FileText className="w-3.5 h-3.5 text-blue-500" />
                                      <span className="text-[10px] font-semibold text-blue-500 uppercase">
                                        {assignment.course_name || 'Assignment'}
                                      </span>
                                    </div>
                                    <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-1 truncate">
                                      {assignment.name}
                                    </h4>
                                    {assignment.due_at && (
                                      <div className="flex items-center gap-1.5 text-[11px] text-gray-500 dark:text-white/40">
                                        <Clock className="w-3 h-3" />
                                        {new Date(assignment.due_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}
                                      </div>
                                    )}
                                  </div>
                                  <ExternalLink className="w-4 h-4 text-gray-400 dark:text-white/30 opacity-0 group-hover:opacity-100 transition-opacity" />
                                </div>
                                {assignment.points_possible > 0 && (
                                  <div className="mt-2 pt-2 border-t border-gray-100 dark:border-white/5 text-[10px] text-gray-500 dark:text-white/40">
                                    {assignment.points_possible} points
                                  </div>
                                )}
                              </a>
                            ))}
                          </div>
                        </div>
                      )}

                      {dayEvents.length > 0 && (
                        <div>
                          <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest mb-2">
                            Events
                          </div>
                          <div className="space-y-2">
                            {dayEvents.map((event) => (
                              <a
                                key={event.id}
                                href={event.html_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="block p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20 transition-colors group"
                              >
                                <div className="flex items-start justify-between gap-3">
                                  <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 mb-1">
                                      <Video className="w-3.5 h-3.5 text-green-500" />
                                      <span className="text-[10px] font-semibold text-green-500 uppercase">
                                        Event
                                      </span>
                                    </div>
                                    <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-1">
                                      {event.title}
                                    </h4>
                                    <div className="flex items-center gap-1.5 text-[11px] text-gray-500 dark:text-white/40">
                                      <Clock className="w-3 h-3" />
                                      {new Date(event.start_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}
                                      {event.end_at && ` - ${new Date(event.end_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}`}
                                    </div>
                                  </div>
                                  <ExternalLink className="w-4 h-4 text-gray-400 dark:text-white/30 opacity-0 group-hover:opacity-100 transition-opacity" />
                                </div>
                              </a>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  );
                })()}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Course Dashboard Modal */}
      {showCourseModal && activeCourseId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            className="w-full max-w-3xl bg-white/80 dark:bg-[#0A0A0A]/80 border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden backdrop-blur-xl"
          >
            {(() => {
              const course = courses.find((c) => String(c.id) === activeCourseId);
              const courseName = course?.name || 'Course';
              const courseCode = course?.course_code || '';
              const courseAssignments = assignments
                .filter((a) => String(a.course_id) === activeCourseId)
                .sort((a, b) => {
                  const ad = a.due_at ? new Date(a.due_at).getTime() : Number.POSITIVE_INFINITY;
                  const bd = b.due_at ? new Date(b.due_at).getTime() : Number.POSITIVE_INFINITY;
                  return ad - bd;
                });
              const courseGrade = grades.find((g) => g.course_id === activeCourseId) || null;
              const courseGpa = getProjectedGpa([activeCourseId]);
              const overallGpa = getProjectedGpa();

              return (
                <>
                  <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: getCourseColor(activeCourseId) }} />
                        <h3 className="font-medium text-gray-900 dark:text-white truncate">{courseName}</h3>
                      </div>
                      {courseCode && (
                        <p className="text-xs text-gray-500 dark:text-white/50 mt-0.5 truncate">{courseCode}</p>
                      )}
                    </div>
                    <button
                      onClick={() => setShowCourseModal(false)}
                      className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="px-5 pt-4 flex items-center gap-2">
                    <button
                      onClick={() => setCourseModalTab('assignments')}
                      className={cn(
                        "px-3 py-1.5 text-xs font-medium rounded-lg transition-colors",
                        courseModalTab === 'assignments'
                          ? "bg-gray-900 dark:bg-white text-white dark:text-black"
                          : "bg-gray-100 dark:bg-white/5 text-gray-600 dark:text-white/60 hover:bg-gray-200 dark:hover:bg-white/10"
                      )}
                    >
                      Assignments
                    </button>
                    <button
                      onClick={() => setCourseModalTab('grades')}
                      className={cn(
                        "px-3 py-1.5 text-xs font-medium rounded-lg transition-colors",
                        courseModalTab === 'grades'
                          ? "bg-gray-900 dark:bg-white text-white dark:text-black"
                          : "bg-gray-100 dark:bg-white/5 text-gray-600 dark:text-white/60 hover:bg-gray-200 dark:hover:bg-white/10"
                      )}
                    >
                      Grades
                    </button>
                  </div>

                  <div className="p-5 pt-4 max-h-[70vh] overflow-y-auto aesthetic-scrollbar">
                    {courseModalTab === 'assignments' ? (
                      courseAssignments.length === 0 ? (
                        <div className="text-center py-10 text-sm text-gray-500 dark:text-white/40">
                          No assignments found for this course.
                        </div>
                      ) : (
                        <div className="space-y-2">
                          {courseAssignments.map((a) => (
                            <a
                              key={a.id}
                              href={a.html_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="block p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20 transition-colors group"
                            >
                              <div className="flex items-start justify-between gap-3">
                                <div className="flex-1 min-w-0">
                                  <h4 className="text-sm font-medium text-gray-900 dark:text-white truncate">{a.name}</h4>
                                  <div className="mt-1 flex items-center gap-2 text-[11px] text-gray-500 dark:text-white/40">
                                    {a.due_at ? (
                                      <>
                                        <Clock className="w-3 h-3" />
                                        <span className={cn(isPast(a.due_at) && "text-red-600 dark:text-red-300")}>
                                          {formatDate(a.due_at)}
                                        </span>
                                      </>
                                    ) : (
                                      <span>No due date</span>
                                    )}
                                    {a.points_possible > 0 && <span>• {a.points_possible} pts</span>}
                                  </div>
                                </div>
                                <ExternalLink className="w-4 h-4 text-gray-400 dark:text-white/30 opacity-0 group-hover:opacity-100 transition-opacity" />
                              </div>
                            </a>
                          ))}
                        </div>
                      )
                    ) : (
                      <div className="space-y-4">
                        <div className="p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10">
                          <div className="flex items-center justify-between gap-4">
                            <div className="min-w-0">
                              <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                                Current Grade
                              </div>
                              <div className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
                                {courseGrade?.current_grade || (typeof courseGrade?.current_score === 'number' ? `${courseGrade.current_score.toFixed(1)}%` : '—')}
                              </div>
                              {(courseGrade?.final_grade || typeof courseGrade?.final_score === 'number') && (
                                <div className="text-xs text-gray-500 dark:text-white/40 mt-1">
                                  Final: {courseGrade?.final_grade || `${Number(courseGrade?.final_score).toFixed(1)}%`}
                                </div>
                              )}
                            </div>
                            <div className="shrink-0 text-right">
                              <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                                Credit Hours
                              </div>
                              <input
                                type="number"
                                min={0.5}
                                step={0.5}
                                value={getCreditHours(activeCourseId)}
                                onChange={(e) => setCreditHours(activeCourseId, Number(e.target.value))}
                                className="mt-1 w-24 px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white text-right"
                              />
                            </div>
                          </div>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          <div className="p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10">
                            <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                              Projected GPA (This Course)
                            </div>
                            <div className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
                              {courseGpa === null ? '—' : courseGpa.toFixed(2)}
                            </div>
                          </div>
                          <div className="p-4 rounded-xl bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10">
                            <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                              Projected GPA (All Courses)
                            </div>
                            <div className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
                              {overallGpa === null ? '—' : overallGpa.toFixed(2)}
                            </div>
                          </div>
                        </div>

                        {courseGrade?.html_url && (
                          <a
                            href={courseGrade.html_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-2 text-sm text-gray-900 dark:text-white hover:opacity-80 transition-opacity"
                          >
                            <ExternalLink className="w-4 h-4" />
                            Open Canvas Grades
                          </a>
                        )}
                      </div>
                    )}
                  </div>
                </>
              );
            })()}
          </motion.div>
        </div>
      )}

      {/* Connect Canvas Modal */}
      {showConnectModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="w-full max-w-lg bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden"
          >
            <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center">
              <div>
                <h3 className="font-medium text-gray-900 dark:text-white">Connect Canvas LMS</h3>
                <p className="text-xs text-gray-500 dark:text-white/50 mt-0.5">
                  Login via browser to connect your Canvas account
                </p>
              </div>
              <button
                onClick={() => setShowConnectModal(false)}
                className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              {canvasError && (
                <div className="p-3 rounded-lg bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/20 text-red-600 dark:text-red-400 text-sm flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  {canvasError}
                </div>
              )}

              <div className="p-3 rounded-lg bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/20 text-blue-700 dark:text-blue-300 text-sm">
                <p className="font-medium mb-1">Browser Login</p>
                <p className="text-xs opacity-80">
                  A browser window will open for you to log into Canvas. Once logged in, your session will be saved securely.
                </p>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">
                  Canvas Instance URL
                </label>
                <input
                  value={canvasApiUrl}
                  onChange={(e) => setCanvasApiUrl(e.target.value)}
                  placeholder="https://your-school.instructure.com"
                  className="w-full px-3 py-2.5 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white focus:ring-1 focus:ring-gray-900/50 dark:focus:ring-white/50 outline-none transition-all"
                />
                <p className="text-[10px] text-gray-500 dark:text-white/30 mt-1">
                  Your school's Canvas domain (e.g., canvas.university.edu)
                </p>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">
                  Calendar Feed URL <span className="text-gray-400 font-normal">(optional)</span>
                </label>
                <input
                  value={calendarFeedUrl}
                  onChange={(e) => setCalendarFeedUrl(e.target.value)}
                  placeholder="https://canvas.example.edu/feeds/calendars/user_XXX.ics"
                  className="w-full px-3 py-2.5 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white focus:ring-1 focus:ring-gray-900/50 dark:focus:ring-white/50 outline-none transition-all"
                />
                <p className="text-[10px] text-gray-500 dark:text-white/30 mt-1">
                  From Canvas: Calendar → Calendar Feed. Improves deadline/assignment visibility.
                </p>
              </div>

              <div className="pt-2 flex gap-3">
                <button
                  onClick={() => setShowConnectModal(false)}
                  className="flex-1 px-4 py-2.5 border border-gray-200 dark:border-white/10 rounded-lg text-sm text-gray-600 dark:text-white/70 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={connectCanvas}
                  disabled={!canvasApiUrl || isConnecting}
                  className="flex-1 px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-sm font-medium hover:opacity-90 disabled:opacity-50 transition-all flex items-center justify-center gap-2"
                >
                  {isConnecting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Opening browser...
                    </>
                  ) : (
                    <>
                      <ExternalLink className="w-4 h-4" />
                      Login with Browser
                    </>
                  )}
                </button>
              </div>
            </div>
          </motion.div>
        </div>
      )}

      {/* Notification Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="w-full max-w-lg bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden"
          >
            <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center">
              <div>
                <h3 className="font-medium text-gray-900 dark:text-white">Notification Settings</h3>
                <p className="text-xs text-gray-500 dark:text-white/50 mt-0.5">
                  Get reminders for upcoming assignments
                </p>
              </div>
              <button
                onClick={() => setShowSettings(false)}
                className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-5">
              {/* Email Notifications */}
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-500/20">
                      <Mail className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                    </div>
                    <div>
                      <h4 className="text-sm font-medium text-gray-900 dark:text-white">Email</h4>
                      <p className="text-[11px] text-gray-500 dark:text-white/40">Receive email reminders</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setNotificationSettings(s => ({ ...s, email: !s.email }))}
                    className={cn(
                      "w-10 h-6 rounded-full transition-colors relative",
                      notificationSettings.email ? "bg-gray-900 dark:bg-white" : "bg-gray-200 dark:bg-white/20"
                    )}
                  >
                    <div className={cn(
                      "w-4 h-4 rounded-full bg-white dark:bg-black absolute top-1 transition-transform",
                      notificationSettings.email ? "translate-x-5" : "translate-x-1"
                    )} />
                  </button>
                </div>
                {notificationSettings.email && (
                  <input
                    value={notificationSettings.emailAddress}
                    onChange={(e) => setNotificationSettings(s => ({ ...s, emailAddress: e.target.value }))}
                    placeholder="your@email.com"
                    className="w-full px-3 py-2 bg-white dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white"
                  />
                )}
              </div>

              {/* Discord Notifications */}
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-indigo-100 dark:bg-indigo-500/20">
                      <DiscordIcon className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                    </div>
                    <div>
                      <h4 className="text-sm font-medium text-gray-900 dark:text-white">Discord</h4>
                      <p className="text-[11px] text-gray-500 dark:text-white/40">Get DM or webhook alerts</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setNotificationSettings(s => ({ ...s, discord: !s.discord }))}
                    className={cn(
                      "w-10 h-6 rounded-full transition-colors relative",
                      notificationSettings.discord ? "bg-gray-900 dark:bg-white" : "bg-gray-200 dark:bg-white/20"
                    )}
                  >
                    <div className={cn(
                      "w-4 h-4 rounded-full bg-white dark:bg-black absolute top-1 transition-transform",
                      notificationSettings.discord ? "translate-x-5" : "translate-x-1"
                    )} />
                  </button>
                </div>
                {notificationSettings.discord && (
                  <input
                    value={notificationSettings.discordWebhook}
                    onChange={(e) => setNotificationSettings(s => ({ ...s, discordWebhook: e.target.value }))}
                    placeholder="Discord webhook URL"
                    className="w-full px-3 py-2 bg-white dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white"
                  />
                )}
              </div>

              {/* SMS Notifications */}
              <div className="p-4 rounded-xl bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-green-100 dark:bg-green-500/20">
                      <Phone className="w-4 h-4 text-green-600 dark:text-green-400" />
                    </div>
                    <div>
                      <h4 className="text-sm font-medium text-gray-900 dark:text-white">SMS</h4>
                      <p className="text-[11px] text-gray-500 dark:text-white/40">Text message reminders</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setNotificationSettings(s => ({ ...s, sms: !s.sms }))}
                    className={cn(
                      "w-10 h-6 rounded-full transition-colors relative",
                      notificationSettings.sms ? "bg-gray-900 dark:bg-white" : "bg-gray-200 dark:bg-white/20"
                    )}
                  >
                    <div className={cn(
                      "w-4 h-4 rounded-full bg-white dark:bg-black absolute top-1 transition-transform",
                      notificationSettings.sms ? "translate-x-5" : "translate-x-1"
                    )} />
                  </button>
                </div>
                {notificationSettings.sms && (
                  <input
                    value={notificationSettings.phoneNumber}
                    onChange={(e) => setNotificationSettings(s => ({ ...s, phoneNumber: e.target.value }))}
                    placeholder="+1 (555) 123-4567"
                    className="w-full px-3 py-2 bg-white dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white"
                  />
                )}
              </div>

              {/* Reminder Timing */}
              <div>
                <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-2">
                  Remind me before due date
                </label>
                <div className="flex flex-wrap gap-2">
                  {[1, 3, 6, 12, 24, 48].map((hours) => (
                    <button
                      key={hours}
                      onClick={() => {
                        setNotificationSettings(s => ({
                          ...s,
                          reminderHours: s.reminderHours.includes(hours)
                            ? s.reminderHours.filter(h => h !== hours)
                            : [...s.reminderHours, hours]
                        }));
                      }}
                      className={cn(
                        "px-3 py-1.5 rounded-lg text-xs font-medium transition-colors",
                        notificationSettings.reminderHours.includes(hours)
                          ? "bg-gray-900 dark:bg-white text-white dark:text-black"
                          : "bg-gray-100 dark:bg-white/5 text-gray-600 dark:text-white/50 hover:bg-gray-200 dark:hover:bg-white/10"
                      )}
                    >
                      {hours < 24 ? `${hours}h` : `${hours / 24}d`}
                    </button>
                  ))}
                </div>
              </div>

              <div className="pt-2 flex gap-3">
                <button
                  onClick={() => setShowSettings(false)}
                  className="flex-1 px-4 py-2.5 border border-gray-200 dark:border-white/10 rounded-lg text-sm text-gray-600 dark:text-white/70 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={saveNotificationSettings}
                  className="flex-1 px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-sm font-medium hover:opacity-90 transition-all"
                >
                  Save Settings
                </button>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </GraphBackground>
  );
}
