/**
 * Glassmorphic card component showcasing a Knowvia platform role.
 */
import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, RADIUS, SPACING } from '../constants/theme';

/**
 * Render a role card with a luminous accent header and dark glass body.
 */
export default function RoleCard({ initial, title, description, accent }) {
  return (
    <View style={styles.card}>
      <View style={[styles.banner, { backgroundColor: accent }]}>
        <View style={styles.circle}>
          <Text style={styles.initial}>{initial}</Text>
        </View>
      </View>
      <View style={styles.body}>
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.description}>{description}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    borderColor: COLORS.border,
    overflow: 'hidden',
    marginBottom: SPACING.sm,
  },
  banner: { height: 52, alignItems: 'center', justifyContent: 'center' },
  circle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: COLORS.darkInk,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.25)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  initial: { fontWeight: '800', color: COLORS.teal, fontSize: 15 },
  body: { padding: SPACING.sm + 4 },
  title: { fontWeight: '800', fontSize: 13, color: COLORS.text, marginBottom: 4, textTransform: 'uppercase' },
  description: { fontSize: 12, color: COLORS.muted, lineHeight: 18 },
});
