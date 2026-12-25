import os
import json
from dataclasses import dataclass
from typing import Optional
from .prompt import SYSTEM, build_user_prompt
from .research import ResearchBundle


@dataclass
class GeneratedEmail:
    prospect_email: str
    variant: str
    subject: str
    body: str
    reference: str
    model: str


def _stub_email(bundle: ResearchBundle, offer: dict, variant: str) -> dict:
    ref = bundle.references[0]
    intro = {
        "job_posting": "I saw your opening for",
        "blog_post": "I read your post",
        "news": "I saw the announcement",
    }.get(ref.kind, "I came across")
    ask = {
        "A": "Could I send a short example?",
        "B": "Would it help to see a sample integration?",
        "C": "Who on your team handles this today?",
    }[variant]
    return {
        "subject": ref.summary[:60],
        "body": (
            f"Hi {bundle.prospect.get('first_name', '')}, {intro} “{ref.summary}.” "
            f"{offer.get('one_liner', '').strip()} {ask}"
        ),
        "reference_used": ref.citation,
    }


def _claude_email(prompt: str, model: str) -> dict:
    from anthropic import Anthropic  # noqa: WPS433
    client = Anthropic()
    msg = client.messages.create(
        model=model, max_tokens=400, system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    text = msg.content[0].text.strip()
    s, e = text.find("{"), text.rfind("}")
    return json.loads(text[s:e + 1])


def generate(
    bundle: ResearchBundle,
    offer: dict,
    variants: list[str],
    model: Optional[str] = None,
    classify_fn=None,
) -> list[GeneratedEmail]:
    model = model or os.environ.get("LLM_MODEL", "claude-haiku-4-5-20251001")
    references = {
        ref.citation: ref for ref in bundle.references
        if isinstance(ref.summary, str) and ref.summary.strip()
        and isinstance(ref.kind, str) and ref.kind.strip()
    }
    if not references:
        return []
    bundle = ResearchBundle(prospect=bundle.prospect, references=list(references.values()))
    out: list[GeneratedEmail] = []
    for v in variants:
        prompt = build_user_prompt(offer, bundle, v)
        source = model
        if classify_fn is not None:
            d = classify_fn(prompt, model)
        elif os.environ.get("ANTHROPIC_API_KEY"):
            d = _claude_email(prompt, model)
        else:
            source = "offline-fixture"
            d = _stub_email(bundle, offer, v)
        if not isinstance(d, dict) or d.get("error"):
            continue
        if not all(isinstance(d.get(k), str) and d[k].strip()
                   for k in ("subject", "body", "reference_used")):
            continue
        # A plausible-sounding citation can still belong to a different prospect.
        ref = references.get(d["reference_used"])
        if ref is None or ref.summary.casefold() not in d["body"].casefold():
            continue
        out.append(GeneratedEmail(
            prospect_email=bundle.prospect.get("email", ""),
            variant=v,
            subject=d["subject"],
            body=d["body"],
            reference=ref.citation,
            model=source,
        ))
    return out
