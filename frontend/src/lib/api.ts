/** API base URL for production (e.g. https://your-backend.onrender.com). Empty = same origin. */
export function getApiBaseUrl(): string {
  try {
    return (import.meta.env.VITE_API_URL as string) || '';
  } catch {
    return '';
  }
}

/** Storage key for user's OpenRouter API key (never sent to our server except in request headers to OpenRouter) */
const OPENROUTER_KEY_STORAGE = 'openrouter-api-key';

/** Get the user's OpenRouter API key from localStorage. Never logged or persisted server-side by us. */
export function getOpenRouterApiKey(): string {
  if (typeof window === 'undefined') return '';
  try {
    return (localStorage.getItem(OPENROUTER_KEY_STORAGE) || '').trim();
  } catch {
    return '';
  }
}

/** Save the user's OpenRouter API key to localStorage. */
export function setOpenRouterApiKey(key: string): void {
  if (typeof window === 'undefined') return;
  try {
    const v = (key || '').trim();
    if (v) localStorage.setItem(OPENROUTER_KEY_STORAGE, v);
    else localStorage.removeItem(OPENROUTER_KEY_STORAGE);
  } catch {
    // ignore
  }
}

/** Headers to include in API requests that use OpenRouter. Merges with existing headers. */
export function getApiHeaders(extra?: Record<string, string>): Record<string, string> {
  const key = getOpenRouterApiKey();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...extra,
  };
  if (key) headers['X-OpenRouter-API-Key'] = key;
  return headers;
}
