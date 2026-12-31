/**
 * Centralized API endpoint definitions connecting React Native to Django + PostgreSQL.
 * Automatically tries the laptop's Wi-Fi IP first (Expo Go / LAN),
 * and also falls back to USB-forwarded localhost (`adb reverse tcp:8000 tcp:8000`).
 */
import { Platform } from 'react-native';

const LAN_SERVER_URL = 'http://192.168.1.36:8000/api/v1';
const LOCAL_SERVER_URL = 'http://127.0.0.1:8000/api/v1';

/**
 * Determine the preferred local Django API host for the active platform.
 */
export function getApiBaseUrl() {
  if (Platform.OS === 'android') {
    return LAN_SERVER_URL;
  }
  return LOCAL_SERVER_URL;
}

/**
 * Return candidate API base URLs in priority order:
 * - Android: Wi-Fi LAN IP first (works immediately in Expo Go without USB), then USB localhost.
 * - Web: localhost first, then LAN IP.
 */
export function getApiBaseUrls() {
  if (Platform.OS === 'android') {
    return [LAN_SERVER_URL, LOCAL_SERVER_URL];
  }
  return [LOCAL_SERVER_URL, LAN_SERVER_URL];
}

export const API_ENDPOINTS = {
  overview: '/learning/overview/',
  authConfig: '/auth/config/',
  register: '/auth/register/',
  login: '/auth/login/',
  forgotPassword: '/auth/forgot-password/',
  googleLogin: '/auth/google/',
  logout: '/auth/logout/',
  currentUser: '/auth/me/',
  profile: '/auth/profile/',
  manageUsers: '/auth/manage-users/',
  teacherDashboard: '/auth/teacher/dashboard/',
  teacherProfile: '/auth/teacher/profile/',
  teacherUploadVideo: '/auth/teacher/upload-video/',
  teacherAssignments: '/auth/teacher-assignments/',
  studentRemarks: '/auth/student-remarks/',
  studentDashboard: '/student/dashboard/',
  studentProfile: '/student/profile/',
  studentSubjectToggle: '/student/subjects/toggle/',
  studentAsk: '/student/ask/',
  studentProgress: '/student/progress/',
  studentLogVideo: '/student/history/video/',
  memberDashboard: '/learning/member-dashboard/',
  dashboard: '/learning/dashboard/',
  schoolClasses: '/learning/school-classes/',
  subjects: '/learning/subjects/',
  chapters: '/learning/chapters/',
  topics: '/learning/topics/',
  institutes: '/learning/institutes/',
  classes: '/learning/classes/',
  doubts: '/learning/doubts/',
  progress: '/learning/progress/',
  reports: '/learning/reports/',
  settings: '/learning/settings/',
};
