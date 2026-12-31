/**
 * Glassmorphic Knowvia top navigation header for Android & Web.
 */
import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { COLORS, RADIUS, SPACING } from '../constants/theme';

/**
 * Render the branded dark glass top bar with optional right-side action buttons.
 */
export default function Header({
  actionLabel,
  onActionPress,
  secondaryLabel,
  onSecondaryPress,
  onBrandPress,
  actionDanger = false,
}) {
  return (
    <View style={styles.container}>
      <TouchableOpacity style={styles.brandRow} onPress={onBrandPress} activeOpacity={0.8}>
        <View style={styles.badge}>
          <Text style={styles.badgeText}>K</Text>
        </View>
        <Text style={styles.brandText}>KNOWVIA</Text>
      </TouchableOpacity>

      <View style={styles.actions}>
        {secondaryLabel ? (
          <TouchableOpacity style={styles.secondaryBtn} onPress={onSecondaryPress} activeOpacity={0.85}>
            <Text style={styles.secondaryText}>{secondaryLabel}</Text>
          </TouchableOpacity>
        ) : null}

        {actionLabel ? (
          <TouchableOpacity
            style={[styles.actionBtn, actionDanger && styles.actionBtnDanger]}
            onPress={onActionPress}
            activeOpacity={0.85}
          >
            <Text style={[styles.actionText, actionDanger && styles.actionTextDanger]}>
              {actionLabel}
            </Text>
          </TouchableOpacity>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: 'rgba(6, 19, 24, 0.94)',
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm + 4,
    gap: 8,
  },
  brandRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  badge: {
    width: 32,
    height: 32,
    borderRadius: 9,
    backgroundColor: COLORS.teal,
    alignItems: 'center',
    justifyContent: 'center',
  },
  badgeText: { color: COLORS.darkInk, fontWeight: '900', fontSize: 16 },
  brandText: { color: COLORS.text, fontWeight: '800', letterSpacing: 1.8, fontSize: 16 },
  actions: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  secondaryBtn: {
    backgroundColor: 'rgba(255,255,255,0.06)',
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: RADIUS.pill,
  },
  secondaryText: { color: COLORS.text, fontWeight: '700', fontSize: 12 },
  actionBtn: {
    backgroundColor: COLORS.teal,
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: RADIUS.pill,
  },
  actionBtnDanger: {
    backgroundColor: COLORS.dangerBg,
    borderWidth: 1,
    borderColor: COLORS.dangerBorder,
  },
  actionText: { color: COLORS.darkInk, fontWeight: '800', fontSize: 12 },
  actionTextDanger: { color: COLORS.danger },
});
