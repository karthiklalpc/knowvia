/**
 * Dedicated Knowvia Teacher Dashboard (Dark Teal + Neon Turquoise Glassmorphism).
 * Covers Teacher Profile, Class & Subject Assignments, Student Remarks,
 * Video Uploads, and Student Progress/Doubts Activity.
 */
import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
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
import { COLORS, RADIUS, SPACING } from '../constants/theme';
import {
  createStudentRemark,
  deleteStudentRemark,
  fetchTeacherDashboard,
  updateStudentRemark,
  updateTeacherProfile,
  uploadTeacherVideo,
} from '../services/apiService';

const TABS = [
  { key: 'overview', label: 'Overview' },
  { key: 'profile', label: 'Profile' },
  { key: 'assignments', label: 'Assignments' },
  { key: 'remarks', label: 'Remarks' },
  { key: 'videos', label: 'Videos' },
  { key: 'students', label: 'Students' },
];

/**
 * Render the Teacher Workspace connected live to PostgreSQL Teacher Module tables.
 */
export default function TeacherDashboardScreen({ user, onHome, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [data, setData] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);

  // Teacher Profile form state
  const [fullName, setFullName] = useState(user.full_name || user.username || '');
  const [mobile, setMobile] = useState('');
  const [qualification, setQualification] = useState('');
  const [specialization, setSpecialization] = useState('');
  const [experienceYears, setExperienceYears] = useState('0');
  const [profilePhoto, setProfilePhoto] = useState('');

  // Reusable modal for Remarks and Video Uploads
  const [modalConfig, setModalConfig] = useState(null);
  const [formValues, setFormValues] = useState({});

  /** Fetch Teacher dashboard payload from /api/v1/auth/teacher/dashboard/. */
  const loadData = useCallback(async () => {
    setError('');
    try {
      const payload = await fetchTeacherDashboard();
      setData(payload);
      const tp = payload.teacher_profile;
      if (tp) {
        setFullName(tp.full_name || '');
        setMobile(tp.mobile || '');
        setQualification(tp.qualification || '');
        setSpecialization(tp.specialization || '');
        setExperienceYears(String(tp.experience_years ?? 0));
        setProfilePhoto(tp.profile_photo || '');
      }
    } catch (err) {
      setError(err.message || 'Unable to load Teacher Dashboard.');
    }
  }, []);

  /** Load on initial mount. */
  useEffect(() => {
    loadData();
  }, [loadData]);

  /** Pull-to-refresh handler. */
  async function handleRefresh() {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  }

  /** Save TeacherProfile fields directly to PostgreSQL. */
  async function handleSaveProfile() {
    setSaving(true);
    setError('');
    setNotice('');
    try {
      await updateTeacherProfile({
        full_name: fullName.trim(),
        mobile: mobile.trim(),
        qualification: qualification.trim(),
        specialization: specialization.trim(),
        experience_years: Number(experienceYears || 0),
        profile_photo: profilePhoto.trim(),
      });
      setNotice('Teacher profile saved.');
      await loadData();
    } catch (err) {
      setError(err.message || 'Could not update profile.');
    } finally {
      setSaving(false);
    }
  }

  /** Run a mutation with feedback banner and refresh. */
  async function runAction(fn, okText) {
    setError('');
    setNotice('');
    try {
      await fn();
      setNotice(okText);
      await loadData();
    } catch (err) {
      setError(err.message || 'Action failed.');
    }
  }

  /** Open the reusable modal form. */
  function openModal(title, fields, initial, onSubmitFn) {
    setFormValues(initial || {});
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
      await loadData();
    } catch (err) {
      Alert.alert('Save Failed', err.message || 'Please check your input.');
    } finally {
      setSaving(false);
    }
  }

  const kpis = data?.kpis || {
    assigned_classes: 0, assigned_subjects: 0, videos_uploaded: 0,
    published_videos: 0, remarks_written: 0, total_students: 0,
  };
  const assignments = data?.assignments || [];
  const remarks = data?.remarks || [];
  const videos = data?.videos || [];
  const students = data?.students || [];
  const progressRecords = data?.progress_records || [];
  const doubts = data?.recent_doubts || [];
  const chapters = data?.chapters || [];
  const institutes = data?.institutes || [];

  const studentOpts = students.map((s) => ({ value: s.id, label: s.full_name || s.username }));
  const chapterOpts = chapters.map((c) => ({ value: c.id, label: `Ch.${c.number}` }));
  const instOpts = institutes.map((i) => ({ value: i.id, label: i.name }));

  /** Open modal to write or edit a StudentRemark. */
  function openRemarkModal(existing = null) {
    openModal(
      existing ? 'Edit Student Remark' : 'Write Student Remark',
      [
        { key: 'student', label: 'Student', options: studentOpts },
        { key: 'remark_text', label: 'Remark / Feedback', placeholder: 'Enter feedback about the student' },
      ],
      existing
        ? { student: existing.student, remark_text: existing.remark_text }
        : { student: students[0]?.id, remark_text: '' },
      (vals) => existing
        ? updateStudentRemark(existing.remark_id, vals)
        : createStudentRemark(vals)
    );
  }

  /** Open modal to upload a new recorded video lesson for admin review. */
  function openVideoModal() {
    openModal(
      'Upload Video Lesson',
      [
        { key: 'title', label: 'Lesson Title', placeholder: 'e.g. Series & Parallel Circuits' },
        { key: 'chapter', label: 'Chapter', options: chapterOpts },
        { key: 'institute', label: 'Institute', options: instOpts },
        { key: 'video_url', label: 'Video URL', placeholder: 'https://...', noCap: true },
        { key: 'duration_minutes', label: 'Duration (min)', numeric: true },
        { key: 'checkpoint_count', label: 'Checkpoints', numeric: true },
        { key: 'description', label: 'Description', placeholder: 'Short lesson summary' },
      ],
      { chapter: chapters[0]?.id, institute: institutes[0]?.id, duration_minutes: '25', checkpoint_count: '2' },
      (vals) => uploadTeacherVideo({
        ...vals,
        duration_minutes: Number(vals.duration_minutes || 25),
        checkpoint_count: Number(vals.checkpoint_count || 0),
      })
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

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.tabBar} contentContainerStyle={styles.tabBarContent}>
        {TABS.map((t) => (
          <TouchableOpacity
            key={t.key}
            style={[styles.tabChip, activeTab === t.key && styles.tabChipActive]}
            onPress={() => { setActiveTab(t.key); setError(''); setNotice(''); }}
          >
            <Text style={[styles.tabText, activeTab === t.key && styles.tabTextActive]}>{t.label}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      <ScrollView
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />}
      >
        {error ? <View style={styles.errorBox}><Text style={styles.errorText}>{error}</Text></View> : null}
        {notice ? <View style={styles.noticeBox}><Text style={styles.noticeText}>{notice}</Text></View> : null}

        {activeTab === 'overview' && (
          <>
            <Text style={styles.heading}>Teacher Dashboard</Text>
            <Text style={styles.subtext}>
              {fullName} &bull; {qualification || 'Knowvia Educator'}
            </Text>
            <View style={styles.statsRow}>
              <StatCard label="Classes" value={kpis.assigned_classes} meta={`${kpis.assigned_subjects} subjects`} accent={COLORS.teal} />
              <StatCard label="Videos" value={kpis.videos_uploaded} meta={`${kpis.published_videos} published`} accent={COLORS.emerald} />
            </View>
            <View style={styles.statsRow}>
              <StatCard label="Remarks" value={kpis.remarks_written} accent={COLORS.plum} />
              <StatCard label="Students" value={kpis.total_students} accent={COLORS.blue} />
            </View>
          </>
        )}

        {activeTab === 'profile' && (
          <View style={styles.card}>
            <Text style={styles.heading}>Teacher Profile</Text>
            <Text style={styles.inputLabel}>Full Name</Text>
            <TextInput style={styles.input} value={fullName} onChangeText={setFullName} />
            <Text style={styles.inputLabel}>Mobile (max 15)</Text>
            <TextInput style={styles.input} value={mobile} maxLength={15} keyboardType="phone-pad" onChangeText={setMobile} />
            <Text style={styles.inputLabel}>Qualification</Text>
            <TextInput style={styles.input} value={qualification} placeholder="e.g. M.Sc. Physics, B.Ed." placeholderTextColor={COLORS.placeholder} onChangeText={setQualification} />
            <Text style={styles.inputLabel}>Specialization</Text>
            <TextInput style={styles.input} value={specialization} placeholder="e.g. CBSE Class 10 Science" placeholderTextColor={COLORS.placeholder} onChangeText={setSpecialization} />
            <Text style={styles.inputLabel}>Experience (years)</Text>
            <TextInput style={styles.input} value={experienceYears} keyboardType="numeric" onChangeText={setExperienceYears} />
            <Text style={styles.inputLabel}>Profile Photo Path / URL</Text>
            <TextInput style={styles.input} value={profilePhoto} autoCapitalize="none" onChangeText={setProfilePhoto} />
            <View style={{ marginTop: 14 }}>
              <PrimaryButton label="Save Teacher Profile" color={COLORS.teal} loading={saving} onPress={handleSaveProfile} />
            </View>
          </View>
        )}

        {activeTab === 'assignments' && (
          <>
            <Text style={styles.heading}>Class &amp; Subject Assignments</Text>
            {assignments.map((a) => (
              <View key={a.assignment_id} style={styles.card}>
                <Text style={styles.cardTitle}>{a.class_name}</Text>
                <Text style={styles.cardMeta}>{a.grade_level} {a.section} &bull; Subject: {a.subject_name}</Text>
              </View>
            ))}
            {assignments.length === 0 ? <Text style={styles.subtext}>No class assignments yet.</Text> : null}
          </>
        )}

        {activeTab === 'remarks' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>Student Remarks ({remarks.length})</Text>
              <PrimaryButton label="+ Remark" color={COLORS.teal} onPress={() => openRemarkModal()} />
            </View>
            {remarks.map((r) => (
              <View key={r.remark_id} style={styles.card}>
                <Text style={styles.cardTitle}>{r.student_name}</Text>
                <Text style={styles.cardText}>{r.remark_text}</Text>
                <View style={styles.btnRow}>
                  <SmallBtn label="Edit" onPress={() => openRemarkModal(r)} />
                  <SmallBtn label="Delete" danger onPress={() => runAction(() => deleteStudentRemark(r.remark_id), 'Remark deleted.')} />
                </View>
              </View>
            ))}
          </>
        )}

        {activeTab === 'videos' && (
          <>
            <View style={styles.rowHeader}>
              <Text style={styles.heading}>My Videos ({videos.length})</Text>
              <PrimaryButton label="+ Upload" color={COLORS.teal} onPress={openVideoModal} />
            </View>
            {videos.map((v) => (
              <View key={v.id} style={styles.card}>
                <Text style={styles.cardTitle}>{v.title}</Text>
                <Text style={styles.cardMeta}>{v.chapter_title} &bull; {v.duration_minutes} min &bull; {v.status_label}</Text>
              </View>
            ))}
          </>
        )}

        {activeTab === 'students' && (
          <>
            <Text style={styles.heading}>Student Progress</Text>
            {progressRecords.map((p) => (
              <View key={p.id} style={styles.card}>
                <Text style={styles.cardTitle}>{p.student_name} &bull; Ch. {p.chapter_number}</Text>
                <Text style={styles.cardMeta}>Completion: {p.completion_percent}% &bull; Quiz: {p.quiz_score}%</Text>
                <View style={styles.progressTrack}>
                  <View style={[styles.progressFill, { width: `${p.completion_percent}%` }]} />
                </View>
              </View>
            ))}
            <Text style={[styles.heading, { marginTop: 12 }]}>Recent Doubts</Text>
            {doubts.map((d) => (
              <View key={d.id} style={styles.card}>
                <Text style={styles.cardTitle}>{d.student_name}</Text>
                <Text style={styles.cardText}>{d.question_text}</Text>
                <Text style={styles.cardMeta}>{d.input_mode_label} &bull; {d.level_label}</Text>
              </View>
            ))}
          </>
        )}

        <View style={{ marginTop: 14 }}>
          <PrimaryButton label="Logout from Teacher Account" color="#C63636" onPress={onLogout} />
        </View>
      </ScrollView>

      <AdminFormModal
        visible={Boolean(modalConfig)}
        title={modalConfig?.title || ''}
        fields={modalConfig?.fields || []}
        values={formValues}
        loading={saving}
        onChange={(k, v) => setFormValues((prev) => ({ ...prev, [k]: v }))}
        onSubmit={handleModalSubmit}
        onClose={() => setModalConfig(null)}
      />
    </View>
  );
}

