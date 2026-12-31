/**
 * Dark glassmorphic reusable modal form component for the mobile Admin Suite.
 */
import React from 'react';
import {
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import PrimaryButton from './PrimaryButton';
import { COLORS, RADIUS, SPACING } from '../constants/theme';

/**
 * Render a scrollable dark glass modal form driven by declarative field definitions.
 */
export default function AdminFormModal({
  visible,
  title,
  fields = [],
  values = {},
  onChange,
  onSubmit,
  onClose,
  submitLabel = 'Save',
  loading = false,
}) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.overlay}>
        <View style={styles.card}>
          <Text style={styles.title}>{title}</Text>
          <ScrollView style={styles.body} keyboardShouldPersistTaps="handled">
            {fields.map((field) => (
              <View key={field.key} style={styles.group}>
                <Text style={styles.label}>{field.label}</Text>
                {field.options ? (
                  <View style={styles.chipWrap}>
                    {field.options.map((opt) => {
                      const active = field.multi
                        ? (values[field.key] || []).includes(opt.value)
                        : String(values[field.key] ?? '') === String(opt.value);
                      return (
                        <TouchableOpacity
                          key={String(opt.value)}
                          style={[styles.chip, active && styles.chipActive]}
                          onPress={() => {
                            if (field.multi) {
                              const prev = values[field.key] || [];
                              const next = prev.includes(opt.value)
                                ? prev.filter((x) => x !== opt.value)
                                : [...prev, opt.value];
                              onChange(field.key, next);
                            } else {
                              onChange(field.key, opt.value);
                            }
                          }}
                        >
                          <Text style={[styles.chipText, active && styles.chipTextActive]}>
                            {opt.label}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                ) : (
                  <TextInput
                    style={styles.input}
                    value={String(values[field.key] ?? '')}
                    placeholder={field.placeholder || ''}
                    placeholderTextColor={COLORS.placeholder}
                    secureTextEntry={Boolean(field.secure)}
                    keyboardType={field.numeric ? 'numeric' : 'default'}
                    autoCapitalize={field.noCap ? 'none' : 'sentences'}
                    onChangeText={(text) => onChange(field.key, text)}
                  />
                )}
              </View>
            ))}
          </ScrollView>

          <View style={styles.actions}>
            <PrimaryButton label={submitLabel} color={COLORS.blue} loading={loading} onPress={onSubmit} />
            <TouchableOpacity style={styles.cancelBtn} onPress={onClose}>
              <Text style={styles.cancelText}>Cancel</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: COLORS.overlay, justifyContent: 'center', padding: SPACING.md },
  card: {
    width: '100%',
    maxWidth: 430,
    maxHeight: '88%',
    alignSelf: 'center',
    backgroundColor: COLORS.surfaceStrong,
    borderRadius: RADIUS.lg,
    borderWidth: 1,
    borderColor: COLORS.borderGlow,
    borderTopWidth: 3,
    borderTopColor: COLORS.teal,
    padding: SPACING.lg,
  },
  title: { fontSize: 19, fontWeight: '800', color: COLORS.text, marginBottom: SPACING.sm },
  body: { maxHeight: 380 },
  group: { marginBottom: 12 },
  label: { fontSize: 12, fontWeight: '700', color: COLORS.textSoft, marginBottom: 5 },
  input: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: COLORS.text,
    backgroundColor: COLORS.inputBg,
  },
  chipWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.pill,
    paddingHorizontal: 11,
    paddingVertical: 6,
    backgroundColor: COLORS.inputBg,
  },
  chipActive: { backgroundColor: COLORS.teal, borderColor: COLORS.teal },
  chipText: { fontSize: 12, fontWeight: '600', color: COLORS.textSoft },
  chipTextActive: { color: COLORS.darkInk, fontWeight: '800' },
  actions: { marginTop: SPACING.md, gap: 8 },
  cancelBtn: { alignItems: 'center', paddingVertical: 6 },
  cancelText: { fontSize: 13, fontWeight: '700', color: COLORS.muted },
});
