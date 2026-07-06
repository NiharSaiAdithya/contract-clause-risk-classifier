import pytest

from app.services import recommendation


@pytest.fixture(autouse=True)
def reset_client_cache():
    """The module caches its Groq client in module-level globals (_client/_client_checked) so it's
    only constructed once per process -- reset that cache before each test so tests don't leak
    state into each other via import order."""
    recommendation._client = None
    recommendation._client_checked = False
    yield
    recommendation._client = None
    recommendation._client_checked = False


class FakeClient:
    """Minimal stand-in for the Groq SDK client, shaped just enough to satisfy
    `client.chat.completions.create(...)` -- either returning a canned response or raising,
    depending on what the test needs."""

    def __init__(self, content=None, raises=None):
        self._content = content
        self._raises = raises
        self.chat = self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        if self._raises is not None:
            raise self._raises
        message = type("Message", (), {"content": self._content})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def _install_fake_client(content=None, raises=None):
    recommendation._client = FakeClient(content=content, raises=raises)
    recommendation._client_checked = True


class TestBuildPrompt:
    def test_generic_reason_gets_honesty_guidance(self):
        prompt = recommendation._build_prompt(
            "Audit Rights", "medium", recommendation.GENERIC_REASON_MARKER + " -- flagged.", "some clause text"
        )
        assert "do not invent specific legal analysis" in prompt.lower()

    def test_bespoke_reason_gets_specific_guidance(self):
        prompt = recommendation._build_prompt(
            "Termination", "high", "Termination right exists with explicit 'without notice' language.", "some clause text"
        )
        assert "give specific, practical advice" in prompt.lower()

    def test_prompt_includes_key_fields(self):
        prompt = recommendation._build_prompt("Termination", "high", "some reason", "some clause text")
        assert "Termination" in prompt
        assert "high" in prompt
        assert "some reason" in prompt
        assert "some clause text" in prompt

    def test_excerpt_is_truncated_to_500_chars(self):
        long_text = "x" * 1000
        prompt = recommendation._build_prompt("Termination", "high", "some reason", long_text)
        assert "x" * 500 in prompt
        assert "x" * 501 not in prompt


class TestGenerateRecommendation:
    def test_returns_none_when_risk_level_is_none(self):
        assert recommendation.generate_recommendation("Other", None, None, "text") is None

    def test_returns_none_when_risk_reason_is_none(self):
        assert recommendation.generate_recommendation("Termination", "high", None, "text") is None

    def test_returns_none_when_no_api_key_configured(self, monkeypatch):
        monkeypatch.setattr(recommendation.settings, "groq_api_key", None)
        result = recommendation.generate_recommendation("Termination", "high", "some reason", "text")
        assert result is None

    def test_returns_none_when_groq_client_raises(self):
        _install_fake_client(raises=RuntimeError("rate limited"))
        result = recommendation.generate_recommendation("Termination", "high", "some reason", "text")
        assert result is None

    def test_returns_stripped_text_on_success(self):
        _install_fake_client(content="  Review the notice period.  ")
        result = recommendation.generate_recommendation("Termination", "high", "some reason", "text")
        assert result == "Review the notice period."

    def test_returns_none_on_blank_response(self):
        _install_fake_client(content="   ")
        result = recommendation.generate_recommendation("Termination", "high", "some reason", "text")
        assert result is None

    def test_returns_none_on_none_content(self):
        _install_fake_client(content=None)
        result = recommendation.generate_recommendation("Termination", "high", "some reason", "text")
        assert result is None
