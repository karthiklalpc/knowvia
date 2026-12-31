/**
 * Reusable pill-shaped primary button component tuned for dark neon-turquoise UI.
 */
import React from 'react';
import { ActivityIndicator, StyleSheet, Text, TouchableOpacity } from 'react-native';
import { COLORS, RADIUS } from '../constants/theme';

/**
 * Automatically pick high-contrast text color for neon turquoise vs dark/blue buttons.
 */
function resolveLabelColor(bg) {
  if (bg === COLORS.teal || bg === COLORS.orange || bg === '#14E6C3') {
    return COLORS.darkInk;
  }
  return COLORS.white;
}

/**
 * Render a styled action button supporting loading states and dark-theme variants.
 */
export default function PrimaryButton({ label, onPress, color = COLORS.blue, loading = false, disabled = false }) {
  const labelColor = resolveLabelColor(color);
  return (
    <TouchableOpacity
      style={[styles.button, { backgroundColor: color, opacity: disabled || loading ? 0.65 : 1 }]}
      onPress={onPress}
      disabled={disabled || loading}
      activeOpacity={0.85}
    >
      {loading ? (
        <ActivityIndicator color={labelColor} />
      ) : (
        <Text style={[styles.label, { color: labelColor }]}>{label}</Text>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    paddingVertical: 13,
    paddingHorizontal: 22,
    borderRadius: RADIUS.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  label: { fontWeight: '800', fontSize: 14, letterSpacing: 0.3 },
});
