# personalized-outbound-engine

Generate outbound email drafts from fixture research signals supplied in a CSV. The offline demo writes sample variants locally. An optional Claude integration can draft from those same inputs.

> **Status:** the Claude generation step, the prompt rules and the sequencer exports are real. The research fetchers are stubs: they read sample signals from the prospects CSV instead of fetching RSS feeds, careers pages or news. Live fetchers (feedparser for blogs, SEC EDGAR for 10-K excerpts) are next.

## The GTM problem this solves

"Personalized at scale" is the most lied-about phrase in B2B sales. In practice it means a `{{first_name}}` token and a sentence that could apply to any company in the ICP. Real personalization — the kind that opens replies — requires a research step. This engine makes the research step a function call. Reps don't write per-prospect emails; they review and edit them.

## Quick start

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
unset ANTHROPIC_API_KEY  # use local sample drafts
python -m outbound.cli generate \
  --prospects data/prospects.csv \
  --offer offers/series_b_devtools.yaml \
  --variants 3 \
  --out emails.csv
```

The offline command produces nine rows, three labels per prospect. The fixture repeats a template so you can check the export format without making API calls. The first row is shown below.

```csv
prospect_email,variant,subject,body,reference,model
sara@notion.so,A,Re: Sales Engineer,Hi Sara — saw sales engineer. We help teams like yours ship outbound at scale. Open to a 15-min look at how Acme Co handled this?,job_posting:Sales Engineer,offline-fixture
```

## Architecture

```mermaid
flowchart LR
    A[Prospects CSV] --> B[Research fetcher]
    B --> C[News + jobs + blog<br/>recent funding]
    C --> D[Personalization prompt]
    E[Offer YAML<br/>value prop, proof]
    E --> D
    D --> F[Claude]
    F --> G[3 variants per prospect]
    G --> H[Sequencer-format export]
```

## Design choices

**Research is opt-in per source.** Calling out to ten APIs per prospect gets expensive fast. The fetcher reads a `sources:` list from the offer YAML and only calls those. Default is `[blog_rss, jobs_page, news]`, all of which are scrape-friendly.

**The prompt requires a concrete reference.** The system prompt forbids vague "loved your post about company culture" lines and requires a quoted phrase or a specific fact ("the SE role you posted last Tuesday"). The model declines to generate if research is empty rather than make something up.

**Three variants, not one.** A/B/C testing is built into the workflow because no single voice wins. The variants vary in tone (tight · conversational · question-led), not just wording.

**Mock mode for evaluators.** With no `ANTHROPIC_API_KEY` the engine generates deterministic stub emails so the pipeline runs end-to-end. Useful for CI and for someone reading the repo to evaluate the structure.

## Layout

```
src/outbound/
  research.py        Research fetchers (stubbed: blog RSS, jobs, news)
  prompt.py          System prompt + variant style guide
  generate.py        Generation orchestrator
  exporters.py       Apollo / Smartlead / Outreach CSV formats
  cli.py
offers/
  series_b_devtools.yaml   Sample offer with proof points + sources
data/
  prospects.csv
```

MIT.
