/**
 * Client-side helpers for the Knowvia Admin Login page and Admin Dashboard:
 * - Password visibility toggle
 * - Dashboard tab switching
 * - Live table search filtering
 */

const TAB_TITLES = {
  overview: 'Dashboard Overview',
  students: 'Student Management',
  teachers: 'Teacher Management',
  classes: 'Class Management',
  subjects: 'Subject Management',
  chapters: 'Chapters & Topics Management',
  videos: 'Video Management',
  publishing: 'Content Publishing',
  users: 'User Management',
  progress: 'Progress Monitoring',
  reports: 'Reports & Exports',
  profile: 'Profile & Settings',
};

/**
 * Toggle password field visibility for any password input / toggle button pair.
 * @param {string} inputId - DOM id of the password input.
 * @param {string} buttonId - DOM id of the show/hide button.
 */
function togglePasswordField(inputId, buttonId) {
  const input = document.getElementById(inputId);
  const button = document.getElementById(buttonId);
  if (!input || !button) return;

  const isHidden = input.type === 'password';
  input.type = isHidden ? 'text' : 'password';
  button.textContent = isHidden ? 'Hide' : 'Show';
  button.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
}

/**
 * Legacy helper toggling the primary login password field visibility.
 */
function togglePasswordVisibility() {
  togglePasswordField('id_password', 'togglePasswordBtn');
}

/**
 * Open the Gmail / Google OAuth setup guidance modal on the login page.
 */
function openGoogleSetupModal() {
  const modal = document.getElementById('googleSetupModal');
  if (modal) modal.hidden = false;
}

/**
 * Close the Gmail / Google OAuth setup guidance modal.
 */
function closeGoogleSetupModal() {
  const modal = document.getElementById('googleSetupModal');
  if (modal) modal.hidden = true;
}

/**
 * Switch the active panel in the Admin Dashboard without reloading the page.
 * @param {string} tabName - Key matching a sidebar button and #tab-<name> section.
 */
function switchDashboardTab(tabName) {
  const panels = document.querySelectorAll('.dash-panel');
  const links = document.querySelectorAll('.side-link');
  const heading = document.getElementById('dashHeading');

  panels.forEach(function (panel) {
    panel.classList.toggle('active', panel.id === 'tab-' + tabName);
  });

  links.forEach(function (link) {
    link.classList.toggle('active', link.dataset.tab === tabName);
  });

  if (heading && TAB_TITLES[tabName]) {
    heading.textContent = TAB_TITLES[tabName];
  }

  const nextUrl = new URL(window.location.href);
  nextUrl.searchParams.set('tab', tabName);
  window.history.replaceState({}, '', nextUrl.toString());
}

/**
 * Filter rows of a dashboard table in real time based on a search input box.
 * @param {string} inputId - DOM id of the search input element.
 * @param {string} tableId - DOM id of the table element to filter.
 */
function filterTableRows(inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);
  if (!input || !table) return;

  const query = input.value.trim().toLowerCase();
  const rows = table.querySelectorAll('tbody tr');
  rows.forEach(function (row) {
    const text = row.textContent.toLowerCase();
    row.style.display = text.includes(query) ? '' : 'none';
  });
}

