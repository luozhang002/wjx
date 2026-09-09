import pytest
from pydantic import ValidationError

from app.models import AbaResearchRequest, HumanReviewRequest, KeywordMinerRequest, RunRequest


def test_asin_is_normalized() -> None:
    request = RunRequest(asin=" b07z82895w ")
    assert request.asin == "B07Z82895W"


def test_invalid_asin_is_rejected() -> None:
    with pytest.raises(ValidationError, match="10 位"):
        RunRequest(asin="B07")


def test_keyword_miner_request_normalizes_seed_keyword() -> None:
    request = KeywordMinerRequest(keyword="  phone   stand  ")

    assert request.keyword == "phone stand"
    assert request.max_keywords == 50


def test_aba_research_request_normalizes_keyword() -> None:
    request = AbaResearchRequest(query="  phone   stand  ", query_type="keyword")

    assert request.query == "phone stand"
    assert request.max_keywords == 50


def test_aba_research_request_normalizes_asin() -> None:
    request = AbaResearchRequest(query=" b06xztz7gb ", query_type="asin")

    assert request.query == "B06XZTZ7GB"


def test_aba_research_request_rejects_invalid_asin() -> None:
    with pytest.raises(ValidationError, match="10 位 ASIN"):
        AbaResearchRequest(query="B06", query_type="asin")


def test_human_review_normalizes_comment() -> None:
    review = HumanReviewRequest(action="approve", comment="  先执行高意向词  ")
    assert review.comment == "先执行高意向词"


def test_revision_requires_human_comment() -> None:
    with pytest.raises(ValidationError, match="必须填写人工意见"):
        HumanReviewRequest(action="revise", comment="   ")
