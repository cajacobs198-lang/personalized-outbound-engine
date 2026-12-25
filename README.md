# Personalized outbound drafts

Would this opening line still make sense if you sent it to someone else? A rep reviewing an email should be able to point to the specific fact that prompted it.

In this demo, Sara’s company is hiring an **Email Infrastructure Engineer**. The offer is a single API for product notifications and marketing campaigns. Here is the first draft from the offline example.

> Hi Sara, I saw your opening for “Email Infrastructure Engineer.” We help teams send product notifications and marketing campaigns through one API. Could I send a short example?

The generic CSV records `job_posting:Email Infrastructure Engineer` alongside the draft. All sample companies, contacts and research signals are fictional. The tool only writes drafts to disk.

## Try it offline

Use Python 3.11 or newer in a virtual environment.

```bash
python -m pip install -r requirements.txt -e .
unset ANTHROPIC_API_KEY
python -m outbound.cli generate \
  --prospects data/prospects.csv \
  --offer offers/series_b_devtools.yaml \
  --variants 3 \
  --out emails.csv
```

The [three sample prospects](data/prospects.csv) have one signal each. The example produces nine rows. Offline variants share the same opening and offer but vary the ask. Use the generic export for review because it includes the reference and model. The optional `--format apollo` and `--format smartlead` exports omit those columns.

## What can reach the export?

| Research or draft | Decision |
| --- | --- |
| No usable source for a prospect | Skip before calling a model. |
| A job title belonging to a different prospect | Reject the draft if the reference is missing from the current prospect’s research. |
| A valid citation attached to a generic body | Reject the draft if the body omits the cited title or headline. |
| A matching citation, the source phrase and a nonempty subject | Keep the draft for a rep to review. |

The [generator](src/outbound/generate.py) checks each variant independently. A matching phrase can still appear in a misleading sentence. The rep needs to verify the source, the claim and whether the offer is relevant. See the [regression tests](tests/test_generate.py).

## Research and optional generation

The [offer file](offers/series_b_devtools.yaml) chooses which columns to read. The [research module](src/outbound/research.py) reads supplied job postings, blog titles and news from the CSV. It does no live research.

To use Claude, set `ANTHROPIC_API_KEY`. The [prompt](src/outbound/prompt.py) includes the prospect’s name, role, company, research and offer. Use only material approved for that service. The same citation checks apply in both modes.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

[MIT license](LICENSE)
