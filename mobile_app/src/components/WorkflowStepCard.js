/**
 * Glassmorphic numbered workflow step card for Knowvia's doubt-solving journey.
 */
import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, RADIUS, SPACING } from '../constants/theme';

/**
 * Render a numbered step card with a neon colored circular badge.
 */
export default function WorkflowStepCard({ number, title, text, accent }) {
  return (
    <View style={styles.card}>
      <View style={[styles.badge, { backgroundColor: accent }]}>
        <Text style={styles.number}>{number}</Text>
      </View>
      <View style={styles.content}>
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.text}>{text}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 12,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.md,
    padding: SPACING.sm + 4,
    marginBottom: SPACING.sm,
  },
  badge: { width: 30, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  number: { color: COLORS.darkInk, fontWeight: '900', fontSize: 13 },
  content: { flex: 1 },
  title: { fontWeight: '700', color: COLORS.text, fontSize: 14, marginBottom: 2 },
  text: { fontSize: 12, color: COLORS.muted, lineHeight: 18 },
});
