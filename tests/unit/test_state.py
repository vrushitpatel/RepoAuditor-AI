"""Unit tests for state management helpers."""

import pytest
import time
from typing import Any, Dict

from app.agents.state import (
    WorkflowState,
    create_initial_workflow_state,
    update_state,
    add_review_finding,
    set_error,
    update_metadata,
    validate_workflow_state,
    validate_pr_data,
    validate_finding,
)


class TestCreateInitialWorkflowState:
    """Tests for create_initial_workflow_state function."""

    def test_creates_valid_state(self) -> None:
        """Test that initial state has all required fields."""
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=42,
        )

        assert state["pr_data"]["repo_name"] == "owner/repo"
        assert state["pr_data"]["pr_number"] == 42
        assert state["review_results"] == []
        assert state["current_step"] == "initialized"
        assert state["error"] is None
        assert "created_at" in state["metadata"]
        assert "updated_at" in state["metadata"]
        assert state["metadata"]["total_cost_usd"] == 0.0
        assert state["metadata"]["total_tokens"] == 0
        assert state["metadata"]["model_calls"] == 0

    def test_includes_diff_content(self) -> None:
        """Test that diff is included in state."""
        diff = "+ new line\n- old line"
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=1,
            diff=diff,
        )

        assert state["pr_data"]["diff"] == diff

    def test_includes_files_list(self) -> None:
        """Test that files list is included."""
        files = [{"filename": "test.py", "status": "modified"}]
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=1,
            files=files,
        )

        assert state["pr_data"]["files"] == files

    def test_default_files_is_empty_list(self) -> None:
        """Test that files defaults to empty list."""
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=1,
        )

        assert state["pr_data"]["files"] == []

    def test_includes_extra_pr_data(self) -> None:
        """Test that extra PR data is included via kwargs."""
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
            title="Test PR",
            author="testuser",
        )

        assert state["pr_data"]["installation_id"] == 12345
        assert state["pr_data"]["title"] == "Test PR"
        assert state["pr_data"]["author"] == "testuser"

    def test_state_passes_validation(self) -> None:
        """Test that created state passes validation."""
        state = create_initial_workflow_state(
            repo_name="owner/repo",
            pr_number=1,
        )

        is_valid, error = validate_workflow_state(state)
        assert is_valid is True
        assert error is None


class TestUpdateState:
    """Tests for update_state function."""

    def test_updates_field(self) -> None:
        """Test that fields are updated correctly."""
        state = create_initial_workflow_state("owner/repo", 1)
        new_state = update_state(state, current_step="analyzing")

        assert new_state["current_step"] == "analyzing"

    def test_original_state_unchanged(self) -> None:
        """Test that original state is not modified (immutability)."""
        state = create_initial_workflow_state("owner/repo", 1)
        original_step = state["current_step"]

        update_state(state, current_step="new_step")

        assert state["current_step"] == original_step

    def test_updates_timestamp(self) -> None:
        """Test that updated_at is refreshed on update."""
        state = create_initial_workflow_state("owner/repo", 1)
        original_time = state["metadata"]["updated_at"]

        # Small delay to ensure timestamp difference
        time.sleep(0.01)

        new_state = update_state(state, current_step="new")

        assert new_state["metadata"]["updated_at"] != original_time

    def test_deep_copy_for_nested_structures(self) -> None:
        """Test that nested structures are deep copied."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["pr_data"]["custom"] = {"nested": "value"}

        new_state = update_state(state, current_step="new")
        new_state["pr_data"]["custom"]["nested"] = "changed"

        # Original should be unchanged
        assert state["pr_data"]["custom"]["nested"] == "value"

    def test_updates_multiple_fields(self) -> None:
        """Test updating multiple fields at once."""
        state = create_initial_workflow_state("owner/repo", 1)

        new_state = update_state(
            state,
            current_step="completed",
            error="Something went wrong",
        )

        assert new_state["current_step"] == "completed"
        assert new_state["error"] == "Something went wrong"

    def test_ignores_invalid_fields(self) -> None:
        """Test that invalid field names are ignored."""
        state = create_initial_workflow_state("owner/repo", 1)

        new_state = update_state(state, invalid_field="value")

        assert "invalid_field" not in new_state


class TestAddReviewFinding:
    """Tests for add_review_finding function."""

    def test_adds_finding(self) -> None:
        """Test that finding is added to results."""
        state = create_initial_workflow_state("owner/repo", 1)
        finding = {
            "severity": "HIGH",
            "type": "security",
            "title": "SQL Injection",
            "description": "Vulnerable to SQL injection",
        }

        new_state = add_review_finding(state, finding)

        assert len(new_state["review_results"]) == 1
        assert new_state["review_results"][0]["severity"] == "HIGH"
        assert new_state["review_results"][0]["title"] == "SQL Injection"

    def test_original_state_unchanged(self) -> None:
        """Test that original state is not modified."""
        state = create_initial_workflow_state("owner/repo", 1)

        add_review_finding(state, {"severity": "LOW", "title": "Issue"})

        assert len(state["review_results"]) == 0

    def test_appends_multiple_findings(self) -> None:
        """Test that multiple findings can be added sequentially."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = add_review_finding(state, {"severity": "HIGH", "title": "Issue 1"})
        state = add_review_finding(state, {"severity": "LOW", "title": "Issue 2"})
        state = add_review_finding(state, {"severity": "MEDIUM", "title": "Issue 3"})

        assert len(state["review_results"]) == 3
        assert state["review_results"][0]["title"] == "Issue 1"
        assert state["review_results"][1]["title"] == "Issue 2"
        assert state["review_results"][2]["title"] == "Issue 3"

    def test_preserves_finding_structure(self) -> None:
        """Test that full finding structure is preserved."""
        state = create_initial_workflow_state("owner/repo", 1)
        finding = {
            "severity": "CRITICAL",
            "type": "security",
            "title": "Remote Code Execution",
            "description": "User input passed to eval()",
            "file": "app/main.py",
            "line": 42,
            "recommendation": "Never use eval with user input",
            "cwe": "CWE-94",
        }

        new_state = add_review_finding(state, finding)

        assert new_state["review_results"][0] == finding


