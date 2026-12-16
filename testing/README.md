# SyncMate — Complete Software Testing, Security & Performance Framework

## 1. Architecture Overview
- **Mobile App**: Android (Kotlin + Jetpack Compose + Room + Retrofit + Firebase)
- **Website**: React + TypeScript + Vite + Tailwind CSS (`web-app/`, separate repo `syncmate-web`)
- **AI Backend**: Python FastAPI (`main.py`) + Scikit-Learn (`ml/`)
- **Database & Auth**: Firebase Authentication + Cloud Firestore (`firestore.rules`)

## 2. Directory Structure
- `testing/test-cases/Complete_Software_Testing_Suite.xlsx` — 1,200 unique test cases (`MOB-001..300`, `WEB-001..300`, `SEC-001..300`, `PERF-001..300`) + `Summary Dashboard`
- `testing/mobile/` — Android contract tests & Appium config
- `testing/website/` — Playwright E2E suite & config
- `testing/security/` — Bandit SAST & Pytest API/Firestore security checks
- `testing/performance/` — Locust load testing scripts

## 3. Running Tests Locally
- **Mobile Contract & Unit Tests**:
  `pytest testing/mobile/tests`
  `.\gradlew.bat testDebugUnitTest`
- **Website E2E (Playwright)**:
  `cd testing/website && npx playwright test --config=config/playwright.config.ts`
- **Security Tests**:
  `pytest testing/security/scanners`
  `bandit -r main.py`
- **Performance Tests (Locust)**:
  `locust -f testing/performance/scripts/locustfile.py --headless -u 10 -r 2 -t 20s --host http://127.0.0.1:8000`
