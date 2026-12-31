/**
 * Glassmorphic KPI metric card with a glowing colored top accent bar.
 */
import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, RADIUS, SPACING } from '../constants/theme';

/**
 * Display a single numeric metric with its label and short subtitle.
 */
export default function StatCard({ label, value, meta, accent = COLORS.teal }) {
  return (
    <View style={[styles.card, { borderTopColor: accent }]}>
      <Text style={styles.label}>{label}</Text>
      <Text style={styles.value}>{value}</Text>
      {meta ? <Text style={styles.meta}>{meta}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flex: 1,
    minWidth: 135,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderTopWidth: 3,
    padding: SPACING.md,
  },
  label: { fontSize: 11, fontWeight: '700', color: COLORS.muted, textTransform: 'uppercase', letterSpacing: 0.8 },
  value: { fontSize: 28, fontWeight: '800', color: COLORS.teal, marginVertical: 4 },
  meta: { fontSize: 12, color: COLORS.textSoft },
});
