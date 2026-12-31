/**
 * Persistent state-based navigator routing every Knowvia role to their saved workspace.
 * Restores Student and Admin sessions automatically on app launch.
 */
import React, { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';
import HomeScreen from '../screens/HomeScreen';
import AdminLoginScreen from '../screens/AdminLoginScreen';
import AdminDashboardScreen from '../screens/AdminDashboardScreen';
import TeacherDashboardScreen from '../screens/TeacherDashboardScreen';
import MemberDashboardScreen from '../screens/MemberDashboardScreen';
import { COLORS } from '../constants/theme';
import { clearSession, hydrateSession } from '../services/storageService';
import { logoutAdmin } from '../services/apiService';

/**
 * Restore any saved session, keep Student/Admin logged into their dashboard,
 * and provide a clean logout handler across every screen.
 */
export default function AppNavigator() {
  const [booting, setBooting] = useState(true);
  const [screen, setScreen] = useState('home');
  const [currentUser, setCurrentUser] = useState(null);

  /** Load saved credentials from persistent storage when the app starts. */
  useEffect(() => {
    let active = true;
    hydrateSession()
      .then(({ token, user }) => {
        if (!active) return;
        if (token && user) {
          setCurrentUser(user);
          // Re-open the user's saved Student or Admin Dashboard automatically.
          setScreen('dashboard');
        }
      })
      .finally(() => {
        if (active) setBooting(false);
      });
    return () => { active = false; };
  }, []);

  /** Navigate to the right workspace after login or registration. */
  function handleLoginSuccess(user) {
    setCurrentUser(user);
    setScreen('dashboard');
  }

  /** Sign out from Django, clear persisted storage, and return to the Home screen. */
  async function handleLogout() {
    try {
      await logoutAdmin();
    } catch (_) {
      // Clear local session even if backend token was already invalidated.
    }
    clearSession();
    setCurrentUser(null);
    setScreen('home');
  }

  if (booting) {
    return (
      <View style={styles.bootWrap}>
        <ActivityIndicator size="large" color={COLORS.orange} />
      </View>
    );
  }

  if (screen === 'login') {
    return (
      <AdminLoginScreen
        onBack={() => setScreen('home')}
        onLoginSuccess={handleLoginSuccess}
      />
    );
  }

  if (screen === 'dashboard' && currentUser) {
    if (currentUser.is_admin) {
      return (
        <AdminDashboardScreen
          user={currentUser}
          onHome={() => setScreen('home')}
          onLogout={handleLogout}
        />
      );
    }
    if (currentUser.role === 'teacher') {
      return (
        <TeacherDashboardScreen
          user={currentUser}
          onHome={() => setScreen('home')}
          onLogout={handleLogout}
        />
      );
    }
    return (
      <MemberDashboardScreen
        user={currentUser}
        onHome={() => setScreen('home')}
        onLogout={handleLogout}
      />
    );
  }

  return (
    <HomeScreen
      isAuthenticated={Boolean(currentUser)}
      currentUser={currentUser}
      onOpenAdminLogin={() => setScreen(currentUser ? 'dashboard' : 'login')}
      onLogout={handleLogout}
    />
  );
}

const styles = StyleSheet.create({
  bootWrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: COLORS.tealDark,
  },
});
