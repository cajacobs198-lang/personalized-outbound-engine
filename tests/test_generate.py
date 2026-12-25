from unittest.mock import Mock

import pytest

from outbound.research import ResearchBundle, Reference
from outbound.generate import generate
from outbound.prompt import build_user_prompt

OFFER = {"one_liner": "We help X.", "proof_points": ["a", "b"], "sources": []}


def _stub_classifier(prompt, model):
    return {
        "subject": "Re: thing",
        "body": "I saw your Sales Engineer posting. Open to 15 min?",
        "reference_used": "job_posting:Sales Engineer",
    }


def test_generate_returns_one_per_variant():
    bundle = ResearchBundle(
        prospect={"email": "a@b.com", "first_name": "Sara", "company": "Notion"},
        references=[Reference(kind="job_posting", summary="Sales Engineer")],
    )
    out = generate(bundle, OFFER, ["A", "B", "C"], classify_fn=_stub_classifier)
    assert len(out) == 3
    assert {e.variant for e in out} == {"A", "B", "C"}
    for e in out:
        assert e.prospect_email == "a@b.com"


@pytest.mark.parametrize("refs", [[], [Reference("job_posting", "  ")]])
def test_no_research_means_no_model_call(refs):
    classifier = Mock(side_effect=AssertionError("model should not be called"))
    bundle = ResearchBundle(prospect={"email": "rep@example.com"}, references=refs)
    assert generate(bundle, OFFER, ["A", "B"], classify_fn=classifier) == []
    classifier.assert_not_called()


@pytest.mark.parametrize("override", [
    {"reference_used": "news:New office"},
    {"reference_used": None},
    {"reference_used": ["job_posting:Sales Engineer"]},
    {"body": "Congratulations on the funding round!"},
    {"subject": "  "},
    {"error": "insufficient research"},
])
def test_unusable_drafts_never_reach_export(override):
    bundle = ResearchBundle(prospect={}, references=[Reference("job_posting", "Sales Engineer")])
    answer = {**_stub_classifier("", ""), **override}
    assert generate(bundle, OFFER, ["A"], classify_fn=Mock(return_value=answer)) == []


def test_reference_is_checked_per_prospect_and_variant():
    job = Reference("job_posting", "Sales Engineer")
    other = Reference("job_posting", "Product Designer")
    valid = _stub_classifier("", "")
    replies = Mock(side_effect=[valid, {**valid, "reference_used": other.citation}, valid])
    drafts = generate(ResearchBundle({}, [job]), OFFER, ["A", "B"], classify_fn=replies)
    assert [(d.variant, d.reference) for d in drafts] == [("A", job.citation)]
    assert generate(ResearchBundle({}, [other]), OFFER, ["A"], classify_fn=replies) == []


def test_prompt_includes_research():
    bundle = ResearchBundle(
        prospect={"first_name": "Sara", "company": "Notion"},
        references=[Reference(kind="job_posting", summary="Sales Engineer")],
    )
    prompt = build_user_prompt(OFFER, bundle, "A")
    assert "citation: job_posting:Sales Engineer" in prompt
    assert "Sara" in prompt


def test_offline_draft_identifies_fixture_source(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    bundle = ResearchBundle(
        prospect={"email": "rep@example.com", "first_name": "Sara", "company": "Example"},
        references=[Reference(kind="job_posting", summary="Sales Engineer")],
    )
    assert generate(bundle, OFFER, ["A"])[0].model == "offline-fixture"
