import { useEffect } from 'react';
import { Auth } from '@supabase/auth-ui-react';
import { ThemeSupa } from '@supabase/auth-ui-shared';
import { supabase } from '../main';
import { useUser } from '@supabase/auth-helpers-react';
import { Sun, Moon, Sparkles } from 'lucide-react';
import { useTheme } from '../hooks/useTheme';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { KuroLogoAnimated } from './KuroLogo';

export default function SignInPage() {
  const { theme, toggleTheme } = useTheme();
  const user = useUser();
  const navigate = useNavigate();

  useEffect(() => {
    if (user) {
      navigate('/chat', { replace: true });
    }
  }, [user, navigate]);

  if (user) {
    return (
      <div className="flex flex-col items-center justify-center h-screen bg-white dark:bg-[#050505]">
        <p className="text-gray-600 dark:text-white/60">You are already signed in.</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-white dark:bg-[#050505]">
        <div className="hidden lg:flex lg:flex-1 relative overflow-hidden bg-gradient-to-br from-gray-50 to-gray-100 dark:from-[#0a0a0a] dark:to-[#111]">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_var(--tw-gradient-stops))] from-gray-200/50 via-transparent to-transparent dark:from-white/5" />
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_bottom_right,_var(--tw-gradient-stops))] from-gray-300/30 via-transparent to-transparent dark:from-white/3" />

            <div className="relative z-10 flex flex-col items-center justify-center w-full">
              <motion.div
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.6 }}
                className="flex flex-col items-center"
              >
                <KuroLogoAnimated 
                  size={400} 
                  transparent 
                  strokeColor={theme === 'dark' ? 'white' : 'black'} 
                />
              </motion.div>
            </div>

          <div className="absolute bottom-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-gray-300 dark:via-white/10 to-transparent" />
        </div>

      <div className="flex-1 flex flex-col min-h-screen">
        <header className="flex items-center justify-between px-6 py-4">
          <div className="lg:hidden flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-300 dark:ring-white/10 flex items-center justify-center">
              <span className="text-gray-900 dark:text-white font-bold text-sm">T0</span>
            </div>
            <span className="font-medium text-gray-900 dark:text-white">Kuro</span>
          </div>
          <div className="flex-1 lg:flex-none" />
          <button
            onClick={toggleTheme}
            className="p-2 rounded-xl hover:bg-gray-100 dark:hover:bg-white/5 text-gray-500 dark:text-white/50 transition-colors"
          >
            {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
          </button>
        </header>

        <div className="flex-1 flex items-center justify-center px-6 py-12">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="w-full max-w-sm"
          >
            <div className="text-center mb-8">
              
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-2">Welcome back</h2>
              <p className="text-sm text-gray-500 dark:text-white/40">Sign in to continue your learning journey</p>
            </div>

            <div className="space-y-6">
              <div className="[&_.supabase-auth-ui_input]:!bg-gray-50 [&_.supabase-auth-ui_input]:dark:!bg-white/5 [&_.supabase-auth-ui_input]:!border-gray-200 [&_.supabase-auth-ui_input]:dark:!border-white/10 [&_.supabase-auth-ui_input]:!rounded-xl [&_.supabase-auth-ui_input]:!py-3 [&_.supabase-auth-ui_button]:!rounded-xl [&_.supabase-auth-ui_button]:!py-3 [&_.supabase-auth-ui_button]:!font-medium">
                <Auth
                  supabaseClient={supabase}
                  appearance={{
                    theme: ThemeSupa,
                    variables: {
                      default: {
                        colors: {
                          brand: '#171717',
                          brandAccent: '#262626',
                          inputBackground: 'transparent',
                          inputBorder: theme === 'dark' ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.1)',
                          inputText: theme === 'dark' ? '#fff' : '#171717',
                          inputPlaceholder: theme === 'dark' ? 'rgba(255,255,255,0.4)' : 'rgba(0,0,0,0.4)',
                        },
                        borderWidths: {
                          buttonBorderWidth: '1px',
                          inputBorderWidth: '1px',
                        },
                        radii: {
                          borderRadiusButton: '12px',
                          buttonBorderRadius: '12px',
                          inputBorderRadius: '12px',
                        },
                      },
                    },
                    className: {
                      container: 'space-y-4',
                      button: 'transition-all duration-200 hover:opacity-90',
                      input: 'transition-all duration-200 focus:ring-2 focus:ring-gray-900/10 dark:focus:ring-white/10',
                    },
                  }}
                  theme={theme === 'dark' ? 'dark' : 'light'}
                  providers={['google', 'github']}
                  view="sign_in"
                />
              </div>

              <div className="text-center">
                <p className="text-sm text-gray-500 dark:text-white/40">
                  Don't have an account?{' '}
                  <Link to="/sign-up" className="font-medium text-gray-900 dark:text-white hover:underline">
                    Sign up
                  </Link>
                </p>
              </div>
            </div>

            <div className="mt-8 pt-6 border-t border-gray-200 dark:border-white/5">
              <Link
                to="/"
                className="flex items-center justify-center gap-2 text-sm text-gray-500 dark:text-white/40 hover:text-gray-900 dark:hover:text-white transition-colors"
              >
                <span>Back to home</span>
              </Link>
            </div>
          </motion.div>
        </div>

        <footer className="px-6 py-4 text-center">
          <p className="text-xs text-gray-400 dark:text-white/30">
            By continuing, you agree to our Terms of Service and Privacy Policy
          </p>
        </footer>
      </div>
    </div>
  );
}

export { SignInPage };
