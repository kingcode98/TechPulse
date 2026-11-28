# TechPulse Daily

A responsive static technology news website with article pages, category filters, search, featured stories, and placeholders for ads/newsletter signup.

## Run locally

From this folder:

```bash
python -m http.server 8000
```

Open http://localhost:8000

## Publish new articles

Edit `articles.json`. Each entry needs `slug`, `title`, `category`, `date`, `summary`, `body` (array of paragraphs), `sourceName`, and `sourceUrl`. Add the newest article to the top. Dates should use real publication dates for actual news.

## Automate daily publishing

Recommended production pipeline:
1. Fetch trusted publishers' RSS feeds or licensed news APIs on a daily schedule (GitHub Actions cron, Vercel Cron, or another scheduler).
2. Deduplicate stories and verify the source, date, and factual claims.
3. Draft *original* summaries with clear source attribution and links; do not republish copyrighted full articles or images without permission.
4. Review drafts for accuracy and editorial quality before publishing, especially breaking news.
5. Commit reviewed articles to a CMS/database or update `articles.json`, then redeploy.

**Important:** This starter does not automatically fetch or publish live news. Sample stories are evergreen explainers, not current headlines. The newsletter form and ad spaces are UI placeholders and are not connected to providers. Set up a privacy policy, contact page, analytics, and an approved advertising account before monetizing.

## Automatic daily AI news publishing (included)

The repository includes `.github/workflows/daily-news.yml` and `scripts/publish.py`.
The GitHub Actions workflow runs daily at **13:15 UTC**, plus manually from the Actions tab.
It fetches RSS items from several tech publications, considers only items from the past 48 hours, picks up to five categories, drafts original briefs with the OpenAI API, validates basic structure, and commits new articles to `articles.json`. The website reads that file automatically on reload. If deployed through a GitHub-connected host, each push can trigger a redeploy. GitHub Actions scheduled runs may be delayed or skipped.

### Enable
1. Create a GitHub repository and upload the **contents** of this folder, including `.github/workflows/daily-news.yml`.
2. In GitHub repository **Settings → Secrets and variables → Actions**, add `OPENAI_API_KEY` as a repository secret. API usage is billed separately from ChatGPT subscriptions.
3. Under **Actions**, enable workflows and run **Publish daily tech news → Run workflow** to test.
4. Connect the repository to Vercel, Netlify, or GitHub Pages to host the static site. Ensure updates to `articles.json` trigger deployments.
5. Review Actions logs and live articles regularly. Set API budget limits and monitor quality.

### Editorial and operational limitations
- AI-generated briefs are based on RSS headline/excerpt text, **not independently fact-checked**; they may be incomplete or inaccurate. Structural validation does not guarantee truth. Add a source verification step and a human escalation process before relying on unattended publication.
- Some RSS feeds may fail, change format, have short excerpts, or prohibit certain uses. Check publishers' terms, licensing, and robots policies. Articles with insufficient source details are skipped, so **five daily articles are a target, not a guarantee**.
- The bot attributes and links original sources and does not reuse publisher images or full article text.
- The site contains demo newsletter and ad placeholders; neither is live. Configure real providers, disclosures, privacy policy, and ad-network approval separately.
- The included static site does not contain a CMS, analytics, or a fact-checking dashboard. The workflow requires a GitHub repository and valid API key; downloading the ZIP alone does not schedule publication.
- TechPulse deployment connection test