class TestSetError:
    """Tests for set_error function."""

    def test_sets_error_message(self) -> None:
        """Test that error message is set correctly."""
        state = create_initial_workflow_state("owner/repo", 1)

        new_state = set_error(state, "Something went wrong")

        assert new_state["error"] == "Something went wrong"

    def test_sets_current_step_to_failed(self) -> None:
        """Test that current_step is set to 'failed'."""
        state = create_initial_workflow_state("owner/repo", 1)

        new_state = set_error(state, "Error occurred")

        assert new_state["current_step"] == "failed"

    def test_original_state_unchanged(self) -> None:
        """Test that original state is not modified."""
        state = create_initial_workflow_state("owner/repo", 1)

        set_error(state, "Error")

        assert state["error"] is None
        assert state["current_step"] == "initialized"

    def test_preserves_other_fields(self) -> None:
        """Test that other state fields are preserved."""
        state = create_initial_workflow_state("owner/repo", 1)
        state = add_review_finding(state, {"severity": "HIGH", "title": "Issue"})

        new_state = set_error(state, "Error")

        assert len(new_state["review_results"]) == 1
        assert new_state["pr_data"]["repo_name"] == "owner/repo"


class TestUpdateMetadata:
    """Tests for update_metadata function."""

    def test_accumulates_cost(self) -> None:
        """Test that cost is accumulated correctly."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = update_metadata(state, cost_usd=0.001)
        state = update_metadata(state, cost_usd=0.002)
        state = update_metadata(state, cost_usd=0.0005)

        assert abs(state["metadata"]["total_cost_usd"] - 0.0035) < 0.0001

    def test_accumulates_tokens(self) -> None:
        """Test that tokens are accumulated correctly."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = update_metadata(state, tokens=100)
        state = update_metadata(state, tokens=50)
        state = update_metadata(state, tokens=25)

        assert state["metadata"]["total_tokens"] == 175

    def test_increments_model_calls(self) -> None:
        """Test that model calls are counted correctly."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = update_metadata(state, model_call=True)
        state = update_metadata(state, model_call=True)
        state = update_metadata(state, model_call=True)

        assert state["metadata"]["model_calls"] == 3

    def test_model_call_false_does_not_increment(self) -> None:
        """Test that model_call=False doesn't increment."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = update_metadata(state, model_call=False)
        state = update_metadata(state, tokens=100)

        assert state["metadata"]["model_calls"] == 0

    def test_adds_extra_metadata(self) -> None:
        """Test that extra metadata fields are added."""
        state = create_initial_workflow_state("owner/repo", 1)

        state = update_metadata(
            state,
            custom_field="custom_value",
            model_name="gemini-2.5-flash",
            duration_seconds=1.5,
        )

        assert state["metadata"]["custom_field"] == "custom_value"
        assert state["metadata"]["model_name"] == "gemini-2.5-flash"
        assert state["metadata"]["duration_seconds"] == 1.5

    def test_original_state_unchanged(self) -> None:
        """Test that original state is not modified."""
        state = create_initial_workflow_state("owner/repo", 1)

        update_metadata(state, cost_usd=1.0, tokens=1000)

        assert state["metadata"]["total_cost_usd"] == 0.0
        assert state["metadata"]["total_tokens"] == 0

    def test_updates_timestamp(self) -> None:
        """Test that updated_at is refreshed."""
        state = create_initial_workflow_state("owner/repo", 1)
        original_time = state["metadata"]["updated_at"]

        time.sleep(0.01)
        new_state = update_metadata(state, tokens=10)

        assert new_state["metadata"]["updated_at"] != original_time


