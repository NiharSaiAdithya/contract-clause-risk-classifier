from risk_rules import (
    reason_for_risk,
    score_auto_renewal,
    score_generic_presence,
    score_governing_law,
    score_limitation_of_liability,
    score_risk_for_inference,
    score_termination,
)


class TestScoreTermination:
    def test_no_termination_right_is_low(self):
        assert score_termination("some text", "No") == "low"

    def test_explicit_without_notice_is_high(self):
        assert score_termination("may terminate without prior notice", "Yes") == "high"
        assert score_termination("may terminate with no notice at all", "Yes") == "high"

    def test_notice_period_mentioned_is_medium(self):
        assert score_termination("may terminate upon 60 days notice", "Yes") == "medium"

    def test_notice_days_without_word_notice_is_medium(self):
        assert score_termination("may terminate after 30 calendar days", "Yes") == "medium"

    def test_silent_on_notice_is_high(self):
        assert score_termination("either party may terminate this agreement", "Yes") == "high"


class TestScoreAutoRenewal:
    def test_no_renewal_is_low(self):
        assert score_auto_renewal("some text", "No", "") == "low"
        assert score_auto_renewal("some text", "", "") == "low"

    def test_long_notice_is_low(self):
        assert score_auto_renewal("renews annually", "Yes", "90 days notice") == "low"

    def test_medium_notice_is_medium(self):
        assert score_auto_renewal("renews annually", "Yes", "45 days notice") == "medium"

    def test_short_notice_is_high(self):
        assert score_auto_renewal("renews annually", "Yes", "10 days notice") == "high"

    def test_no_notice_period_specified_is_high(self):
        assert score_auto_renewal("renews annually", "Yes", "") == "high"

    def test_falls_back_to_renewal_text_for_days(self):
        assert score_auto_renewal("renews with 60 days notice", "Yes", "") == "low"


class TestScoreGoverningLaw:
    def test_established_jurisdiction_is_low(self):
        assert score_governing_law("governed by the laws of Delaware") == "low"
        assert score_governing_law("Governed by the laws of the State of New York") == "low"

    def test_other_jurisdiction_is_medium(self):
        assert score_governing_law("governed by the laws of Elbonia") == "medium"

    def test_empty_is_high(self):
        assert score_governing_law("") == "high"
        assert score_governing_law(None) == "high"


class TestScoreLimitationOfLiability:
    def test_explicitly_uncapped_is_high(self):
        assert score_limitation_of_liability("any text", uncapped_answer="Yes") == "high"

    def test_cap_language_in_text_is_low(self):
        assert score_limitation_of_liability("liability shall not exceed fees paid") == "low"
        assert score_limitation_of_liability("maximum aggregate liability is capped at $100") == "low"

    def test_cap_answer_yes_is_low(self):
        assert score_limitation_of_liability("no relevant language", cap_answer="Yes") == "low"

    def test_ambiguous_is_medium(self):
        assert score_limitation_of_liability("no relevant language here") == "medium"


def test_score_generic_presence_is_always_medium():
    assert score_generic_presence() == "medium"


class TestScoreRiskForInference:
    def test_dispatches_to_bespoke_rules(self):
        assert score_risk_for_inference("Termination", "may terminate without notice") == "high"
        assert score_risk_for_inference("Governing Law", "governed by Delaware law") == "low"

    def test_generic_category_is_medium(self):
        assert score_risk_for_inference("Audit Rights", "any clause text") == "medium"

    def test_other_label_returns_none(self):
        assert score_risk_for_inference("Other", "any clause text") is None

    def test_unknown_category_returns_none(self):
        assert score_risk_for_inference("Not A Real Category", "any clause text") is None


class TestReasonForRisk:
    def test_termination_without_notice_reason(self):
        reason = reason_for_risk("Termination", "may terminate without prior notice")
        assert "without notice" in reason.lower()

    def test_termination_with_notice_reason(self):
        reason = reason_for_risk("Termination", "may terminate upon 60 days notice")
        assert "notice period" in reason.lower()

    def test_auto_renewal_reason_includes_day_count(self):
        reason = reason_for_risk("Auto-Renewal", "renews with 90 days notice")
        assert "90-day" in reason

    def test_governing_law_established_jurisdiction_reason(self):
        reason = reason_for_risk("Governing Law", "governed by Delaware law")
        assert "well-established" in reason.lower()

    def test_limitation_of_liability_cap_present_reason(self):
        reason = reason_for_risk("Limitation of Liability", "liability shall not exceed fees paid")
        assert "cap" in reason.lower()

    def test_generic_category_reason_is_honest_placeholder(self):
        reason = reason_for_risk("Audit Rights", "any clause text")
        assert "no bespoke risk rule" in reason.lower()

    def test_other_label_reason(self):
        assert reason_for_risk("Other", "any clause text") == "Not a recognized clause type."
