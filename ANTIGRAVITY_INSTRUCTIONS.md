# Antigravity build instructions — BriefReady

You are working inside the BriefReady_Round2 project. Build on the existing code; do not replace it with a static mockup.

## Product goal
Create a working AI-assisted project-requirements clarification tool. Users paste a project request, receive requirement classifications (Confirmed / Unclear / Missing), inspect source evidence, answer clarification questions, inspect risks, and generate/edit/export a project brief.

## First actions
1. Inspect the entire repository and README.
2. Run backend and frontend, identify and fix errors.
3. Keep API keys server-side in `backend/.env`.
4. Do not hardcode sample analysis as if it were AI output. Clearly label demo fallback.
5. Preserve current dark navy and muted gold visual direction.

## Required acceptance criteria
- Dashboard and navigation work on desktop and mobile.
- New Analysis accepts pasted text and calls `POST /api/analyze`.
- Analysis view shows Confirmed, Unclear, Missing and source quote/evidence status.
- User can manually change a requirement classification.
- Questions view accepts answers and persists them in local browser storage.
- Risk view shows risks, missing information and contradictions.
- Project Brief can be generated, edited and downloaded as Markdown.
- Show a clear loading state and actionable error messages.
- No secret/API key is ever sent to the browser.
- If Gemini key is absent, demo mode is visibly labelled.
- Add basic backend tests and run them.
- Run `npm run build` and fix all build errors.
- Run `pytest` and fix all test errors.

## AI quality rules
- Do not fabricate source quotations.
- Only mark evidence VERIFIED when the quote is an exact substring of the referenced original sentence.
- Quote verification is not semantic verification; tell users human review is required.
- Keep user answers labelled USER_PROVIDED and separate from original request text.
- Treat detected risks as potential risks, not certain outcomes.
- Never claim that the brief is approved automatically.

## Do not add yet
- Login, billing, paid subscriptions, complicated database setup, or unnecessary integrations.
- Do not add fake metrics, fake testimonials, fake accuracy scores, or fabricated evaluation results.

## Recommended next enhancements after MVP passes
- Add a project-type checklist library (web app, mobile app, AI/ML, healthcare, e-commerce).
- Add a completeness score with transparent field weights.
- Add a side-by-side original-request/evidence viewer.
- Add PDF export and an evaluation page using a real labelled test set.
- Add persistent backend storage only after privacy and deployment requirements are decided.