class TestValidateWorkflowState:
    """Tests for validate_workflow_state function."""

    def test_valid_state_passes(self) -> None:
        """Test that valid state passes validation."""
        state = create_initial_workflow_state("owner/repo", 1)

        is_valid, error = validate_workflow_state(state)

        assert is_valid is True
        assert error is None

    def test_missing_required_keys(self) -> None:
        """Test that missing required keys are detected."""
        state: Dict[str, Any] = {"pr_data": {"repo_name": "owner/repo", "pr_number": 1}}

        is_valid, error = validate_workflow_state(state)  # type: ignore

        assert is_valid is False
        assert error is not None
        assert "Missing required keys" in error

    def test_invalid_pr_data_type(self) -> None:
        """Test that invalid pr_data type is detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["pr_data"] = "not a dict"  # type: ignore

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "pr_data must be a dictionary" in error  # type: ignore

    def test_missing_pr_data_keys(self) -> None:
        """Test that missing pr_data keys are detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        del state["pr_data"]["repo_name"]

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "pr_data missing required keys" in error  # type: ignore

    def test_invalid_review_results_type(self) -> None:
        """Test that invalid review_results type is detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["review_results"] = "not a list"  # type: ignore

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "review_results must be a list" in error  # type: ignore

    def test_invalid_current_step_type(self) -> None:
        """Test that invalid current_step type is detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["current_step"] = 123  # type: ignore

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "current_step must be a string" in error  # type: ignore

    def test_invalid_error_type(self) -> None:
        """Test that invalid error type is detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["error"] = 123  # type: ignore

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "error must be None or a string" in error  # type: ignore

    def test_invalid_metadata_type(self) -> None:
        """Test that invalid metadata type is detected."""
        state = create_initial_workflow_state("owner/repo", 1)
        state["metadata"] = "not a dict"  # type: ignore

        is_valid, error = validate_workflow_state(state)

        assert is_valid is False
        assert "metadata must be a dictionary" in error  # type: ignore


class TestValidatePrData:
    """Tests for validate_pr_data function."""

    def test_valid_pr_data_passes(self) -> None:
        """Test that valid PR data passes validation."""
        pr_data = {"repo_name": "owner/repo", "pr_number": 1}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is True
        assert error is None

    def test_missing_repo_name(self) -> None:
        """Test that missing repo_name is detected."""
        pr_data = {"pr_number": 1}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "repo_name" in error  # type: ignore

    def test_missing_pr_number(self) -> None:
        """Test that missing pr_number is detected."""
        pr_data = {"repo_name": "owner/repo"}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "pr_number" in error  # type: ignore

    def test_invalid_repo_name_format(self) -> None:
        """Test that invalid repo_name format is detected."""
        pr_data = {"repo_name": "noslash", "pr_number": 1}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "owner/repo" in error  # type: ignore

    def test_invalid_pr_number_zero(self) -> None:
        """Test that pr_number=0 is invalid."""
        pr_data = {"repo_name": "owner/repo", "pr_number": 0}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "positive integer" in error  # type: ignore

    def test_invalid_pr_number_negative(self) -> None:
        """Test that negative pr_number is invalid."""
        pr_data = {"repo_name": "owner/repo", "pr_number": -5}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "positive integer" in error  # type: ignore

    def test_invalid_files_type(self) -> None:
        """Test that invalid files type is detected."""
        pr_data = {"repo_name": "owner/repo", "pr_number": 1, "files": "not a list"}

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is False
        assert "files must be a list" in error  # type: ignore

    def test_valid_with_files(self) -> None:
        """Test that valid pr_data with files passes."""
        pr_data = {
            "repo_name": "owner/repo",
            "pr_number": 1,
            "files": [{"filename": "test.py"}],
        }

        is_valid, error = validate_pr_data(pr_data)

        assert is_valid is True


class TestValidateFinding:
    """Tests for validate_finding function."""

    def test_valid_finding_passes(self) -> None:
        """Test that valid finding passes validation."""
        finding = {
            "severity": "HIGH",
            "type": "security",
            "title": "SQL Injection",
            "description": "User input in query",
        }

        is_valid, error = validate_finding(finding)

        assert is_valid is True

    def test_finding_must_be_dict(self) -> None:
        """Test that non-dict finding is rejected."""
        is_valid, error = validate_finding("not a dict")  # type: ignore

        assert is_valid is False
        assert "dictionary" in error  # type: ignore

    def test_invalid_severity_level(self) -> None:
        """Test that invalid severity is rejected."""
        finding = {"severity": "INVALID", "title": "Issue"}

        is_valid, error = validate_finding(finding)

        assert is_valid is False
        assert "Invalid severity" in error  # type: ignore

    def test_all_valid_severity_levels(self) -> None:
        """Test that all valid severity levels are accepted."""
        for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
            finding = {"severity": severity, "title": "Issue"}

            is_valid, error = validate_finding(finding)

            assert is_valid is True, f"Severity {severity} should be valid"

    def test_minimal_finding_passes(self) -> None:
        """Test that finding with minimal fields passes."""
        finding = {"title": "Issue"}

        is_valid, error = validate_finding(finding)

        assert is_valid is True
