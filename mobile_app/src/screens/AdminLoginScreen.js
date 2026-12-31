/**
 * Unified Knowvia Auth Screen for EVERYONE (Students, Teachers, Parents, and Admins):
 * - Sign In tab (Username/Email + Password + Show/Hide + Forgot Password + Gmail/Google)
 * - Join Knowvia tab (Create a free Student, Teacher, or Parent account)
 */
import React, { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
  Linking,
  Modal,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import Header from '../components/Header';
import PrimaryButton from '../components/PrimaryButton';
import { COLORS, RADIUS, SPACING } from '../constants/theme';
import {
  fetchAuthConfig,
  loginAdmin,
  registerMember,
  requestPasswordReset,
} from '../services/apiService';
import { saveSession } from '../services/storageService';

const PUBLIC_ROLES = [
  { key: 'student', label: 'Student' },
  { key: 'teacher', label: 'Teacher' },
  { key: 'parent', label: 'Parent' },
];

/**
 * Render the unified Knowvia Sign-In and Create Account screen for Android and Web.
 */
export default function AdminLoginScreen({ onBack, onLoginSuccess }) {
  const [mode, setMode] = useState('login'); // 'login' | 'join'

  // Sign-In state
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  // Join / Register state
  const [fullName, setFullName] = useState('');
  const [regUsername, setRegUsername] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regRole, setRegRole] = useState('student');
  const [regPassword, setRegPassword] = useState('');
  const [regConfirm, setRegConfirm] = useState('');
  const [showRegPassword, setShowRegPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [authConfig, setAuthConfig] = useState({ google_enabled: false });

  // Forgot Password modal state
  const [forgotVisible, setForgotVisible] = useState(false);
  const [resetIdentifier, setResetIdentifier] = useState('');
  const [resetLoading, setResetLoading] = useState(false);
  const [resetFeedback, setResetFeedback] = useState('');
  const [resetError, setResetError] = useState('');
  const [resetUrl, setResetUrl] = useState(null);

  // Gmail / Google setup notice modal state
  const [googleInfoVisible, setGoogleInfoVisible] = useState(false);

  /** Check Django auth configuration on mount to see if Gmail OAuth is enabled. */
  useEffect(() => {
    fetchAuthConfig()
      .then((cfg) => setAuthConfig(cfg))
      .catch(() => {});
  }, []);

  /** Switch between Sign In and Create Account views cleanly. */
  function switchMode(nextMode) {
    setMode(nextMode);
    setError('');
  }

  /** Authenticate ANY Knowvia user (Student, Teacher, Parent, or Admin). */
  async function handleLoginSubmit() {
    if (!identifier.trim() || !password) {
      setError('Please enter both your username/email and password.');
      return;
    }

    setError('');
    setLoading(true);
    try {
      const response = await loginAdmin(identifier.trim(), password);
      saveSession(response.token, response.user);
      onLoginSuccess(response.user);
    } catch (err) {
      setError(err.message || 'Invalid username/email or password.');
    } finally {
      setLoading(false);
    }
  }

  /** Create a new Student, Teacher, or Parent account and log in immediately. */
  async function handleJoinSubmit() {
    if (!regUsername.trim() || !regEmail.trim() || !regPassword || !regConfirm) {
      setError('Please fill in username, email, password, and confirmation.');
      return;
    }
    if (regPassword !== regConfirm) {
      setError('Passwords do not match.');
      return;
    }

    setError('');
    setLoading(true);
    try {
      const response = await registerMember({
        full_name: fullName.trim(),
        username: regUsername.trim(),
        email: regEmail.trim(),
        role: regRole,
        learning_level: 'beginner',
        password: regPassword,
        confirm_password: regConfirm,
      });
      saveSession(response.token, response.user);
      onLoginSuccess(response.user);
    } catch (err) {
      setError(err.message || 'Could not create your account. Please check your details.');
    } finally {
      setLoading(false);
    }
  }

  /** Open the Forgot Password modal pre-filled with whatever email/username was typed. */
  function openForgotModal() {
    setResetIdentifier(identifier.trim());
    setResetFeedback('');
    setResetError('');
    setResetUrl(null);
    setForgotVisible(true);
  }

  /** Submit a password reset request to Django's /api/v1/auth/forgot-password/ endpoint. */
  async function handleForgotSubmit() {
    if (!resetIdentifier.trim()) {
      setResetError('Please enter your username or email address.');
      return;
    }

    setResetError('');
    setResetFeedback('');
    setResetUrl(null);
    setResetLoading(true);
    try {
      const result = await requestPasswordReset(resetIdentifier.trim());
      setResetFeedback(result.message || 'Reset instructions have been generated.');
      if (result.reset_url) {
        setResetUrl(result.reset_url);
      }
    } catch (err) {
      setResetError(err.message || 'Could not process password reset right now.');
    } finally {
      setResetLoading(false);
    }
  }

  /** Open a returned local dev password reset URL in the device browser. */
  function handleOpenResetLink() {
    if (resetUrl) {
      Linking.openURL(resetUrl).catch(() => {});
    }
  }

  return (
    <View style={styles.screen}>
      <Header actionLabel="Back Home" onActionPress={onBack} onBrandPress={onBack} />

      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView contentContainerStyle={styles.scrollBody} keyboardShouldPersistTaps="handled">
          <View style={styles.card}>
            {/* Mode Switcher: Sign In vs Join Knowvia */}
            <View style={styles.modeTabs}>
              <TouchableOpacity
                style={[styles.modeTab, mode === 'login' && styles.modeTabActive]}
                onPress={() => switchMode('login')}
              >
                <Text style={[styles.modeTabText, mode === 'login' && styles.modeTabTextActive]}>
                  Sign In
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modeTab, mode === 'join' && styles.modeTabActive]}
                onPress={() => switchMode('join')}
              >
                <Text style={[styles.modeTabText, mode === 'join' && styles.modeTabTextActive]}>
                  Join Knowvia
                </Text>
              </TouchableOpacity>
            </View>

            <Text style={styles.eyebrow}>
              {mode === 'login' ? 'WELCOME TO KNOWVIA' : 'OPEN FOR EVERYONE'}
            </Text>
            <View style={styles.accentBar} />
            <Text style={styles.title}>
              {mode === 'login' ? 'Sign In' : 'Create Account'}
            </Text>
            <Text style={styles.subtitle}>
              {mode === 'login'
                ? 'Students, Teachers, Parents, and Admins all sign in here.'
                : 'Join free as a Student, Teacher, or Parent.'}
            </Text>

            {error ? (
              <View style={styles.errorBox}>
                <Text style={styles.errorText}>{error}</Text>
              </View>
            ) : null}

            {mode === 'login' ? (
              <>
                <Text style={styles.label}>Username or Email</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Enter username or email"
                  placeholderTextColor={COLORS.placeholder}
                  autoCapitalize="none"
                  autoCorrect={false}
                  keyboardType="email-address"
                  value={identifier}
                  onChangeText={setIdentifier}
                />

                <View style={styles.labelRow}>
                  <Text style={styles.labelInline}>Password</Text>
                  <TouchableOpacity onPress={openForgotModal} activeOpacity={0.7}>
                    <Text style={styles.forgotText}>Forgot password?</Text>
                  </TouchableOpacity>
                </View>
                <View style={styles.passwordRow}>
                  <TextInput
                    style={[styles.input, styles.passwordInput]}
                    placeholder="Enter password"
                    placeholderTextColor={COLORS.placeholder}
                    secureTextEntry={!showPassword}
                    value={password}
                    onChangeText={setPassword}
                  />
                  <TouchableOpacity
                    style={styles.toggleBtn}
                    onPress={() => setShowPassword((prev) => !prev)}
                  >
                    <Text style={styles.toggleText}>{showPassword ? 'Hide' : 'Show'}</Text>
                  </TouchableOpacity>
                </View>

                <View style={styles.submitWrap}>
                  <PrimaryButton
                    label="Sign In"
                    color={COLORS.blue}
                    loading={loading}
                    onPress={handleLoginSubmit}
                  />
                </View>

                <View style={styles.dividerRow}>
                  <View style={styles.dividerLine} />
                  <Text style={styles.dividerText}>OR</Text>
                  <View style={styles.dividerLine} />
                </View>

                <TouchableOpacity
                  style={styles.googleBtn}
                  onPress={() => setGoogleInfoVisible(true)}
                  activeOpacity={0.85}
                >
                  <View style={styles.googleBadge}>
                    <Text style={styles.googleG}>G</Text>
                  </View>
                  <Text style={styles.googleText}>Continue with Gmail / Google</Text>
                </TouchableOpacity>
              </>
            ) : (
              <>
                <Text style={styles.label}>Full Name</Text>
                <TextInput
                  style={styles.input}
                  placeholder="e.g. Ananya Raj"
                  placeholderTextColor={COLORS.placeholder}
                  value={fullName}
                  onChangeText={setFullName}
                />

                <Text style={styles.label}>Join As</Text>
                <View style={styles.roleRow}>
                  {PUBLIC_ROLES.map((item) => (
                    <TouchableOpacity
                      key={item.key}
                      style={[
                        styles.roleChip,
                        regRole === item.key && styles.roleChipActive,
                      ]}
                      onPress={() => setRegRole(item.key)}
                    >
                      <Text
                        style={[
                          styles.roleChipText,
                          regRole === item.key && styles.roleChipTextActive,
                        ]}
                      >
                        {item.label}
                      </Text>
                    </TouchableOpacity>
                  ))}
                </View>

                <Text style={styles.label}>Username</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Choose a username"
                  placeholderTextColor={COLORS.placeholder}
                  autoCapitalize="none"
                  value={regUsername}
                  onChangeText={setRegUsername}
                />

                <Text style={styles.label}>Email Address</Text>
                <TextInput
                  style={styles.input}
                  placeholder="name@example.com"
                  placeholderTextColor={COLORS.placeholder}
                  autoCapitalize="none"
                  keyboardType="email-address"
                  value={regEmail}
                  onChangeText={setRegEmail}
                />

                <Text style={styles.label}>Password</Text>
                <View style={styles.passwordRow}>
                  <TextInput
                    style={[styles.input, styles.passwordInput]}
                    placeholder="Min 6 characters"
                    placeholderTextColor={COLORS.placeholder}
                    secureTextEntry={!showRegPassword}
                    value={regPassword}
                    onChangeText={setRegPassword}
                  />
                  <TouchableOpacity
                    style={styles.toggleBtn}
                    onPress={() => setShowRegPassword((prev) => !prev)}
                  >
                    <Text style={styles.toggleText}>{showRegPassword ? 'Hide' : 'Show'}</Text>
                  </TouchableOpacity>
                </View>

                <Text style={styles.label}>Confirm Password</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Re-enter password"
                  placeholderTextColor={COLORS.placeholder}
                  secureTextEntry={!showRegPassword}
                  value={regConfirm}
                  onChangeText={setRegConfirm}
                />

                <View style={styles.submitWrap}>
                  <PrimaryButton
                    label="Create Account"
                    color={COLORS.orange}
                    loading={loading}
                    onPress={handleJoinSubmit}
                  />
                </View>
              </>
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>

      {/* Forgot Password Modal */}
      <Modal
        visible={forgotVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setForgotVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Forgot Password?</Text>
            <Text style={styles.modalSubtitle}>
              Enter your Knowvia username or registered email address to get a reset link.
            </Text>

            {resetError ? (
              <View style={styles.errorBox}>
                <Text style={styles.errorText}>{resetError}</Text>
              </View>
            ) : null}

            {resetFeedback ? (
              <View style={styles.successBox}>
                <Text style={styles.successText}>{resetFeedback}</Text>
                {resetUrl ? (
                  <TouchableOpacity
                    style={styles.devLinkBtn}
                    onPress={handleOpenResetLink}
                  >
                    <Text style={styles.devLinkText}>Open Reset Link in Browser</Text>
                  </TouchableOpacity>
                ) : null}
              </View>
            ) : null}

            <TextInput
              style={[styles.input, { marginTop: SPACING.sm }]}
              placeholder="Username or email"
              placeholderTextColor={COLORS.placeholder}
              autoCapitalize="none"
              keyboardType="email-address"
              value={resetIdentifier}
              onChangeText={setResetIdentifier}
            />

            <View style={styles.modalActions}>
              <PrimaryButton
                label="Send Reset Link"
                color={COLORS.teal}
                loading={resetLoading}
                onPress={handleForgotSubmit}
              />
              <TouchableOpacity
                style={styles.cancelBtn}
                onPress={() => setForgotVisible(false)}
              >
                <Text style={styles.cancelText}>Close</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      {/* Gmail / Google Sign-In Status Modal */}
      <Modal
        visible={googleInfoVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setGoogleInfoVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Gmail / Google Sign-In</Text>
            {authConfig.google_enabled ? (
              <Text style={styles.modalSubtitle}>
                Google OAuth is enabled on the Knowvia backend (/api/v1/auth/google/).
                Link the native Google Sign-In SDK token to complete mobile sign-in.
              </Text>
            ) : (
              <Text style={styles.modalSubtitle}>
                The backend endpoint (/api/v1/auth/google/) is ready. Add
                GOOGLE_OAUTH_ANDROID_CLIENT_ID and GOOGLE_OAUTH_WEB_CLIENT_ID to
                backend/.env to activate live Gmail sign-in.
              </Text>
            )}
            <Text style={styles.modalHint}>
              For now, sign in using your username/email or switch to &ldquo;Join Knowvia&rdquo;.
            </Text>
            <View style={styles.modalActions}>
              <PrimaryButton
                label="Got it"
                color={COLORS.teal}
                onPress={() => setGoogleInfoVisible(false)}
              />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: COLORS.background },
  flex: { flex: 1 },
  scrollBody: { flexGrow: 1, justifyContent: 'center', padding: SPACING.md },
  card: {
    width: '100%',
    maxWidth: 440,
    alignSelf: 'center',
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.lg,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderTopWidth: 3,
    borderTopColor: COLORS.teal,
    padding: SPACING.lg,
  },
  modeTabs: {
    flexDirection: 'row',
    backgroundColor: COLORS.inputBg,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.pill,
    padding: 4,
    marginBottom: SPACING.md,
  },
  modeTab: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: RADIUS.pill,
    alignItems: 'center',
  },
  modeTabActive: { backgroundColor: COLORS.teal },
  modeTabText: { fontSize: 13, fontWeight: '700', color: COLORS.textSoft },
  modeTabTextActive: { color: COLORS.darkInk, fontWeight: '800' },
  eyebrow: { color: COLORS.teal, fontSize: 11, fontWeight: '700', letterSpacing: 1.2 },
  accentBar: { width: 44, height: 3, backgroundColor: COLORS.teal, borderRadius: 4, marginVertical: 8 },
  title: { fontSize: 27, fontWeight: '800', color: COLORS.text, marginBottom: 4 },
  subtitle: { fontSize: 13, color: COLORS.muted, marginBottom: SPACING.sm, lineHeight: 19 },
  errorBox: {
    backgroundColor: COLORS.dangerBg,
    borderWidth: 1,
    borderColor: COLORS.dangerBorder,
    borderRadius: RADIUS.sm,
    padding: 10,
    marginBottom: SPACING.sm,
  },
  errorText: { color: COLORS.danger, fontSize: 13, fontWeight: '600' },
  successBox: {
    backgroundColor: COLORS.successBg,
    borderWidth: 1,
    borderColor: COLORS.successBorder,
    borderRadius: RADIUS.sm,
    padding: 10,
    marginBottom: SPACING.sm,
  },
  successText: { color: COLORS.success, fontSize: 13, fontWeight: '600', lineHeight: 18 },
  devLinkBtn: {
    marginTop: 8,
    backgroundColor: COLORS.teal,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: RADIUS.pill,
    alignItems: 'center',
  },
  devLinkText: { color: COLORS.darkInk, fontWeight: '800', fontSize: 12 },
  labelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: 10,
    marginBottom: 6,
  },
  label: { fontSize: 13, fontWeight: '700', color: COLORS.textSoft, marginBottom: 6, marginTop: 10 },
  labelInline: { fontSize: 13, fontWeight: '700', color: COLORS.textSoft },
  forgotText: { fontSize: 12, fontWeight: '700', color: COLORS.teal },
  roleRow: { flexDirection: 'row', gap: 8 },
  roleChip: {
    flex: 1,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.pill,
    paddingVertical: 8,
    alignItems: 'center',
    backgroundColor: COLORS.inputBg,
  },
  roleChipActive: { backgroundColor: COLORS.teal, borderColor: COLORS.teal },
  roleChipText: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft },
  roleChipTextActive: { color: COLORS.darkInk, fontWeight: '800' },
  input: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    paddingVertical: 11,
    fontSize: 14,
    color: COLORS.text,
    backgroundColor: COLORS.inputBg,
  },
  passwordRow: { position: 'relative' },
  passwordInput: { paddingRight: 64 },
  toggleBtn: {
    position: 'absolute',
    right: 12,
    top: 0,
    bottom: 0,
    justifyContent: 'center',
  },
  toggleText: { color: COLORS.teal, fontWeight: '700', fontSize: 12 },
  submitWrap: { marginTop: SPACING.lg },
  dividerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginVertical: SPACING.md,
    gap: 10,
  },
  dividerLine: { flex: 1, height: 1, backgroundColor: COLORS.border },
  dividerText: { fontSize: 11, fontWeight: '700', color: COLORS.muted, letterSpacing: 1 },
  googleBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderRadius: RADIUS.pill,
    paddingVertical: 11,
    paddingHorizontal: 16,
    backgroundColor: 'rgba(255,255,255,0.05)',
  },
  googleBadge: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: 'rgba(20, 230, 195, 0.14)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  googleG: { fontSize: 14, fontWeight: '800', color: COLORS.teal },
  googleText: { fontSize: 14, fontWeight: '700', color: COLORS.text },
  modalOverlay: {
    flex: 1,
    backgroundColor: COLORS.overlay,
    justifyContent: 'center',
    padding: SPACING.md,
  },
  modalCard: {
    width: '100%',
    maxWidth: 400,
    alignSelf: 'center',
    backgroundColor: COLORS.surfaceStrong,
    borderRadius: RADIUS.lg,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderTopWidth: 3,
    borderTopColor: COLORS.teal,
    padding: SPACING.lg,
  },
  modalTitle: { fontSize: 20, fontWeight: '800', color: COLORS.text, marginBottom: 6 },
  modalSubtitle: { fontSize: 13, color: COLORS.muted, lineHeight: 19, marginBottom: SPACING.sm },
  modalHint: { fontSize: 12, color: COLORS.teal, fontWeight: '600', marginBottom: SPACING.sm },
  modalActions: { marginTop: SPACING.md, gap: 10 },
  cancelBtn: { alignItems: 'center', paddingVertical: 8 },
  cancelText: { fontSize: 13, fontWeight: '700', color: COLORS.muted },
});
