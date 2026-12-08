# Zero-Dependency Bilingual Programmatic SEO Engine (2026 Edition)

Generate **120+ blazing-fast, bilingual (English + Traditional Chinese — easily adaptable to any 2 languages) static SEO pages** in under 2 seconds, host for **$0 on GitHub Pages or Cloudflare Pages**, and monetize with **Google AdSense, Affiliate Links, and Gumroad digital upsells**.

## What's Included
- `src/build.mjs` — Zero-dependency Node.js 20+ static Programmatic SEO generator (generates Hub pages, Individual Entity Calculator pages, Head-to-Head Comparison pages, Use-Case pages, Standalone Tool page, `sitemap.xml` with `xhtml:link hreflang`, and `robots.txt`).
- `src/templates.mjs` — Responsive HTML5 templates with full technical SEO (`canonical`, `hreflang`, Open Graph, `JSON-LD` `WebApplication` & `FAQPage` schemas) + built-in AdSense, Affiliate, and Post-CSV Export Modal slots.
- `src/assets/style.css` & `src/assets/app.js` — Dark/light theme toggle, currency switcher, live interactive calculator, sortable comparison table, CSV export with upsell modal.
- `data/` — JSON data layer (`site-config.json`, `models.json`, `use-cases.json`) — swap the JSON to launch in ANY niche (SaaS pricing, Cloud GPUs, Email Marketing tools, Credit Cards, VPNs, Hosting, etc.).
- `.github/workflows/deploy.yml` — Automated GitHub Actions CI/CD to GitHub Pages ($0/month hosting).

## 5-Minute Quickstart
1. Extract this ZIP into a new folder and install zero dependencies (`node -v` >= 20).
2. Edit `data/site-config.json`:
   - Set `siteName`, `baseUrl`, `repoUrl`
   - Paste your `googleSiteVerification`, `adsensePublisherId`, `ga4MeasurementId`, `gumroadUpsellUrl`, and `affiliates`.
3. Customize `data/models.json` and `data/use-cases.json` for your target niche.
4. Run `npm run build` — all static pages + `sitemap.xml` + `robots.txt` build into `docs/`.
5. Push to GitHub, enable GitHub Pages (`Build and deployment: GitHub Actions`), and submit `sitemap.xml` to Google Search Console!
