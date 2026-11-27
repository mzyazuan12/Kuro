import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useUser, useSupabaseClient } from '@supabase/auth-helpers-react';
import { ArrowLeft, User, Mail, Save, Upload, X, Key } from 'lucide-react';
import { getOpenRouterApiKey, setOpenRouterApiKey } from '../lib/api';
import { motion } from 'framer-motion';
import GraphBackground from './GraphBackground';
import { cn } from '../utils/cn';

export function SettingsPage() {
  const navigate = useNavigate();
  const user = useUser();
  const supabase = useSupabaseClient();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [openRouterKey, setOpenRouterKey] = useState('');
  const [openRouterKeyVisible, setOpenRouterKeyVisible] = useState(false);

  useEffect(() => {
    setOpenRouterKey(getOpenRouterApiKey());
  }, []);

  useEffect(() => {
    if (user) {
      // Get name from metadata, fallback to email username
      const displayName = user.user_metadata?.full_name ||
        user.user_metadata?.name ||
        user.user_metadata?.display_name ||
        user.email?.split('@')[0] ||
        '';
      setName(displayName);
      setEmail(user.email || '');
      // Get avatar from metadata or from auth.users table
      setAvatarUrl(user.user_metadata?.avatar_url ||
        user.user_metadata?.picture ||
        null);
    }
  }, [user]);

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      setError('Please upload an image file');
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError('Image size must be less than 5MB');
      return;
    }

    setIsLoading(true);
    setError(null);
    setSuccess(null);

    try {
      // First, try to upload to Supabase Storage
      let imageUrl: string;

      try {
        const fileExt = file.name.split('.').pop();
        const fileName = `${user?.id}-${Date.now()}.${fileExt}`;
        const filePath = `avatars/${fileName}`;

        // Check if bucket exists, if not, use base64 fallback
        const { data: buckets } = await supabase.storage.listBuckets();
        const bucketExists = buckets?.some(b => b.name === 'avatars');

        if (bucketExists) {
          // Upload to Supabase Storage
          const { data: uploadData, error: uploadError } = await supabase.storage
            .from('avatars')
            .upload(filePath, file, { 
              upsert: true,
              cacheControl: '3600',
              contentType: file.type
            });

          if (uploadError) {
            // If upload fails, try base64 fallback for smaller images
            if (file.size <= 1 * 1024 * 1024) {
              throw new Error('STORAGE_FAILED_USE_BASE64');
            }
            throw uploadError;
          }

          // Get public URL
          const { data: { publicUrl } } = supabase.storage
            .from('avatars')
            .getPublicUrl(filePath);

          imageUrl = publicUrl;
        } else {
          // Bucket doesn't exist, use base64 fallback for smaller images
          if (file.size <= 1 * 1024 * 1024) {
            throw new Error('STORAGE_FAILED_USE_BASE64');
          }
          throw new Error('Storage bucket not available. Please contact support.');
        }
      } catch (storageError: any) {
        // Fallback to base64 for images under 1MB
        if (storageError.message === 'STORAGE_FAILED_USE_BASE64' || file.size <= 1 * 1024 * 1024) {
          const reader = new FileReader();
          imageUrl = await new Promise<string>((resolve, reject) => {
            reader.onload = (e) => {
              const result = e.target?.result as string;
              resolve(result);
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
          });
        } else {
          throw storageError;
        }
      }

      // Update avatar URL in state
      setAvatarUrl(imageUrl);
      
      // Save to user metadata
      await updateUserMetadata({ avatar_url: imageUrl });
      
      setSuccess('Profile picture uploaded successfully!');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      console.error('Upload error:', err);
      const errorMessage = err.message || 'Failed to upload image. Please try again.';
      setError(errorMessage);
    } finally {
      setIsLoading(false);
      // Reset file input to allow re-uploading the same file
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const updateUserMetadata = async (updates: Record<string, any>) => {
    if (!user) return;

    const { error } = await supabase.auth.updateUser({
      data: updates
    });

    if (error) throw error;
  };

  const handleSave = async () => {
    if (!user) return;

    setIsSaving(true);
    setError(null);
    setSuccess(null);

    try {
      const updates: Record<string, any> = {};

      if (name && name !== (user.user_metadata?.full_name || user.user_metadata?.name || '')) {
        updates.full_name = name;
        updates.name = name;
      }



      if (Object.keys(updates).length > 0) {
        await updateUserMetadata(updates);
        setSuccess('Profile updated successfully!');
        setTimeout(() => setSuccess(null), 3000);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to update profile. Please try again.');
    } finally {
      setIsSaving(false);
    }
  };

  const handleRemoveAvatar = async () => {
    setAvatarUrl(null);
    await updateUserMetadata({ avatar_url: null });
  };

  // If user is not logged in from Supabase, show message
  if (!user) {
    return (
      <GraphBackground className="min-h-screen font-sans dark:text-white text-gray-900">
        <div className="flex items-center justify-center min-h-screen px-4">
          <div className="max-w-md w-full bg-white/80 dark:bg-black/40 backdrop-blur-xl rounded-2xl border border-gray-200 dark:border-white/10 p-8 text-center">
            <p className="text-gray-700 dark:text-white/70 mb-4">
              You need to be logged in to access settings.
            </p>
            <button
              onClick={() => navigate('/sign-in')}
              className="px-4 py-2 bg-gray-900 dark:bg-white text-white dark:text-gray-900 rounded-lg hover:opacity-90 transition-opacity"
            >
              Sign In
            </button>
          </div>
        </div>
      </GraphBackground>
    );
  }

  return (
    <GraphBackground className="min-h-screen font-sans dark:text-white text-gray-900">
      <div className="flex h-screen w-full bg-white dark:bg-[#050505]">
        <div className="flex-1 overflow-y-auto">
          <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
            {/* Header */}
            <div className="flex items-center gap-4 mb-8">
              <button
                onClick={() => navigate(-1)}
                className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors"
              >
                <ArrowLeft className="w-5 h-5 text-gray-700 dark:text-white/70" />
              </button>
              <h1 className="text-2xl font-semibold text-gray-900 dark:text-white">Settings</h1>
            </div>

            {/* Profile Section */}
            <div className="bg-white/80 dark:bg-black/40 backdrop-blur-xl rounded-2xl border border-gray-200 dark:border-white/10 p-6 mb-6">
              <h2 className="text-lg font-medium text-gray-900 dark:text-white mb-6">Profile</h2>

              {/* Avatar */}
              <div className="flex items-center gap-6 mb-6">
                <div className="relative">
                  <div className="w-24 h-24 rounded-full bg-gradient-to-tr from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 p-[2px] ring-2 ring-gray-300 dark:ring-white/10">
                    {avatarUrl ? (
                      <img
                        src={avatarUrl}
                        alt="Profile"
                        className="w-full h-full rounded-full object-cover bg-white dark:bg-black/50"
                      />
                    ) : (
                      <div className="w-full h-full rounded-full bg-white dark:bg-black/50 flex items-center justify-center">
                        <User className="w-10 h-10 text-gray-400 dark:text-white/40" />
                      </div>
                    )}
                  </div>
                  {avatarUrl && (
                    <button
                      onClick={handleRemoveAvatar}
                      className="absolute -top-1 -right-1 p-1 bg-red-500 rounded-full text-white hover:bg-red-600 transition-colors"
                      title="Remove avatar"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  )}
                </div>
                <div className="flex-1">
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isLoading}
                    className="px-4 py-2 bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 rounded-lg text-sm font-medium text-gray-700 dark:text-white/70 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    <Upload className="w-4 h-4" />
                    {isLoading ? 'Uploading...' : 'Upload Photo'}
                  </button>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="hidden"
                  />
                  <p className="text-xs text-gray-500 dark:text-white/40 mt-2">
                    JPG, PNG or GIF. Max size 5MB.
                  </p>
                </div>
              </div>

              {/* Name */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 dark:text-white/70 mb-2">
                  Name
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 dark:text-white/40" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-gray-300 dark:focus:ring-white/20 transition-all"
                    placeholder="Enter your name"
                  />
                </div>
              </div>

              {/* OpenRouter API Key */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 dark:text-white/70 mb-2">
                  OpenRouter API Key
                </label>
                <div className="relative">
                  <Key className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 dark:text-white/40" />
                  <input
                    type={openRouterKeyVisible ? 'text' : 'password'}
                    value={openRouterKey}
                    onChange={(e) => setOpenRouterKey(e.target.value)}
                    onBlur={() => {
                      setOpenRouterApiKey(openRouterKey);
                      setSuccess('API key saved locally. All AI requests will use your key.');
                      setTimeout(() => setSuccess(null), 3000);
                    }}
                    className="w-full pl-10 pr-20 py-2.5 bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-gray-300 dark:focus:ring-white/20 transition-all"
                    placeholder="sk-or-v1-..."
                  />
                  <button
                    type="button"
                    onClick={() => setOpenRouterKeyVisible(!openRouterKeyVisible)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-500 dark:text-white/40 hover:text-gray-700 dark:hover:text-white/60"
                  >
                    {openRouterKeyVisible ? 'Hide' : 'Show'}
                  </button>
                </div>
                <p className="text-xs text-gray-500 dark:text-white/40 mt-2">
                  Enter your own OpenRouter API key. All AI features (chat, voice, video, etc.) will use it. Your key is stored only in your browser and never on our servers. Get one at openrouter.ai
                </p>
              </div>

              {/* Email (read-only) */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 dark:text-white/70 mb-2">
                  Email
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 dark:text-white/40" />
                  <input
                    type="email"
                    value={email}
                    disabled
                    className="w-full pl-10 pr-4 py-2.5 bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10 rounded-lg text-gray-500 dark:text-white/40 cursor-not-allowed"
                  />
                </div>
                <p className="text-xs text-gray-500 dark:text-white/40 mt-2">
                  Email cannot be changed
                </p>
              </div>

              {/* Error/Success Messages */}
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mb-4 p-3 bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/20 rounded-lg text-sm text-red-700 dark:text-red-400"
                >
                  {error}
                </motion.div>
              )}

              {success && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mb-4 p-3 bg-green-50 dark:bg-green-500/10 border border-green-200 dark:border-green-500/20 rounded-lg text-sm text-green-700 dark:text-green-400"
                >
                  {success}
                </motion.div>
              )}

              {/* Save Button */}
              <button
                onClick={handleSave}
                disabled={isSaving}
                className={cn(
                  "w-full px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-gray-900 rounded-lg font-medium transition-all hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2",
                  isSaving && "opacity-50"
                )}
              >
                {isSaving ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white dark:border-gray-900 border-t-transparent rounded-full animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4" />
                    Save Changes
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>
    </GraphBackground>
  );
}

