import pytest
from uuid import uuid4

from prome.skills.failure_classifier import FailureClassifier
from prome.foundation.schemas import ExecutionLog, Action, FailureMode, State


class TestFailureClassifier:
    @pytest.fixture
    def classifier(self):
        return FailureClassifier(memory=None)

    def test_precondition_failure(self, classifier):
        error = "Target not found: button_submit"
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta=error,
            actual_feedback={"success": False},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.PRECONDITION_UNMET
        assert conf >= 0.8

    def test_skill_bug_attribute_error(self, classifier):
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta="AttributeError: 'NoneType' object has no attribute 'click'",
            actual_feedback={"success": False, "exception_type": "AttributeError"},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.SKILL_BUG

    def test_external_disturbance_timeout(self, classifier):
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta="TimeoutError: connection timed out",
            actual_feedback={"success": False, "exception_type": "TimeoutError"},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.EXTERNAL_DISTURBANCE
