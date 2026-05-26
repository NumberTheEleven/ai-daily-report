import json
from unittest.mock import patch, MagicMock
from collectors.base import BaseCollector, CollectorResult


class FakeCollector(BaseCollector):
    def collect(self, target_date=None):
        return CollectorResult(
            source="fake",
            items=[{"name": "test", "url": "https://example.com"}],
            errors=[]
        )


def test_collector_result_to_dict():
    result = CollectorResult(
        source="test_source",
        items=[{"a": 1}, {"b": 2}],
        errors=["err1"]
    )
    d = result.to_dict()
    assert d["source"] == "test_source"
    assert len(d["items"]) == 2
    assert d["errors"] == ["err1"]


def test_collector_result_serialization():
    result = CollectorResult(
        source="test",
        items=[{"name": "foo"}],
        errors=[]
    )
    json_str = json.dumps(result.to_dict())
    assert "test" in json_str


def test_base_collector_run_success():
    collector = FakeCollector()
    result = collector.run()
    assert result.source == "fake"
    assert len(result.items) == 1
    assert result.errors == []


def test_base_collector_run_with_date():
    from datetime import date
    collector = FakeCollector()
    result = collector.run(target_date=date(2026, 5, 20))
    assert result.source == "fake"


def test_base_collector_run_handles_exception():
    class FailCollector(BaseCollector):
        def collect(self, target_date=None):
            raise RuntimeError("API down")

    collector = FailCollector()
    result = collector.run()
    assert result.source == "FailCollector"
    assert len(result.items) == 0
    assert len(result.errors) == 1
    assert "API down" in result.errors[0]
