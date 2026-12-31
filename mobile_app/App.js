/**
 * Root entry point for the Knowvia React Native (Android & Web) application.
 */
import React from 'react';
import { Platform, StatusBar as RNStatusBar, StyleSheet, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import AppNavigator from './src/navigation/AppNavigator';
import { COLORS } from './src/constants/theme';

/**
 * Render the root dark-teal glass shell and mount the navigator.
 */
export default function App() {
  return (
    <View style={styles.root}>
      <StatusBar style="light" />
      <AppNavigator />
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: COLORS.background,
    paddingTop: Platform.OS === 'android' ? RNStatusBar.currentHeight || 0 : 0,
  },
});
