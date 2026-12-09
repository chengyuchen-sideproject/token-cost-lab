# Offline-First PWA Quiz & Language App Starter Kit (v1.0)
# 零後端離線 PWA 學習與題庫 App 原始碼模板（支援手機安裝與 Android APK 打包）

A complete, zero-backend, mobile-first Progressive Web App (PWA) template with:
- **100% Offline Service Worker (`sw.js`)** — works on planes, subways, and low-connectivity areas.
- **Anki-Style SRS Flashcard Engine** — 4-level spaced repetition grading (`Again / Hard / Good / Easy`) saved in `localStorage`.
- **Gamified Roadmap (`XP`, `Streak`, Stage Progress)** — keeps learners coming back daily.
- **Interactive Audio & Speech Shadowing** — built-in Web Speech API playback (normal 1.0x + slow 0.72x) & microphone shadowing check.
- **Mock Exam & Detailed Explanations** — timed/graded quizzes with instant answer explanations.
- **Zero Build Step, Zero Server Cost** — pure HTML, CSS, and Vanilla JS. Deploy free to GitHub Pages, Cloudflare Pages, or Netlify in 60 seconds, or wrap directly into an Android APK via Trusted Web Activity (TWA / Bubblewrap).

---

## 📁 Folder Structure

```
app/
├── index.html          # Mobile-first single-page app shell
├── manifest.json       # PWA install metadata (name, theme color, icons)
├── sw.js               # Offline-first Service Worker cache
├── css/                # Responsive mobile-first styles
├── js/                 # Data banks, SRS engine, quiz logic & speech controller
└── icons/              # PWA app icons (192x192, 512x512)
```

---

## ⚡ How to Customize for ANY Niche in 15 Minutes

1. **Test Locally**: Open `app/index.html` via any static server (`npx serve app` or `python -m http.server 8080 -d app`).
2. **Swap Your Niche Data**: Edit the data files inside `app/js/` to replace the sample Japanese/JLPT curriculum with your own niche:
   - AWS / Azure / Linux / CISSP Certification Prep
   - English / Spanish / Korean / TOEIC Vocabulary
   - Medical / Nursing / Real Estate / Driver's License Flashcards
   - Coding Interview & System Design Drills
3. **Update Branding**: Edit `app/manifest.json` (app name, short_name, colors) and replace PNGs in `app/icons/`.
4. **Deploy Free ($0/mo)**: Push `app/` to GitHub Pages, Cloudflare Pages, or Vercel.
5. **Optional Android APK**: Run `npx @bubblewrap/cli init --manifest https://your-domain/manifest.json` followed by `npx @bubblewrap/cli build` to generate a signed Android APK / AAB for Google Play.
