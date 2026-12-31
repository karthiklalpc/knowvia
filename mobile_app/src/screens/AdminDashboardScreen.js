/**
 * Full Knowvia Admin Control Suite for Android & React Native Web:
 * Overview | Students | Teachers | Classes | Subjects | Chapters & Topics |
 * Videos | Publishing | Users | Progress | Reports | Profile & Settings
 */
import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Linking,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import AdminFormModal from '../components/AdminFormModal';
import Header from '../components/Header';
import PrimaryButton from '../components/PrimaryButton';
import StatCard from '../components/StatCard';
import { getApiBaseUrl } from '../config/api';
import { COLORS, RADIUS, SPACING } from '../constants/theme';
import {
  createChapter,
  createManagedUser,
  createSchoolClass,
  createSubject,
  createTopic,
  createVideoLesson,
  deleteChapter,
  deleteManagedUser,
  deleteSchoolClass,
  deleteSubject,
  deleteTopic,
  deleteVideoLesson,
  fetchDashboardSummary,
  updateManagedUser,
  updateMyProfile,
  updateSettingValue,
  updateSubject,
  updateVideoLesson,
} from '../services/apiService';
import { saveSession, getSessionToken } from '../services/storageService';

const TABS = [
  { key: 'overview', label: 'Overview' },
  { key: 'students', label: 'Students' },
  { key: 'teachers', label: 'Teachers' },
  { key: 'classes', label: 'Classes' },
  { key: 'subjects', label: 'Subjects' },
  { key: 'chapters', label: 'Chapters' },
  { key: 'videos', label: 'Videos' },
  { key: 'publishing', label: 'Publishing' },
  { key: 'users', label: 'Users' },
  { key: 'progress', label: 'Progress' },
  { key: 'reports', label: 'Reports' },
  { key: 'profile', label: 'Profile' },
];

const PUBLISH_STATUSES = ['draft', 'pending', 'published', 'hidden'];
const ROLE_OPTIONS = [
  { value: 'student', label: 'Student' },
  { value: 'teacher', label: 'Teacher' },
  { value: 'institute_admin', label: 'Inst Admin' },
  { value: 'platform_admin', label: 'Platform Admin' },
  { value: 'parent', label: 'Parent' },
];

/**
 * Render the 12-module Knowvia Admin Dashboard connected live to PostgreSQL.
 */
