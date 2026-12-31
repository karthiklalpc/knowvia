/**
 * REST API client communicating with the Knowvia Django + PostgreSQL backend.
 */
import { API_ENDPOINTS, getApiBaseUrls } from '../config/api';
import { getSessionToken } from './storageService';

/**
 * Perform a JSON HTTP request against the Django API with optional token auth.
 * Automatically tries USB-forwarded localhost first, then the laptop's Wi-Fi IP.
 */
async function apiRequest(endpoint, options = {}) {
  const token = getSessionToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Token ${token}` } : {}),
    ...(options.headers || {}),
  };

  const baseUrls = getApiBaseUrls();
  let lastNetworkError = null;

  for (const baseUrl of baseUrls) {
    try {
      const response = await fetch(`${baseUrl}${endpoint}`, {
        ...options,
        headers,
      });

      if (response.status === 204) return {};
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const message = payload.detail || payload.non_field_errors?.[0] || 'Request failed.';
        throw new Error(message);
      }
      return payload;
    } catch (err) {
      // Retry the next candidate host on any Android/iOS/Web network connectivity failure.
      const msg = String(err?.message || '');
      const isNetworkError =
        err instanceof TypeError ||
        /network request failed|failed to fetch|fetch failed|failed to connect|connectexception|econnrefused|timed out|unable to resolve/i.test(msg);
      if (isNetworkError) {
        lastNetworkError = err;
        continue;
      }
      throw err;
    }
  }

  throw lastNetworkError || new Error('Could not reach the Knowvia Django server.');
}

// ---------- Public & Auth APIs ----------
export function fetchPublicOverview() { return apiRequest(API_ENDPOINTS.overview); }
export function fetchAuthConfig() { return apiRequest(API_ENDPOINTS.authConfig); }
export function registerMember(payload) { return apiRequest(API_ENDPOINTS.register, { method: 'POST', body: JSON.stringify(payload) }); }
export function loginAdmin(identifier, password) { return apiRequest(API_ENDPOINTS.login, { method: 'POST', body: JSON.stringify({ username: identifier, identifier, password }) }); }
export function requestPasswordReset(identifier) { return apiRequest(API_ENDPOINTS.forgotPassword, { method: 'POST', body: JSON.stringify({ identifier }) }); }
export function loginWithGoogle(idToken) { return apiRequest(API_ENDPOINTS.googleLogin, { method: 'POST', body: JSON.stringify({ id_token: idToken }) }); }
export function logoutAdmin() { return apiRequest(API_ENDPOINTS.logout, { method: 'POST' }); }
export function updateMyProfile(payload) { return apiRequest(API_ENDPOINTS.profile, { method: 'PATCH', body: JSON.stringify(payload) }); }

// ---------- Member Portal APIs ----------
export function fetchMemberDashboard() { return apiRequest(API_ENDPOINTS.memberDashboard); }
export function submitDoubt(payload) { return apiRequest(API_ENDPOINTS.doubts, { method: 'POST', body: JSON.stringify(payload) }); }

// ---------- Admin Dashboard & Management APIs ----------
export function fetchDashboardSummary() { return apiRequest(API_ENDPOINTS.dashboard); }
export function createManagedUser(payload) { return apiRequest(API_ENDPOINTS.manageUsers, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateManagedUser(profileId, payload) { return apiRequest(`${API_ENDPOINTS.manageUsers}${profileId}/`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function deleteManagedUser(profileId) { return apiRequest(`${API_ENDPOINTS.manageUsers}${profileId}/`, { method: 'DELETE' }); }

export function createSchoolClass(payload) { return apiRequest(API_ENDPOINTS.schoolClasses, { method: 'POST', body: JSON.stringify(payload) }); }
export function deleteSchoolClass(id) { return apiRequest(`${API_ENDPOINTS.schoolClasses}${id}/`, { method: 'DELETE' }); }

export function createSubject(payload) { return apiRequest(API_ENDPOINTS.subjects, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateSubject(id, payload) { return apiRequest(`${API_ENDPOINTS.subjects}${id}/`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function deleteSubject(id) { return apiRequest(`${API_ENDPOINTS.subjects}${id}/`, { method: 'DELETE' }); }

export function createChapter(payload) { return apiRequest(API_ENDPOINTS.chapters, { method: 'POST', body: JSON.stringify(payload) }); }
export function deleteChapter(id) { return apiRequest(`${API_ENDPOINTS.chapters}${id}/`, { method: 'DELETE' }); }

export function createTopic(payload) { return apiRequest(API_ENDPOINTS.topics, { method: 'POST', body: JSON.stringify(payload) }); }
export function deleteTopic(id) { return apiRequest(`${API_ENDPOINTS.topics}${id}/`, { method: 'DELETE' }); }

export function createVideoLesson(payload) { return apiRequest(API_ENDPOINTS.classes, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateVideoLesson(id, payload) { return apiRequest(`${API_ENDPOINTS.classes}${id}/`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function deleteVideoLesson(id) { return apiRequest(`${API_ENDPOINTS.classes}${id}/`, { method: 'DELETE' }); }

export function saveProgressRecord(payload) { return apiRequest(API_ENDPOINTS.progress, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateSettingValue(id, value) { return apiRequest(`${API_ENDPOINTS.settings}${id}/`, { method: 'PATCH', body: JSON.stringify({ value }) }); }

// ---------- Teacher Module APIs ----------
export function fetchTeacherDashboard() { return apiRequest(API_ENDPOINTS.teacherDashboard); }
export function updateTeacherProfile(payload) { return apiRequest(API_ENDPOINTS.teacherProfile, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function uploadTeacherVideo(payload) { return apiRequest(API_ENDPOINTS.teacherUploadVideo, { method: 'POST', body: JSON.stringify(payload) }); }
export function createStudentRemark(payload) { return apiRequest(API_ENDPOINTS.studentRemarks, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateStudentRemark(id, payload) { return apiRequest(`${API_ENDPOINTS.studentRemarks}${id}/`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function deleteStudentRemark(id) { return apiRequest(`${API_ENDPOINTS.studentRemarks}${id}/`, { method: 'DELETE' }); }
export function assignTeacherClass(payload) { return apiRequest(API_ENDPOINTS.teacherAssignments, { method: 'POST', body: JSON.stringify(payload) }); }
export function deleteTeacherAssignment(id) { return apiRequest(`${API_ENDPOINTS.teacherAssignments}${id}/`, { method: 'DELETE' }); }

// ---------- Student Module APIs ----------
export function fetchStudentDashboard() { return apiRequest(API_ENDPOINTS.studentDashboard); }
export function updateStudentProfile(payload) { return apiRequest(API_ENDPOINTS.studentProfile, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function toggleStudentSubject(subjectId) { return apiRequest(API_ENDPOINTS.studentSubjectToggle, { method: 'POST', body: JSON.stringify({ subject_id: subjectId }) }); }
export function askStudentQuestion(payload) { return apiRequest(API_ENDPOINTS.studentAsk, { method: 'POST', body: JSON.stringify(payload) }); }
export function updateStudentChapterProgress(payload) { return apiRequest(API_ENDPOINTS.studentProgress, { method: 'POST', body: JSON.stringify(payload) }); }
export function submitStudentQuiz(quizId, answers, timeTakenSec = 60) { return apiRequest(`/student/quizzes/${quizId}/submit/`, { method: 'POST', body: JSON.stringify({ answers, time_taken_sec: timeTakenSec }) }); }
export function logStudentVideoWatch(videoId, durationSec) { return apiRequest(API_ENDPOINTS.studentLogVideo, { method: 'POST', body: JSON.stringify({ video_id: videoId, duration_sec: durationSec }) }); }
