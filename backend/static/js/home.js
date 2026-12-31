/**
 * Client-side interactions for the Knowvia home page:
 * - Adaptive explanation level switcher
 * - Interactive Ohm's Law (I = V / R) live calculator
 */

/**
 * Switch the displayed Ohm's Law explanation text when a level tab is clicked.
 * @param {HTMLButtonElement} button - The clicked level tab element.
 */
function selectExplanationLevel(button) {
  const tabs = document.querySelectorAll('.level-tab');
  tabs.forEach(function (tab) { tab.classList.remove('active'); });
  button.classList.add('active');

  const level = button.dataset.level;
  const title = button.dataset.title;
  const text = button.dataset.text;
  const badge = document.getElementById('explanationBadge');
  const output = document.getElementById('explanationText');

  if (badge) {
    badge.textContent = title;
    badge.className = 'pill ' + (level === 'beginner' ? 'pill-orange' : level === 'advanced' ? 'pill-plum' : 'pill-emerald');
  }
  if (output) {
    output.textContent = text;
  }
}

/**
 * Recalculate electric current (I = V / R) and update the UI meter when sliders move.
 */
function updateOhmsLaw() {
  const voltageInput = document.getElementById('voltageRange');
  const resistanceInput = document.getElementById('resistanceRange');
  if (!voltageInput || !resistanceInput) return;

  const voltage = Number(voltageInput.value);
  const resistance = Number(resistanceInput.value);
  const current = voltage / resistance;

  document.getElementById('voltageDisplay').textContent = voltage + ' V';
  document.getElementById('resistanceDisplay').textContent = resistance + ' \u03A9';
  document.getElementById('currentDisplay').textContent = current.toFixed(2) + ' A';
  document.getElementById('formulaSubstitution').textContent =
    'I = ' + voltage + ' V \u00F7 ' + resistance + ' \u03A9 = ' + current.toFixed(2) + ' A';

  const barPercent = Math.min(100, Math.max(4, (current / 12) * 100));
  document.getElementById('currentBar').style.width = barPercent.toFixed(1) + '%';
}

document.addEventListener('DOMContentLoaded', updateOhmsLaw);