export default function AdminDashboardScreen({ user, onHome, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [dashboard, setDashboard] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Generic modal form state for add/edit across modules
  const [modalConfig, setModalConfig] = useState(null);
  const [formValues, setFormValues] = useState({});
  const [saving, setSaving] = useState(false);

  // Profile form state
  const [profName, setProfName] = useState(user.full_name || '');
  const [profEmail, setProfEmail] = useState(user.email || '');
  const [profPhone, setProfPhone] = useState(user.phone_number || '');
  const [profPassword, setProfPassword] = useState('');

  /** Load full admin dashboard datasets from Django + PostgreSQL. */
  const loadDashboard = useCallback(async () => {
    setError('');
    try {
      const data = await fetchDashboardSummary();
      setDashboard(data);
    } catch (err) {
      setError(err.message || 'Unable to load dashboard metrics.');
    }
  }, []);

  /** Initial load on mount. */
  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  /** Pull-to-refresh handler. */
  async function handleRefresh() {
    setRefreshing(true);
    await loadDashboard();
    setRefreshing(false);
  }

  /** Run an admin mutation with clean status banner and auto-refresh. */
  async function runAction(actionFn, successText) {
    setError('');
    setNotice('');
    try {
      await actionFn();
      setNotice(successText);
      await loadDashboard();
    } catch (err) {
      setError(err.message || 'Action failed.');
    }
  }

  /** Open a declarative AdminFormModal for creating or editing a record. */
  function openModal(title, fields, initialValues, onSubmitFn) {
    setFormValues(initialValues || {});
    setModalConfig({ title, fields, onSubmitFn });
  }

  /** Submit the active modal form. */
  async function handleModalSubmit() {
    if (!modalConfig) return;
    setSaving(true);
    try {
      await modalConfig.onSubmitFn(formValues);
      setModalConfig(null);
      setNotice('Saved successfully.');
      await loadDashboard();
    } catch (err) {
      Alert.alert('Save Failed', err.message || 'Please check your input.');
    } finally {
      setSaving(false);
    }
  }

  /** Save the signed-in admin's profile info and optional new password. */
  async function handleSaveProfile() {
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const payload = { full_name: profName, email: profEmail, phone_number: profPhone };
      if (profPassword.trim()) payload.new_password = profPassword.trim();
      const res = await updateMyProfile(payload);
      saveSession(getSessionToken(), res.user);
      setProfPassword('');
      setNotice('Profile updated successfully.');
      await loadDashboard();
    } catch (err) {
      setError(err.message || 'Could not update profile.');
    } finally {
      setSaving(false);
    }
  }

  const kpis = dashboard?.kpis || {
    total_students: 0, total_teachers: 0, total_classes: 0, total_subjects: 0,
    total_videos: 0, published_classes: 0, pending_classes: 0,
    chapters: 0, topics: 0, doubts_total: 0, doubts_resolved: 0,
    total_users: 0, blocked_users: 0, avg_progress: 0, avg_quiz_score: 0,
  };
  const subjects = dashboard?.subjects || [];
  const chapters = dashboard?.chapters || [];
  const schoolClasses = dashboard?.school_classes || [];
  const institutes = dashboard?.institutes || [];
  const teachers = dashboard?.teachers || [];
  const students = dashboard?.students || [];
  const users = dashboard?.users || [];
  const videos = dashboard?.recent_classes || [];
  const progressRecords = dashboard?.progress_records || [];
  const settings = dashboard?.settings || [];

  const subjectOpts = subjects.map((s) => ({ value: s.id, label: s.name }));
  const chapterOpts = chapters.map((c) => ({ value: c.id, label: `Ch.${c.number}` }));
  const instituteOpts = institutes.map((i) => ({ value: i.id, label: i.name }));
  const classOpts = schoolClasses.map((c) => ({ value: c.id, label: c.name }));
  const teacherOpts = teachers.map((t) => ({ value: t.user, label: t.full_name || t.username }));

  /** Filter user list cleanly using the search box. */
  function matchesSearch(profile) {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      profile.username.toLowerCase().includes(q) ||
      (profile.full_name || '').toLowerCase().includes(q) ||
      (profile.email || '').toLowerCase().includes(q) ||
      (profile.role_label || '').toLowerCase().includes(q)
    );
  }

  /** Render add/edit modals for Students and Teachers. */
  function openMemberModal(role, existing = null) {
    const isTeacher = role === 'teacher';
    const fields = [
      ...(!existing ? [{ key: 'username', label: 'Username', placeholder: `${role}_name`, noCap: true }] : []),
      { key: 'full_name', label: 'Full Name', placeholder: 'Full name' },
      { key: 'email', label: 'Email', placeholder: 'name@example.com', noCap: true },
      { key: 'phone_number', label: 'Phone', placeholder: 'Optional' },
      { key: 'password', label: existing ? 'New Password (optional)' : 'Password', placeholder: 'Default: Knowvia@2026', secure: true, noCap: true },
      ...(isTeacher
        ? [{ key: 'assigned_subject_ids', label: 'Assign Subjects', options: subjectOpts, multi: true }]
        : [
            { key: 'school_class', label: 'Class / Batch', options: classOpts },
            { key: 'learning_level', label: 'Level', options: [
              { value: 'beginner', label: 'Beginner' },
              { value: 'intermediate', label: 'Intermediate' },
              { value: 'advanced', label: 'Advanced' },
            ]},
          ]),
    ];
    openModal(
      existing ? `Edit ${isTeacher ? 'Teacher' : 'Student'}` : `Add ${isTeacher ? 'Teacher' : 'Student'}`,
      fields,
      existing
        ? {
            full_name: existing.full_name,
            email: existing.email,
            phone_number: existing.phone_number || '',
            password: '',
            school_class: existing.school_class,
            learning_level: existing.learning_level,
            assigned_subject_ids: existing.assigned_subject_ids || [],
          }
        : { role, learning_level: 'intermediate', assigned_subject_ids: [] },
      (vals) => existing
        ? updateManagedUser(existing.id, vals)
        : createManagedUser({ ...vals, role })
    );
  }

  return (
    <View style={styles.screen}>
      <Header
        secondaryLabel="Home"
        onSecondaryPress={onHome}
        actionLabel="Logout"
        actionDanger
        onActionPress={onLogout}
        onBrandPress={onHome}
      />

      {/* Horizontal Tab Bar */}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.tabBar} contentContainerStyle={styles.tabBarContent}>
        {TABS.map((tab) => (
          <TouchableOpacity
            key={tab.key}
            style={[styles.tabChip, activeTab === tab.key && styles.tabChipActive]}
            onPress={() => { setActiveTab(tab.key); setNotice(''); setError(''); }}
          >
            <Text style={[styles.tabText, activeTab === tab.key && styles.tabTextActive]}>{tab.label}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      <ScrollView
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />}
      >
        {error ? <View style={styles.errorBox}><Text style={styles.errorText}>{error}</Text></View> : null}
        {notice ? <View style={styles.noticeBox}><Text style={styles.noticeText}>{notice}</Text></View> : null}

        {/* 1. OVERVIEW */}
        {activeTab === 'overview' && (
          <>
            <Text style={styles.heading}>Dashboard Overview</Text>
            <Text style={styles.subtext}>Welcome, {user.username} &bull; Live PostgreSQL data</Text>
            <View style={styles.statsRow}>
              <StatCard label="Students" value={kpis.total_students} accent={COLORS.orange} />
              <StatCard label="Teachers" value={kpis.total_teachers} accent={COLORS.emerald} />
            </View>
            <View style={styles.statsRow}>
              <StatCard label="Classes" value={kpis.total_classes} meta={`${kpis.total_videos} videos`} accent={COLORS.plum} />
              <StatCard label="Subjects" value={kpis.total_subjects} meta={`${kpis.chapters} ch`} accent={COLORS.teal} />
            </View>
            <View style={styles.statsRow}>
              <StatCard label="Published" value={kpis.published_classes} meta={`${kpis.pending_classes} pending`} accent={COLORS.emerald} />
              <StatCard label="Avg Progress" value={`${kpis.avg_progress}%`} meta={`Quiz ${kpis.avg_quiz_score}%`} accent={COLORS.orange} />
            </View>
          </>
        )}

        {/* 2. STUDENTS */}
        {activeTab === 'students' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Students ({students.length})</Text>
              <PrimaryButton label="+ Add" color={COLORS.orange} onPress={() => openMemberModal('student')} />
            </View>
            {students.map((s) => (
              <View key={s.id} style={styles.card}>
                <Text style={styles.cardTitle}>{s.full_name} ({s.username})</Text>
                <Text style={styles.cardMeta}>{s.email} &bull; {s.school_class_name || 'No Class'} &bull; {s.is_active ? 'Active' : 'Blocked'}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Edit" onPress={() => openMemberModal('student', s)} />
                  <SmallBtn label={s.is_active ? 'Block' : 'Unblock'} onPress={() => runAction(() => updateManagedUser(s.id, { is_active: !s.is_active }), 'Status updated.')} />
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteManagedUser(s.id), 'Student deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 3. TEACHERS */}
        {activeTab === 'teachers' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Teachers ({teachers.length})</Text>
              <PrimaryButton label="+ Add" color={COLORS.orange} onPress={() => openMemberModal('teacher')} />
            </View>
            {teachers.map((t) => (
              <View key={t.id} style={styles.card}>
                <Text style={styles.cardTitle}>{t.full_name} ({t.username})</Text>
                <Text style={styles.cardMeta}>Subjects: {(t.assigned_subject_names || []).join(', ') || 'Unassigned'}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Edit / Assign" onPress={() => openMemberModal('teacher', t)} />
                  <SmallBtn label={t.is_active ? 'Block' : 'Unblock'} onPress={() => runAction(() => updateManagedUser(t.id, { is_active: !t.is_active }), 'Status updated.')} />
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteManagedUser(t.id), 'Teacher deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 4. CLASSES */}
        {activeTab === 'classes' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Classes ({schoolClasses.length})</Text>
              <PrimaryButton label="+ Add" color={COLORS.orange} onPress={() => openModal('Create Class', [
                { key: 'name', label: 'Class Name', placeholder: 'CBSE 10 Science B' },
                { key: 'grade_level', label: 'Grade', placeholder: 'Class 10' },
                { key: 'section', label: 'Section', placeholder: 'B' },
                { key: 'institute', label: 'Institute', options: instituteOpts },
                { key: 'class_teacher', label: 'Teacher', options: teacherOpts },
                { key: 'subjects', label: 'Subjects', options: subjectOpts, multi: true },
              ], { grade_level: 'Class 10', section: 'A', subjects: [] }, createSchoolClass)} />
            </View>
            {schoolClasses.map((sc) => (
              <View key={sc.id} style={styles.card}>
                <Text style={styles.cardTitle}>{sc.name}</Text>
                <Text style={styles.cardMeta}>{sc.grade_level} {sc.section} &bull; Teacher: {sc.teacher_name} &bull; {sc.student_count} students</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteSchoolClass(sc.id), 'Class deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 5. SUBJECTS */}
        {activeTab === 'subjects' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Subjects ({subjects.length})</Text>
              <PrimaryButton label="+ Add" color={COLORS.orange} onPress={() => openModal('Add Subject', [
                { key: 'name', label: 'Subject Name', placeholder: 'Mathematics' },
                { key: 'board', label: 'Board', placeholder: 'CBSE' },
                { key: 'grade_level', label: 'Grade', placeholder: 'Class 10' },
                { key: 'description', label: 'Description', placeholder: 'Summary' },
              ], { board: 'CBSE', grade_level: 'Class 10' }, createSubject)} />
            </View>
            {subjects.map((s) => (
              <View key={s.id} style={styles.card}>
                <Text style={styles.cardTitle}>{s.name} ({s.board} {s.grade_level})</Text>
                <Text style={styles.cardMeta}>{s.chapter_count} chapters &bull; {s.description}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Edit" onPress={() => openModal('Edit Subject', [
                    { key: 'name', label: 'Name' },
                    { key: 'board', label: 'Board' },
                    { key: 'grade_level', label: 'Grade' },
                    { key: 'description', label: 'Description' },
                  ], s, (vals) => updateSubject(s.id, vals))} />
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteSubject(s.id), 'Subject deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 6. CHAPTERS & TOPICS */}
        {activeTab === 'chapters' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Chapters &amp; Topics</Text>
              <View style={styles.btnRow}>
                <SmallBtn label="+ Chapter" onPress={() => openModal('Add Chapter', [
                  { key: 'subject', label: 'Subject', options: subjectOpts },
                  { key: 'number', label: 'Chapter #', numeric: true },
                  { key: 'title', label: 'Title' },
                  { key: 'summary', label: 'Summary' },
                ], { subject: subjects[0]?.id }, (vals) => createChapter({ ...vals, number: Number(vals.number) }))} />
                <SmallBtn label="+ Topic" onPress={() => openModal('Add Topic', [
                  { key: 'chapter', label: 'Chapter', options: chapterOpts },
                  { key: 'title', label: 'Topic Title' },
                  { key: 'key_formula', label: 'Formula' },
                  { key: 'curated_notes', label: 'Notes' },
                ], { chapter: chapters[0]?.id, order: 1 }, createTopic)} />
              </View>
            </View>
            {chapters.map((ch) => (
              <View key={ch.id} style={styles.card}>
                <Text style={styles.cardTitle}>Ch. {ch.number}: {ch.title}</Text>
                <Text style={styles.cardMeta}>{ch.subject_name} &bull; {ch.topic_count} topics</Text>
                {(ch.topics || []).map((t) => (
                  <View key={t.id} style={styles.subRow}>
                    <Text style={styles.subRowText}>&bull; {t.title} {t.key_formula ? `(${t.key_formula})` : ''}</Text>
                    <TouchableOpacity onPress={() => runAction(() => deleteTopic(t.id), 'Topic deleted.')}>
                      <Text style={styles.dangerLink}>Remove</Text>
                    </TouchableOpacity>
                  </View>
                ))}
                <View style={styles.btnRow}>
                  <SmallBtn label="Delete Chapter" danger onPress={() => runAction(() => deleteChapter(ch.id), 'Chapter deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 7. VIDEO MANAGEMENT */}
        {activeTab === 'videos' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Videos ({videos.length})</Text>
              <PrimaryButton label="+ Add" color={COLORS.orange} onPress={() => openModal('Add Video Lesson', [
                { key: 'title', label: 'Title' },
                { key: 'institute', label: 'Institute', options: instituteOpts },
                { key: 'chapter', label: 'Chapter', options: chapterOpts },
                { key: 'video_url', label: 'Video URL', noCap: true },
                { key: 'duration_minutes', label: 'Duration (min)', numeric: true },
                { key: 'checkpoint_count', label: 'Checkpoints', numeric: true },
              ], { institute: institutes[0]?.id, chapter: chapters[0]?.id, duration_minutes: '25', checkpoint_count: '0', status: 'pending' },
                (vals) => createVideoLesson({ ...vals, duration_minutes: Number(vals.duration_minutes || 25), checkpoint_count: Number(vals.checkpoint_count || 0) }))} />
            </View>
            {videos.map((v) => (
              <View key={v.id} style={styles.card}>
                <Text style={styles.cardTitle}>{v.title}</Text>
                <Text style={styles.cardMeta}>{v.chapter_title} &bull; {v.duration_minutes} min &bull; {v.status_label}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteVideoLesson(v.id), 'Video deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 8. CONTENT PUBLISHING */}
        {activeTab === 'publishing' && (
          <>
            <Text style={styles.heading}>Content Publishing</Text>
            {videos.map((v) => (
              <View key={v.id} style={styles.card}>
                <Text style={styles.cardTitle}>{v.title}</Text>
                <Text style={styles.cardMeta}>Current: {v.status_label}</Text>
                <View style={styles.btnRow}>
                  {PUBLISH_STATUSES.map((st) => (
                    <SmallBtn
                      key={st}
                      label={st.toUpperCase()}
                      active={v.status === st}
                      onPress={() => runAction(() => updateVideoLesson(v.id, { status: st }), `Set to ${st}.`)}
                    />
                  ))}
                </View>
              </View>
            ))}
          </>
        )}

        {/* 9. USER MANAGEMENT */}
        {activeTab === 'users' && (
          <>
            <Text style={styles.heading}>Users ({users.length})</Text>
            <TextInput
              style={styles.searchInput}
              placeholder="Search users, email, or role..."
              placeholderTextColor={COLORS.placeholder}
              value={searchQuery}
              onChangeText={setSearchQuery}
            />
            {users.filter(matchesSearch).map((u) => (
              <View key={u.id} style={styles.card}>
                <Text style={styles.cardTitle}>{u.username} &bull; {u.role_label}</Text>
                <Text style={styles.cardMeta}>{u.email} &bull; {u.is_active ? 'Active' : 'Blocked'}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Role" onPress={() => openModal(`Change Role: ${u.username}`, [
                    { key: 'role', label: 'Select Role', options: ROLE_OPTIONS },
                  ], { role: u.role }, (vals) => updateManagedUser(u.id, vals))} />
                  <SmallBtn label={u.is_active ? 'Block' : 'Unblock'} onPress={() => runAction(() => updateManagedUser(u.id, { is_active: !u.is_active }), 'User status updated.')} />
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteManagedUser(u.id), 'User deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 10. PROGRESS MONITORING */}
        {activeTab === 'progress' && (
          <>
            <Text style={styles.heading}>Progress Monitoring</Text>
            {progressRecords.map((p) => (
              <View key={p.id} style={styles.card}>
                <Text style={styles.cardTitle}>{p.student_name} &bull; Ch. {p.chapter_number}</Text>
                <Text style={styles.cardMeta}>Completion: {p.completion_percent}% &bull; Quiz: {p.quiz_score}% &bull; Videos: {p.videos_watched} &bull; Doubts: {p.doubts_asked}</Text>
                <View style={styles.progressTrack}>
                  <View style={[styles.progressFill, { width: `${p.completion_percent}%` }]} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 11. REPORTS */}
        {activeTab === 'reports' && (
          <>
            <Text style={styles.heading}>Reports &amp; Exports</Text>
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Executive Summary</Text>
              <Text style={styles.cardMeta}>Students: {kpis.total_students} | Teachers: {kpis.total_teachers}</Text>
              <Text style={styles.cardMeta}>Classes: {kpis.total_classes} | Subjects: {kpis.total_subjects}</Text>
              <Text style={styles.cardMeta}>Avg Progress: {kpis.avg_progress}% | Avg Quiz: {kpis.avg_quiz_score}%</Text>
              <Text style={styles.cardMeta}>Doubts: {kpis.doubts_total} ({kpis.doubts_resolved} resolved)</Text>
            </View>
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Download CSV Reports</Text>
              <View style={styles.btnRow}>
                {['users', 'doubts', 'classes', 'progress'].map((type) => (
                  <SmallBtn
                    key={type}
                    label={`${type.toUpperCase()} CSV`}
                    onPress={() => Linking.openURL(`${getApiBaseUrl().replace('/api/v1', '')}/admin-portal/reports/${type}/csv/`).catch(() => {})}
                  />
                ))}
              </View>
            </View>
          </>
        )}

        {/* 12. PROFILE & SETTINGS */}
        {activeTab === 'profile' && (
          <>
            <Text style={styles.heading}>Admin Profile</Text>
            <View style={styles.card}>
              <Text style={styles.inputLabel}>Full Name</Text>
              <TextInput style={styles.input} value={profName} onChangeText={setProfName} />
              <Text style={styles.inputLabel}>Email</Text>
              <TextInput style={styles.input} value={profEmail} autoCapitalize="none" onChangeText={setProfEmail} />
              <Text style={styles.inputLabel}>Phone</Text>
              <TextInput style={styles.input} value={profPhone} onChangeText={setProfPhone} />
              <Text style={styles.inputLabel}>New Password (optional)</Text>
              <TextInput style={styles.input} value={profPassword} secureTextEntry onChangeText={setProfPassword} placeholder="Leave blank to keep current" />
              <View style={{ marginTop: 12 }}>
                <PrimaryButton label="Save Profile" color={COLORS.teal} loading={saving} onPress={handleSaveProfile} />
              </View>
            </View>

            <Text style={styles.heading}>Platform Settings</Text>
            {settings.map((st) => (
              <View key={st.id} style={styles.card}>
                <Text style={styles.cardTitle}>{st.key}</Text>
                <Text style={styles.cardMeta}>{st.description}</Text>
                <View style={styles.btnRow}>
                  <Text style={styles.settingVal}>{st.value}</Text>
                  <SmallBtn label="Edit" onPress={() => openModal(`Edit Setting: ${st.key}`, [
                    { key: 'value', label: 'Value' },
                  ], { value: st.value }, (vals) => updateSettingValue(st.id, vals.value))} />
                </View>
              </View>
            ))}

            <View style={{ marginTop: 14 }}>
              <PrimaryButton label="Logout from Admin Account" color="#C63636" onPress={onLogout} />
            </View>
          </>
        )}
      </ScrollView>

      <AdminFormModal
        visible={Boolean(modalConfig)}
        title={modalConfig?.title || ''}
        fields={modalConfig?.fields || []}
        values={formValues}
        loading={saving}
        onChange={(key, val) => setFormValues((prev) => ({ ...prev, [key]: val }))}
        onSubmit={handleModalSubmit}
        onClose={() => setModalConfig(null)}
      />
    </View>
  );
}

/** Compact action button used inside management list cards. */
function SmallBtn({ label, onPress, danger = false, active = false }) {
  return (
    <TouchableOpacity
      style={[
        styles.smallBtn,
        active && styles.smallBtnActive,
        danger && styles.smallBtnDanger,
      ]}
      onPress={onPress}
    >
      <Text style={[styles.smallBtnText, active && { color: COLORS.darkInk }, danger && { color: COLORS.danger }]}>
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: COLORS.background },
  tabBar: { maxHeight: 52, backgroundColor: 'rgba(6, 19, 24, 0.94)', borderBottomWidth: 1, borderBottomColor: COLORS.border },
  tabBarContent: { alignItems: 'center', paddingHorizontal: SPACING.sm, gap: 6 },
  tabChip: { paddingHorizontal: 13, paddingVertical: 7, borderRadius: RADIUS.pill, backgroundColor: COLORS.inputBg, borderWidth: 1, borderColor: COLORS.border },
  tabChipActive: { backgroundColor: COLORS.teal, borderColor: COLORS.teal },
  tabText: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft },
  tabTextActive: { color: COLORS.darkInk, fontWeight: '800' },
  content: { padding: SPACING.md, paddingBottom: 44 },
  heading: { fontSize: 20, fontWeight: '800', color: COLORS.text, marginBottom: 4 },
  subtext: { fontSize: 13, color: COLORS.muted, marginBottom: SPACING.md },
  rowHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: SPACING.sm, gap: 8, flexWrap: 'wrap' },
  statsRow: { flexDirection: 'row', gap: SPACING.sm, marginBottom: SPACING.sm },
  errorBox: { backgroundColor: COLORS.dangerBg, borderWidth: 1, borderColor: COLORS.dangerBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  errorText: { color: COLORS.danger, fontSize: 13, fontWeight: '600' },
  noticeBox: { backgroundColor: COLORS.successBg, borderWidth: 1, borderColor: COLORS.successBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  noticeText: { color: COLORS.success, fontSize: 13, fontWeight: '600' },
  card: { backgroundColor: COLORS.surface, borderRadius: RADIUS.md, borderWidth: 1, borderColor: COLORS.border, padding: SPACING.md, marginBottom: SPACING.sm },
  cardTitle: { fontSize: 15, fontWeight: '700', color: COLORS.text },
  cardMeta: { fontSize: 12, color: COLORS.muted, marginTop: 3 },
  btnRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 10, alignItems: 'center' },
  smallBtn: { borderWidth: 1, borderColor: COLORS.borderGlow, borderRadius: RADIUS.pill, paddingHorizontal: 11, paddingVertical: 5, backgroundColor: COLORS.inputBg },
  smallBtnActive: { backgroundColor: COLORS.teal, borderColor: COLORS.teal },
  smallBtnDanger: { borderColor: COLORS.dangerBorder, backgroundColor: COLORS.dangerBg },
  smallBtnText: { fontSize: 11, fontWeight: '700', color: COLORS.teal },
  subRow: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 5, borderTopWidth: 1, borderTopColor: COLORS.border, marginTop: 6 },
  subRowText: { fontSize: 12, color: COLORS.textSoft, flex: 1 },
  dangerLink: { fontSize: 11, color: COLORS.danger, fontWeight: '700' },
  searchInput: { borderWidth: 1, borderColor: COLORS.border, borderRadius: RADIUS.pill, backgroundColor: COLORS.inputBg, color: COLORS.text, paddingHorizontal: 14, paddingVertical: 9, marginBottom: SPACING.sm, fontSize: 13 },
  progressTrack: { height: 8, backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: RADIUS.pill, overflow: 'hidden', marginTop: 8 },
  progressFill: { height: '100%', backgroundColor: COLORS.teal, borderRadius: RADIUS.pill },
  inputLabel: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft, marginTop: 8, marginBottom: 4 },
  input: { borderWidth: 1, borderColor: COLORS.border, borderRadius: RADIUS.sm, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14, color: COLORS.text, backgroundColor: COLORS.inputBg },
  settingVal: { fontSize: 12, fontWeight: '700', color: COLORS.teal, marginRight: 6 },
});
