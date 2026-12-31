/**
 * Persistent session storage for Web (localStorage) and Android/iOS (expo-file-system).
 * Ensures Student and Admin logins stay saved across app reloads and restarts.
 */
import { Platform } from 'react-native';

const STORAGE_KEY_TOKEN = 'knowvia_token';
const STORAGE_KEY_USER = 'knowvia_user';
const SESSION_FILENAME = 'knowvia_session.json';

let memoryToken = null;
let memoryUser = null;

/**
 * Safely resolve the bundled expo-file-system File object on native platforms.
 */
function getNativeSessionFile() {
  if (Platform.OS === 'web') return null;
  try {
    const fs = require('expo-file-system');
    if (fs?.Paths?.document && fs?.File) {
      return new fs.File(fs.Paths.document, SESSION_FILENAME);
    }
  } catch (_) {
    // Fallback cleanly to memory-only session if native FS is unavailable.
  }
  return null;
}

/**
 * Load any previously saved session into memory when the app boots.
 * Returns `{ token, user }` or `{ token: null, user: null }`.
 */
export async function hydrateSession() {
  if (memoryToken && memoryUser) {
    return { token: memoryToken, user: memoryUser };
  }

  // Web persistence via localStorage
  if (Platform.OS === 'web' && typeof window !== 'undefined' && window.localStorage) {
    try {
      const token = window.localStorage.getItem(STORAGE_KEY_TOKEN);
      const rawUser = window.localStorage.getItem(STORAGE_KEY_USER);
      if (token && rawUser) {
        memoryToken = token;
        memoryUser = JSON.parse(rawUser);
        return { token: memoryToken, user: memoryUser };
      }
    } catch (_) {
      // Ignore malformed localStorage entries.
    }
    return { token: null, user: null };
  }

  // Native Android/iOS persistence via bundled expo-file-system
  try {
    const file = getNativeSessionFile();
    if (file && file.exists) {
      const raw = await file.text();
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed?.token && parsed?.user) {
          memoryToken = parsed.token;
          memoryUser = parsed.user;
          return { token: memoryToken, user: memoryUser };
        }
      }
    }
  } catch (_) {
    // Corrupt or unreadable file is safely treated as signed out.
  }
  return { token: null, user: null };
}

/**
 * Persist the authenticated DRF token and user profile (Student, Teacher, Parent, or Admin).
 */
export function saveSession(token, user) {
  memoryToken = token;
  memoryUser = user;

  if (Platform.OS === 'web' && typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.setItem(STORAGE_KEY_TOKEN, token);
      window.localStorage.setItem(STORAGE_KEY_USER, JSON.stringify(user));
    } catch (_) {}
    return;
  }

  try {
    const file = getNativeSessionFile();
    if (file) {
      file.write(JSON.stringify({ token, user }));
    }
  } catch (_) {
    // Memory fallback remains valid for the active session.
  }
}

/**
 * Retrieve the active authentication token from memory or web localStorage.
 */
export function getSessionToken() {
  if (memoryToken) return memoryToken;
  if (Platform.OS === 'web' && typeof window !== 'undefined' && window.localStorage) {
    memoryToken = window.localStorage.getItem(STORAGE_KEY_TOKEN);
  }
  return memoryToken;
}

/**
 * Retrieve the active user profile from memory or web localStorage.
 */
export function getSessionUser() {
  if (memoryUser) return memoryUser;
  if (Platform.OS === 'web' && typeof window !== 'undefined' && window.localStorage) {
    const raw = window.localStorage.getItem(STORAGE_KEY_USER);
    if (raw) {
      try {
        memoryUser = JSON.parse(raw);
      } catch (_) {}
    }
  }
  return memoryUser;
}

/**
 * Completely clear persisted session data during Student or Admin logout.
 */
export function clearSession() {
  memoryToken = null;
  memoryUser = null;

  if (Platform.OS === 'web' && typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.removeItem(STORAGE_KEY_TOKEN);
      window.localStorage.removeItem(STORAGE_KEY_USER);
    } catch (_) {}
    return;
  }

  try {
    const file = getNativeSessionFile();
    if (file && file.exists) {
      file.delete();
    }
  } catch (_) {}
}