/** Populate the Student add/edit form from a row's Edit button data attributes. */
function fillStudentForm(btn) {
  document.getElementById('student_profile_id').value = btn.dataset.id || '';
  document.getElementById('student_username').value = btn.dataset.username || '';
  document.getElementById('student_full_name').value = btn.dataset.name || '';
  document.getElementById('student_email').value = btn.dataset.email || '';
  document.getElementById('student_phone').value = btn.dataset.phone || '';
  document.getElementById('student_level').value = btn.dataset.level || 'intermediate';
  document.getElementById('student_class').value = btn.dataset.class || '';
  document.getElementById('student_institute').value = btn.dataset.inst || '';
  document.getElementById('studentFormTitle').textContent = 'Editing Student: ' + (btn.dataset.username || '');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Clear the Student form back to Add mode. */
function resetStudentForm() {
  document.getElementById('student_profile_id').value = '';
  document.getElementById('student_username').value = '';
  document.getElementById('student_full_name').value = '';
  document.getElementById('student_email').value = '';
  document.getElementById('student_phone').value = '';
  document.getElementById('student_level').value = 'intermediate';
  document.getElementById('student_class').value = '';
  document.getElementById('student_institute').value = '';
  document.getElementById('studentFormTitle').textContent = 'Add / Edit Student';
}

/** Populate the Teacher add/edit form and pre-select assigned subjects. */
function fillTeacherForm(btn) {
  document.getElementById('teacher_profile_id').value = btn.dataset.id || '';
  document.getElementById('teacher_username').value = btn.dataset.username || '';
  document.getElementById('teacher_full_name').value = btn.dataset.name || '';
  document.getElementById('teacher_email').value = btn.dataset.email || '';
  document.getElementById('teacher_phone').value = btn.dataset.phone || '';
  document.getElementById('teacher_institute').value = btn.dataset.inst || '';
  const selectedIds = (btn.dataset.subjects || '').split(',').filter(Boolean);
  const select = document.getElementById('teacher_subjects');
  if (select) {
    Array.from(select.options).forEach(function (opt) {
      opt.selected = selectedIds.includes(opt.value);
    });
  }
  document.getElementById('teacherFormTitle').textContent = 'Editing Teacher: ' + (btn.dataset.username || '');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Clear the Teacher form back to Add mode. */
function resetTeacherForm() {
  document.getElementById('teacher_profile_id').value = '';
  document.getElementById('teacher_username').value = '';
  document.getElementById('teacher_full_name').value = '';
  document.getElementById('teacher_email').value = '';
  document.getElementById('teacher_phone').value = '';
  document.getElementById('teacher_institute').value = '';
  const select = document.getElementById('teacher_subjects');
  if (select) Array.from(select.options).forEach(function (opt) { opt.selected = false; });
  document.getElementById('teacherFormTitle').textContent = 'Add / Edit Teacher & Assign Subjects';
}

/** Populate the Class form for editing an existing academic batch. */
function fillClassForm(btn) {
  document.getElementById('school_class_id').value = btn.dataset.id || '';
  document.getElementById('sc_name').value = btn.dataset.name || '';
  document.getElementById('sc_grade').value = btn.dataset.grade || 'Class 10';
  document.getElementById('sc_section').value = btn.dataset.section || 'A';
  document.getElementById('sc_institute').value = btn.dataset.inst || '';
  document.getElementById('sc_teacher').value = btn.dataset.teacher || '';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Populate the Subject form for editing an existing subject. */
function fillSubjectForm(btn) {
  document.getElementById('subject_id').value = btn.dataset.id || '';
  document.getElementById('subj_name').value = btn.dataset.name || '';
  document.getElementById('subj_board').value = btn.dataset.board || 'CBSE';
  document.getElementById('subj_grade').value = btn.dataset.grade || 'Class 10';
  document.getElementById('subj_desc').value = btn.dataset.desc || '';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Populate the Chapter form for editing an existing chapter. */
function fillChapterForm(btn) {
  document.getElementById('chapter_id').value = btn.dataset.id || '';
  document.getElementById('ch_subject').value = btn.dataset.subject || '';
  document.getElementById('ch_number').value = btn.dataset.number || '';
  document.getElementById('ch_title').value = btn.dataset.title || '';
  document.getElementById('ch_summary').value = btn.dataset.summary || '';
  document.getElementById('ch_demo').checked = btn.dataset.demo === '1';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Populate the Topic form for editing an existing topic. */
function fillTopicForm(btn) {
  document.getElementById('topic_id').value = btn.dataset.id || '';
  document.getElementById('tp_chapter').value = btn.dataset.chapter || '';
  document.getElementById('tp_title').value = btn.dataset.title || '';
  document.getElementById('tp_order').value = btn.dataset.order || '1';
  document.getElementById('tp_formula').value = btn.dataset.formula || '';
  document.getElementById('tp_notes').value = btn.dataset.notes || '';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Populate the Teacher Student Remark form for editing an existing remark. */
function fillRemarkForm(btn) {
  document.getElementById('remark_id').value = btn.dataset.id || '';
  document.getElementById('remark_student_id').value = btn.dataset.student || '';
  document.getElementById('remark_text').value = btn.dataset.text || '';
  document.getElementById('remarkFormTitle').textContent = 'Edit Student Remark';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/** Reset the Teacher Student Remark form back to Add mode. */
function resetRemarkForm() {
  document.getElementById('remark_id').value = '';
  document.getElementById('remark_text').value = '';
  document.getElementById('remarkFormTitle').textContent = 'Write Student Remark';
}
