/**
 * Knowvia Home Screen for both Android (React Native) and Web (React Native Web).
 */
import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import Header from '../components/Header';
import PrimaryButton from '../components/PrimaryButton';
import RoleCard from '../components/RoleCard';
import StatCard from '../components/StatCard';
import WorkflowStepCard from '../components/WorkflowStepCard';
import { COLORS, RADIUS, SPACING } from '../constants/theme';
import { fetchPublicOverview } from '../services/apiService';

const ROLES = [
  { initial: 'S', title: 'Student', accent: COLORS.orange, description: 'Asks doubts by text, voice, or photo and tracks chapter progress.' },
  { initial: 'T', title: 'Teacher', accent: COLORS.emerald, description: 'Uploads recorded classes with optional checkpoints and questions.' },
  { initial: 'I', title: 'Institute Admin', accent: COLORS.plum, description: 'Manages institute teachers, students, chapters, and publishing.' },
  { initial: 'P', title: 'Platform Admin', accent: COLORS.orange, description: 'Manages institutes, roles, permissions, and global settings.' },
  { initial: 'P', title: 'Parent', accent: COLORS.emerald, description: 'Optional read-only visibility into student progress.' },
];

const WORKFLOW = [
  { number: 1, accent: COLORS.orange, title: 'Open & Sign In', text: 'Shared profile synced across Android, Web, and Extension.' },
  { number: 2, accent: COLORS.emerald, title: 'Ask a Doubt', text: 'Type a question, record voice audio, or upload a photo.' },
  { number: 3, accent: COLORS.plum, title: 'Build Adaptive Lesson', text: 'Structured explanation at Beginner, Intermediate, or Advanced level.' },
  { number: 4, accent: COLORS.orange, title: 'Save Learning Record', text: 'Doubts, checkpoints, and progress sync to PostgreSQL.' },
];

/**
 * Render the public Knowvia landing page populated with live backend stats.
 */
export default function HomeScreen({ isAuthenticated, currentUser, onOpenAdminLogin, onLogout }) {
  const [stats, setStats] = useState({ institutes: 2, chapters: 5, published_classes: 3, doubts_solved: 5 });

  /** Load live PostgreSQL counts from the public Django overview endpoint. */
  useEffect(() => {
    fetchPublicOverview()
      .then((data) => {
        if (data?.stats) setStats(data.stats);
      })
      .catch(() => {
        // Keep starter preview counts if the local Django server is offline.
      });
  }, []);

  return (
    <View style={styles.screen}>
      <Header
        secondaryLabel={isAuthenticated ? 'Dashboard' : undefined}
        onSecondaryPress={isAuthenticated ? onOpenAdminLogin : undefined}
        actionLabel={isAuthenticated ? 'Logout' : 'Sign In / Join'}
        actionDanger={isAuthenticated}
        onActionPress={isAuthenticated ? onLogout : onOpenAdminLogin}
      />

      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.hero}>
          <Text style={styles.eyebrow}>PROJECT BRIEF &bull; CBSE CLASS 10 SCIENCE</Text>
          <Text style={styles.heroTitle}>KNOWVIA</Text>
          <View style={styles.accentBar} />
          <Text style={styles.heroSubtitle}>AI-BASED PERSONAL TUTOR</Text>
          <Text style={styles.heroDesc}>
            Step-by-step explanations with live visuals, recorded classes, and adaptive doubt solving powered by Django and PostgreSQL.
          </Text>
          <PrimaryButton
            label={
              isAuthenticated
                ? `Open ${currentUser?.is_admin ? 'Admin' : 'Student'} Dashboard`
                : 'Join / Sign In to Knowvia'
            }
            color={COLORS.teal}
            onPress={onOpenAdminLogin}
          />
          {isAuthenticated ? (
            <View style={{ marginTop: 10 }}>
              <PrimaryButton label="Logout" color="#C63636" onPress={onLogout} />
            </View>
          ) : null}
        </View>

        <View style={styles.statsRow}>
          <StatCard label="Institutes" value={stats.institutes} accent={COLORS.orange} />
          <StatCard label="Chapters" value={stats.chapters} accent={COLORS.emerald} />
        </View>
        <View style={styles.statsRow}>
          <StatCard label="Classes" value={stats.published_classes} accent={COLORS.plum} />
          <StatCard label="Doubts Solved" value={stats.doubts_solved} accent={COLORS.teal} />
        </View>

        <Text style={styles.sectionTitle}>Who uses Knowvia?</Text>
        {ROLES.map((role) => (
          <RoleCard key={role.title} {...role} />
        ))}

        <Text style={styles.sectionTitle}>Student Doubt-Solving Workflow</Text>
        {WORKFLOW.map((step) => (
          <WorkflowStepCard key={step.number} {...step} />
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: COLORS.background },
  content: { padding: SPACING.md, paddingBottom: 40 },
  hero: {
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.lg,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderTopWidth: 3,
    borderTopColor: COLORS.teal,
    padding: SPACING.lg,
    marginBottom: SPACING.md,
  },
  eyebrow: { color: COLORS.teal, fontSize: 11, fontWeight: '700', letterSpacing: 1.2, marginBottom: 8 },
  heroTitle: { color: COLORS.text, fontSize: 38, fontWeight: '800', letterSpacing: 1.8 },
  accentBar: { width: 58, height: 4, backgroundColor: COLORS.teal, borderRadius: 4, marginVertical: 12 },
  heroSubtitle: { color: COLORS.teal, fontSize: 15, fontWeight: '700', letterSpacing: 1.2, marginBottom: 10 },
  heroDesc: { color: COLORS.textSoft, fontSize: 14, lineHeight: 21, marginBottom: SPACING.md },
  statsRow: { flexDirection: 'row', gap: SPACING.sm, marginBottom: SPACING.sm },
  sectionTitle: { fontSize: 19, fontWeight: '800', color: COLORS.text, marginTop: SPACING.md, marginBottom: SPACING.sm },
});
