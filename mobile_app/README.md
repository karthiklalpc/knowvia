# Knowvia React Native App & Web

This folder contains the properly structured **React Native (Expo)** codebase for **Android** and **Web**.

> **Note:** Per your request, dependencies have **not** been installed yet (`node_modules` is intentionally absent).

## When you approve installation later
1. Install Node.js (LTS) if not already installed.
2. Start the Django + PostgreSQL backend from `../backend/`:
   ```bash
   python manage.py runserver 8000
   ```
3. Inside `mobile_app/`, install packages and run:
   ```bash
   npm install
   npm run web      # Launch React Native Web
   npm run android  # Launch Android app via Expo
   ```
4. Update `API_BASE_URL` in `src/config/api.js`:
   - Web / iOS simulator: `http://127.0.0.1:8000/api/v1`
   - Android emulator: `http://10.0.2.2:8000/api/v1`
   - Physical Android phone: `http://<your-computer-lan-ip>:8000/api/v1`
