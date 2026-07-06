from app.services.comparison import _worst_risk_per_type, compare_documents


class TestWorstRiskPerType:
    def test_single_clause_per_type(self):
        clauses = [{"clause_type": "Termination", "risk_level": "high"}]
        assert _worst_risk_per_type(clauses) == {"Termination": "high"}

    def test_worst_risk_wins_when_type_repeats(self):
        clauses = [
            {"clause_type": "Termination", "risk_level": "low"},
            {"clause_type": "Termination", "risk_level": "high"},
            {"clause_type": "Termination", "risk_level": "medium"},
        ]
        assert _worst_risk_per_type(clauses) == {"Termination": "high"}

    def test_none_risk_level_treated_as_lowest(self):
        clauses = [
            {"clause_type": "Audit Rights", "risk_level": None},
            {"clause_type": "Audit Rights", "risk_level": "low"},
        ]
        assert _worst_risk_per_type(clauses) == {"Audit Rights": "low"}


class TestCompareDocuments:
    def test_shared_type_marked_both(self):
        clauses_a = [{"clause_type": "Termination", "risk_level": "high"}]
        clauses_b = [{"clause_type": "Termination", "risk_level": "high"}]
        result = compare_documents(clauses_a, clauses_b)
        assert len(result) == 1
        assert result[0].status == "both"
        assert result[0].risk_changed is False

    def test_risk_changed_true_when_levels_differ(self):
        clauses_a = [{"clause_type": "Termination", "risk_level": "high"}]
        clauses_b = [{"clause_type": "Termination", "risk_level": "medium"}]
        result = compare_documents(clauses_a, clauses_b)
        assert result[0].risk_a == "high"
        assert result[0].risk_b == "medium"
        assert result[0].risk_changed is True

    def test_only_in_a(self):
        clauses_a = [{"clause_type": "Insurance", "risk_level": "medium"}]
        clauses_b = []
        result = compare_documents(clauses_a, clauses_b)
        assert result[0].status == "only_in_a"
        assert result[0].risk_a == "medium"
        assert result[0].risk_b is None
        assert result[0].risk_changed is False

    def test_only_in_b(self):
        clauses_a = []
        clauses_b = [{"clause_type": "Insurance", "risk_level": "medium"}]
        result = compare_documents(clauses_a, clauses_b)
        assert result[0].status == "only_in_b"
        assert result[0].risk_a is None
        assert result[0].risk_b == "medium"

    def test_results_sorted_by_clause_type(self):
        clauses_a = [
            {"clause_type": "Termination", "risk_level": "high"},
            {"clause_type": "Audit Rights", "risk_level": "medium"},
        ]
        result = compare_documents(clauses_a, [])
        assert [r.clause_type for r in result] == ["Audit Rights", "Termination"]

    def test_empty_documents_produce_empty_comparison(self):
        assert compare_documents([], []) == []
