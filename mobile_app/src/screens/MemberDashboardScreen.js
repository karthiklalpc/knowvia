/**
 * Full 7-tab Knowvia Student Portal (Dark Teal + Neon Turquoise Glassmorphism).
 * Covers: Overview | AI Tutor (Malayalam/English) | Subjects & Chapters |
 * Practice Quizzes | Recorded Classes | Learning History | Profile & Remarks
 */
import React, { useCallback, useEffect, useState } from 'react';
import {
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import Header from '../components/Header';
import PrimaryButton from '../components/PrimaryButton';
import StatCard from '../components/StatCard';
import { COLORS, RADIUS, SPACING } from '../constants/theme';
import {
  askStudentQuestion,
  fetchStudentDashboard,
  logStudentVideoWatch,
  submitStudentQuiz,
  toggleStudentSubject,
  updateStudentChapterProgress,
  updateStudentProfile,
} from '../services/apiService';

const TABS = [
  { key: 'overview', label: 'Overview' },
  { key: 'tutor', label: 'AI Tutor' },
  { key: 'chapters', label: 'Chapters' },
  { key: 'quizzes', label: 'Quizzes' },
  { key: 'classes', label: 'Classes' },
  { key: 'history', label: 'History' },
  { key: 'profile', label: 'Profile' },
];

/**
 * Render the interactive Student Portal connected live to PostgreSQL Student Module tables.
 */
export default function MemberDashboardScreen({ user, onHome, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [data, setData] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);

  // AI Tutor form state
  const [questionText, setQuestionText] = useState('');
  const [questionType, setQuestionType] = useState('text');
  const [language, setLanguage] = useState('malayalam');
  const [selectedChapterId, setSelectedChapterId] = useState(null);

  // Quiz answer selections: { [quizId]: { [questionId]: 'A'|'B'|'C'|'D' } }
  const [quizAnswers, setQuizAnswers] = useState({});
  const [latestQuizResult, setLatestQuizResult] = useState(null);

  // Student Profile state
  const [fullName, setFullName] = useState(user.full_name || user.username || '');
  const [schoolName, setSchoolName] = useState('');
  const [dob, setDob] = useState('');
  const [gender, setGender] = useState('');
  const [prefLang, setPrefLang] = useState('malayalam');

  /** Load full Student Module dashboard data from /api/v1/student/dashboard/. */
  const loadPortal = useCallback(async () => {
    setError('');
    try {
      const payload = await fetchStudentDashboard();
      setData(payload);
      const sp = payload.student_profile;
      if (sp) {
        setFullName(sp.full_name || '');
        setSchoolName(sp.school_name || '');
        setDob(sp.date_of_birth || '');
        setGender(sp.gender || '');
        setPrefLang(sp.preferred_language || 'malayalam');
        setLanguage(sp.preferred_language || 'malayalam');
      }
      if (payload.chapters?.length && !selectedChapterId) {
        setSelectedChapterId(payload.chapters[0].id);
      }
    } catch (err) {
      setError(err.message || 'Unable to load Student Portal.');
    }
  }, [selectedChapterId]);

  /** Initial load on screen mount. */
  useEffect(() => {
    loadPortal();
  }, [loadPortal]);

  /** Pull-to-refresh handler. */
  async function handleRefresh() {
    setRefreshing(true);
    await loadPortal();
    setRefreshing(false);
  }

  /** Run a student action with clear status feedback and reload. */
  async function runAction(fn, okMsg) {
    setError('');
    setNotice('');
    setSaving(true);
    try {
      const result = await fn();
      if (okMsg) setNotice(okMsg);
      await loadPortal();
      return result;
    } catch (err) {
      setError(err.message || 'Action failed.');
      return null;
    } finally {
      setSaving(false);
    }
  }

  /** Submit a doubt to the AI Tutor and receive an instant Malayalam/English response. */
  async function handleAskTutor() {
    if (!questionText.trim()) {
      setError('Please enter your question first.');
      return;
    }
    const res = await runAction(
      () => askStudentQuestion({
        question_text: questionText.trim(),
        question_type: questionType,
        language,
        chapter: selectedChapterId,
      }),
      'AI Tutor answered your question!'
    );
    if (res) setQuestionText('');
  }

  /** Select an MCQ answer option for a given quiz and question. */
  function selectOption(quizId, questionId, option) {
    setQuizAnswers((prev) => ({
      ...prev,
      [quizId]: { ...(prev[quizId] || {}), [String(questionId)]: option },
    }));
  }

  /** Submit a practice quiz attempt and show instant graded review. */
  async function handleSubmitQuiz(quiz) {
    const chosen = quizAnswers[quiz.quiz_id] || {};
    const result = await runAction(
      () => submitStudentQuiz(quiz.quiz_id, chosen, 60),
      'Quiz graded and saved!'
    );
    if (result) {
      setLatestQuizResult(result);
    }
  }

  /** Save updates to the student's STUDENT PROFILE record. */
  async function handleSaveProfile() {
    await runAction(
      () => updateStudentProfile({
        full_name: fullName.trim(),
        school_name: schoolName.trim(),
        date_of_birth: dob.trim() || null,
        gender: gender || '',
        preferred_language: prefLang,
      }),
      'Student profile updated!'
    );
  }

  const summary = data?.study_summary || {
    study_minutes: 0, streak_days: 0, quizzes_taken: 0,
    avg_quiz_score: 0, completed_chapters: 0, questions_asked: 0,
  };
  const allSubjects = data?.all_subjects || [];
  const selectedSubjIds = data?.selected_subject_ids || [];
  const chapters = data?.chapters || [];
  const questions = data?.questions || [];
  const quizzes = data?.quizzes || [];
  const attempts = data?.quiz_attempts || [];
  const videos = data?.published_classes || [];
  const history = data?.learning_history || [];
  const remarks = data?.teacher_remarks || [];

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

        {/* 1. OVERVIEW */}
        {activeTab === 'overview' && (
          <>
            <Text style={styles.welcome}>Welcome, {fullName}</Text>
            <Text style={styles.subtext}>
              {schoolName || 'Knowvia Student'} &bull; {prefLang === 'malayalam' ? 'Malayalam' : 'English'}
            </Text>
            <View style={styles.statsRow}>
              <StatCard label="Streak" value={`${summary.streak_days}d`} meta={`${summary.study_minutes} min`} accent={COLORS.teal} />
              <StatCard label="Completed" value={summary.completed_chapters} meta={`of ${chapters.length} ch`} accent={COLORS.emerald} />
            </View>
            <View style={styles.statsRow}>
              <StatCard label="Avg Quiz" value={`${summary.avg_quiz_score}%`} meta={`${summary.quizzes_taken} taken`} accent={COLORS.plum} />
              <StatCard label="AI Doubts" value={summary.questions_asked} meta={`${remarks.length} remarks`} accent={COLORS.blue} />
            </View>
            <View style={styles.card}>
              <Text style={styles.sectionTitle}>Quick Jump</Text>
              <View style={styles.chipRow}>
                <SmallChip label="Ask AI Tutor" active onPress={() => setActiveTab('tutor')} />
                <SmallChip label="Take Quiz" onPress={() => setActiveTab('quizzes')} />
                <SmallChip label="Track Chapters" onPress={() => setActiveTab('chapters')} />
                <SmallChip label="Watch Classes" onPress={() => setActiveTab('classes')} />
              </View>
            </View>
          </>
        )}

        {/* 2. AI TUTOR */}
        {activeTab === 'tutor' && (
          <>
            <View style={styles.card}>
              <Text style={styles.sectionTitle}>Ask Knowvia AI Tutor</Text>
              <Text style={styles.label}>Language</Text>
              <View style={styles.chipRow}>
                <SmallChip label="Malayalam" active={language === 'malayalam'} onPress={() => setLanguage('malayalam')} />
                <SmallChip label="English" active={language === 'english'} onPress={() => setLanguage('english')} />
              </View>
              <Text style={styles.label}>Question Type</Text>
              <View style={styles.chipRow}>
                {['text', 'voice', 'image'].map((qt) => (
                  <SmallChip key={qt} label={qt.toUpperCase()} active={questionType === qt} onPress={() => setQuestionType(qt)} />
                ))}
              </View>
              <Text style={styles.label}>Chapter</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
                {chapters.map((ch) => (
                  <SmallChip key={ch.id} label={`Ch.${ch.number}`} active={selectedChapterId === ch.id} onPress={() => setSelectedChapterId(ch.id)} />
                ))}
              </ScrollView>
              <TextInput
                style={styles.textArea}
                placeholder="Ask your question (Malayalam or English)..."
                placeholderTextColor={COLORS.placeholder}
                multiline
                value={questionText}
                onChangeText={setQuestionText}
              />
              <PrimaryButton label="Ask AI Tutor" color={COLORS.teal} loading={saving} onPress={handleAskTutor} />
            </View>

            <Text style={styles.sectionTitle}>Recent Questions &amp; AI Responses</Text>
            {questions.map((q) => (
              <View key={q.question_id} style={styles.card}>
                <Text style={styles.rowTitle}>{q.question_text}</Text>
                <Text style={styles.rowMeta}>{q.question_type.toUpperCase()} &bull; {q.language}</Text>
                {(q.ai_responses || []).map((r) => (
                  <View key={r.response_id} style={styles.aiReplyBox}>
                    <Text style={styles.aiReplyLabel}>{r.character_name}</Text>
                    <Text style={styles.aiReplyText}>{r.answer_text}</Text>
                  </View>
                ))}
              </View>
            ))}
          </>
        )}

        {/* 3. SUBJECTS & CHAPTERS */}
        {activeTab === 'chapters' && (
          <>
            <View style={styles.card}>
              <Text style={styles.sectionTitle}>My Subjects</Text>
              <View style={styles.chipRow}>
                {allSubjects.map((s) => (
                  <SmallChip
                    key={s.id}
                    label={`${selectedSubjIds.includes(s.id) ? '✓ ' : ''}${s.name}`}
                    active={selectedSubjIds.includes(s.id)}
                    onPress={() => runAction(() => toggleStudentSubject(s.id), `Updated ${s.name}.`)}
                  />
                ))}
              </View>
            </View>
            <Text style={styles.sectionTitle}>Chapter Progress</Text>
            {chapters.map((ch) => {
              const prog = ch.progress || { status: 'not_started', completion_percent: 0 };
              return (
                <View key={ch.id} style={styles.card}>
                  <Text style={styles.rowTitle}>Ch. {ch.number}: {ch.title}</Text>
                  <Text style={styles.rowMeta}>{prog.completion_percent}% &bull; {prog.status_label || prog.status}</Text>
                  <View style={styles.progressTrack}>
                    <View style={[styles.progressFill, { width: `${prog.completion_percent}%` }]} />
                  </View>
                  <View style={[styles.chipRow, { marginTop: 10 }]}>
                    <SmallChip label="In Progress" active={prog.status === 'in_progress'} onPress={() => runAction(() => updateStudentChapterProgress({ chapter_id: ch.id, status: 'in_progress', completion_percent: 50 }), 'Marked In Progress.')} />
                    <SmallChip label="Completed" active={prog.status === 'completed'} onPress={() => runAction(() => updateStudentChapterProgress({ chapter_id: ch.id, status: 'completed', completion_percent: 100 }), 'Chapter Completed!')} />
                  </View>
                </View>
              );
            })}
          </>
        )}

        {/* 4. QUIZZES */}
        {activeTab === 'quizzes' && (
          <>
            {latestQuizResult ? (
              <View style={styles.noticeBox}>
                <Text style={styles.noticeText}>
                  Latest Score: {latestQuizResult.score}/{latestQuizResult.total_marks} ({latestQuizResult.percentage}%)
                </Text>
              </View>
            ) : null}

            {quizzes.map((quiz) => (
              <View key={quiz.quiz_id} style={styles.card}>
                <Text style={styles.sectionTitle}>{quiz.title}</Text>
                <Text style={styles.rowMeta}>Ch. {quiz.chapter_number} &bull; {quiz.total_marks} marks</Text>
                {(quiz.questions || []).map((q, idx) => (
                  <View key={q.question_id} style={styles.quizQBlock}>
                    <Text style={styles.rowTitle}>Q{idx + 1}. {q.question_text}</Text>
                    <View style={styles.chipRow}>
                      {[['A', q.option_a], ['B', q.option_b], ['C', q.option_c], ['D', q.option_d]].map(([opt, text]) => (
                        <SmallChip
                          key={opt}
                          label={`${opt}) ${text}`}
                          active={quizAnswers[quiz.quiz_id]?.[String(q.question_id)] === opt}
                          onPress={() => selectOption(quiz.quiz_id, q.question_id, opt)}
                        />
                      ))}
                    </View>
                  </View>
                ))}
                <PrimaryButton label="Submit Quiz" color={COLORS.blue} loading={saving} onPress={() => handleSubmitQuiz(quiz)} />
              </View>
            ))}

            <Text style={styles.sectionTitle}>Attempt History</Text>
            {attempts.map((a) => (
              <View key={a.attempt_id} style={styles.card}>
                <Text style={styles.rowTitle}>{a.quiz_title}: {a.score}/{a.total_marks} ({a.percentage}%)</Text>
                {(a.answers || []).map((ans) => (
                  <Text key={ans.answer_id} style={styles.rowMeta}>
                    {ans.is_correct ? '✓' : '✗'} You: {ans.selected_option} | Correct: {ans.correct_option} — {ans.explanation}
                  </Text>
                ))}
              </View>
            ))}
          </>
        )}

        {/* 5. RECORDED CLASSES */}
        {activeTab === 'classes' && (
          <>
            <Text style={styles.sectionTitle}>Published Recorded Classes</Text>
            {videos.map((v) => (
              <View key={v.id} style={styles.card}>
                <Text style={styles.rowTitle}>{v.title}</Text>
                <Text style={styles.rowMeta}>{v.chapter_title} &bull; {v.duration_minutes} min &bull; {v.checkpoint_count} checkpoints</Text>
                <View style={{ marginTop: 10 }}>
                  <SmallChip label="Mark Watched" active onPress={() => runAction(() => logStudentVideoWatch(v.id, v.duration_minutes * 60), 'Logged in Learning History!')} />
                </View>
              </View>
            ))}
          </>
        )}

        {/* 6. LEARNING HISTORY */}
        {activeTab === 'history' && (
          <>
            <Text style={styles.sectionTitle}>Learning History ({history.length})</Text>
            {history.map((h) => (
              <View key={h.history_id} style={styles.card}>
                <Text style={styles.rowTitle}>{h.activity_label}</Text>
                <Text style={styles.rowMeta}>{h.activity_detail} ({h.duration_sec}s)</Text>
              </View>
            ))}
          </>
        )}

        {/* 7. PROFILE & REMARKS */}
        {activeTab === 'profile' && (
          <>
            <View style={styles.card}>
              <Text style={styles.sectionTitle}>Student Profile</Text>
              <Text style={styles.label}>Full Name</Text>
              <TextInput style={styles.input} value={fullName} onChangeText={setFullName} />
              <Text style={styles.label}>School Name</Text>
              <TextInput style={styles.input} value={schoolName} onChangeText={setSchoolName} />
              <Text style={styles.label}>Date of Birth (YYYY-MM-DD)</Text>
              <TextInput style={styles.input} value={dob} placeholder="2010-05-15" placeholderTextColor={COLORS.placeholder} onChangeText={setDob} />
              <Text style={styles.label}>Gender</Text>
              <View style={styles.chipRow}>
                {['male', 'female', 'other'].map((g) => (
                  <SmallChip key={g} label={g.toUpperCase()} active={gender === g} onPress={() => setGender(g)} />
                ))}
              </View>
              <Text style={styles.label}>Preferred Language</Text>
              <View style={styles.chipRow}>
                <SmallChip label="Malayalam" active={prefLang === 'malayalam'} onPress={() => setPrefLang('malayalam')} />
                <SmallChip label="English" active={prefLang === 'english'} onPress={() => setPrefLang('english')} />
              </View>
              <View style={{ marginTop: 12 }}>
                <PrimaryButton label="Save Student Profile" color={COLORS.teal} loading={saving} onPress={handleSaveProfile} />
              </View>
            </View>

            <View style={styles.card}>
              <Text style={styles.sectionTitle}>Teacher Remarks ({remarks.length})</Text>
              {remarks.length > 0 ? remarks.map((r) => (
                <View key={r.remark_id} style={styles.listRow}>
                  <Text style={styles.rowTitle}>{r.teacher_name}</Text>
                  <Text style={styles.rowMeta}>{r.remark_text}</Text>
                </View>
              )) : <Text style={styles.rowMeta}>No teacher remarks yet.</Text>}
            </View>
          </>
        )}

        <View style={{ marginTop: 14 }}>
          <PrimaryButton label="Logout from Knowvia" color="#C63636" onPress={onLogout} />
        </View>
      </ScrollView>
    </View>
  );
}