/** Compact action button styled for dark glass Teacher cards. */
function SmallBtn({ label, onPress, danger = false }) {
  return (
    <TouchableOpacity style={[styles.smallBtn, danger && styles.smallBtnDanger]} onPress={onPress}>
      <Text style={[styles.smallBtnText, danger && { color: COLORS.danger }]}>{label}</Text>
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
  rowHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: SPACING.sm, gap: 8 },
  statsRow: { flexDirection: 'row', gap: SPACING.sm, marginBottom: SPACING.sm },
  errorBox: { backgroundColor: COLORS.dangerBg, borderWidth: 1, borderColor: COLORS.dangerBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  errorText: { color: COLORS.danger, fontSize: 13, fontWeight: '600' },
  noticeBox: { backgroundColor: COLORS.successBg, borderWidth: 1, borderColor: COLORS.successBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  noticeText: { color: COLORS.success, fontSize: 13, fontWeight: '600' },
  card: { backgroundColor: COLORS.surface, borderRadius: RADIUS.md, borderWidth: 1, borderColor: COLORS.border, padding: SPACING.md, marginBottom: SPACING.sm },
  cardTitle: { fontSize: 15, fontWeight: '700', color: COLORS.text },
  cardText: { fontSize: 13, color: COLORS.textSoft, marginTop: 4, lineHeight: 19 },
  cardMeta: { fontSize: 12, color: COLORS.muted, marginTop: 3 },
  btnRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 10 },
  smallBtn: { borderWidth: 1, borderColor: COLORS.borderGlow, borderRadius: RADIUS.pill, paddingHorizontal: 11, paddingVertical: 5, backgroundColor: COLORS.inputBg },
  smallBtnDanger: { borderColor: COLORS.dangerBorder, backgroundColor: COLORS.dangerBg },
  smallBtnText: { fontSize: 11, fontWeight: '700', color: COLORS.teal },
  inputLabel: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft, marginTop: 8, marginBottom: 4 },
  input: { borderWidth: 1, borderColor: COLORS.border, borderRadius: RADIUS.sm, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14, color: COLORS.text, backgroundColor: COLORS.inputBg },
  progressTrack: { height: 8, backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: RADIUS.pill, overflow: 'hidden', marginTop: 8 },
  progressFill: { height: '100%', backgroundColor: COLORS.teal, borderRadius: RADIUS.pill },
});