/** Compact selectable pill chip styled for dark glassmorphism. */
function SmallChip({ label, active = false, onPress }) {
  return (
    <TouchableOpacity style={[styles.chip, active && styles.chipActive]} onPress={onPress}>
      <Text style={[styles.chipText, active && styles.chipTextActive]}>{label}</Text>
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
  welcome: { fontSize: 22, fontWeight: '800', color: COLORS.text },
  subtext: { fontSize: 13, color: COLORS.muted, marginBottom: SPACING.md },
  statsRow: { flexDirection: 'row', gap: SPACING.sm, marginBottom: SPACING.sm },
  errorBox: { backgroundColor: COLORS.dangerBg, borderWidth: 1, borderColor: COLORS.dangerBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  errorText: { color: COLORS.danger, fontSize: 13, fontWeight: '600' },
  noticeBox: { backgroundColor: COLORS.successBg, borderWidth: 1, borderColor: COLORS.successBorder, borderRadius: RADIUS.sm, padding: 10, marginBottom: SPACING.sm },
  noticeText: { color: COLORS.success, fontSize: 13, fontWeight: '600' },
  card: { backgroundColor: COLORS.surface, borderRadius: RADIUS.md, borderWidth: 1, borderColor: COLORS.border, padding: SPACING.md, marginBottom: SPACING.sm },
  sectionTitle: { fontSize: 16, fontWeight: '800', color: COLORS.teal, marginBottom: 8 },
  label: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft, marginTop: 8, marginBottom: 4 },
  input: { borderWidth: 1, borderColor: COLORS.border, borderRadius: RADIUS.sm, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14, color: COLORS.text, backgroundColor: COLORS.inputBg },
  textArea: { borderWidth: 1, borderColor: COLORS.border, borderRadius: RADIUS.sm, padding: 12, minHeight: 74, textAlignVertical: 'top', fontSize: 14, color: COLORS.text, backgroundColor: COLORS.inputBg, marginVertical: SPACING.sm },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 4 },
  chip: { borderWidth: 1, borderColor: COLORS.borderGlow, borderRadius: RADIUS.pill, paddingHorizontal: 11, paddingVertical: 6, backgroundColor: COLORS.inputBg },
  chipActive: { backgroundColor: COLORS.teal, borderColor: COLORS.teal },
  chipText: { fontSize: 11, fontWeight: '700', color: COLORS.textSoft },
  chipTextActive: { color: COLORS.darkInk, fontWeight: '800' },
  rowTitle: { fontSize: 14, fontWeight: '700', color: COLORS.text },
  rowMeta: { fontSize: 12, color: COLORS.muted, marginTop: 3 },
  aiReplyBox: { marginTop: 8, backgroundColor: COLORS.inputBg, borderLeftWidth: 3, borderLeftColor: COLORS.teal, borderRadius: RADIUS.sm, padding: 10 },
  aiReplyLabel: { fontSize: 11, fontWeight: '800', color: COLORS.teal, marginBottom: 4 },
  aiReplyText: { fontSize: 13, color: COLORS.textSoft, lineHeight: 19 },
  quizQBlock: { marginVertical: 8, paddingTop: 8, borderTopWidth: 1, borderTopColor: COLORS.border },
  progressTrack: { height: 8, backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: RADIUS.pill, overflow: 'hidden', marginTop: 8 },
  progressFill: { height: '100%', backgroundColor: COLORS.teal, borderRadius: RADIUS.pill },
  listRow: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: COLORS.border },
});
