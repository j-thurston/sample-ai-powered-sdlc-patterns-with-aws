"""Tests for AI-DLC MCP Server v2."""

import asyncio
import json
import tempfile
from pathlib import Path
import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from aidlc_mcp.tools.lifecycle import aidlc_init, aidlc_next, aidlc_set_phase_status
from aidlc_mcp.tools.gates import aidlc_request_approval, aidlc_resolve_approval
from aidlc_mcp.tools.instructions import aidlc_phase_instructions
from aidlc_mcp.tools.artifacts import aidlc_write_artifact, aidlc_read_artifact, aidlc_list_artifacts, aidlc_record_decision
from aidlc_mcp.tools.verify import aidlc_verify
from aidlc_mcp.tools.integration import aidlc_integrate_code, aidlc_rollback
from aidlc_mcp.blocks.tools import blocks_discover, blocks_recommend, blocks_spec
from aidlc_mcp.state import StateManager
from aidlc_mcp.phases.engine import PhaseEngine, TransitionError
from aidlc_mcp.detection.scope import detect_scope


@pytest.fixture
def project(tmp_path):
    """Create a fresh project directory."""
    return str(tmp_path)


@pytest.fixture
def initialized_project(project):
    """Project with aidlc_init already called."""
    asyncio.get_event_loop().run_until_complete(
        aidlc_init({"projectPath": project, "intent": "build a task management API"})
    )
    return project


class TestLifecycle:
    def test_init_greenfield(self, project):
        r = asyncio.get_event_loop().run_until_complete(aidlc_init({"projectPath": project, "intent": "build a REST API"}))
        assert "Initialized" in r[0].text
        assert "greenfield" in r[0].text
        sm = StateManager(project)
        assert sm.read_manifest() is not None
        assert sm.read_state() is not None

    def test_init_detects_scope_fix(self, project):
        # Create a file so it's brownfield
        (Path(project) / "main.py").write_text("print('hello')")
        r = asyncio.get_event_loop().run_until_complete(aidlc_init({"projectPath": project, "intent": "fix typo in readme"}))
        assert "fix" in r[0].text

    def test_next(self, initialized_project):
        r = asyncio.get_event_loop().run_until_complete(aidlc_next({"projectPath": initialized_project}))
        assert "Phase:" in r[0].text

    def test_set_phase_status(self, initialized_project):
        r = asyncio.get_event_loop().run_until_complete(
            aidlc_set_phase_status({"projectPath": initialized_project, "phase": "analyze", "status": "completed"})
        )
        assert "completed" in r[0].text

    def test_invalid_transition(self, initialized_project):
        # Can't jump to integrate without completing intermediate phases
        r = asyncio.get_event_loop().run_until_complete(
            aidlc_set_phase_status({"projectPath": initialized_project, "phase": "integrate", "status": "in_progress"})
        )
        assert "INVALID_TRANSITION" in r[0].text


class TestGates:
    def test_gate_blocks_transition(self, initialized_project):
        loop = asyncio.get_event_loop()
        # Start plan phase
        loop.run_until_complete(aidlc_set_phase_status({"projectPath": initialized_project, "phase": "analyze", "status": "completed"}))
        loop.run_until_complete(aidlc_set_phase_status({"projectPath": initialized_project, "phase": "plan", "status": "in_progress"}))

        # Request approval
        loop.run_until_complete(aidlc_request_approval({
            "projectPath": initialized_project, "phase": "plan",
            "title": "Test Gate", "deliverables": ["plan.md"], "proposedActions": ["build"]
        }))

        # Try to complete - should be blocked
        r = loop.run_until_complete(aidlc_set_phase_status({"projectPath": initialized_project, "phase": "plan", "status": "completed"}))
        assert "GATE_PENDING" in r[0].text

        # Resolve and retry
        loop.run_until_complete(aidlc_resolve_approval({"projectPath": initialized_project, "resolution": "approved"}))
        r = loop.run_until_complete(aidlc_set_phase_status({"projectPath": initialized_project, "phase": "plan", "status": "completed"}))
        assert "completed" in r[0].text


class TestArtifacts:
    def test_write_and_read(self, initialized_project):
        loop = asyncio.get_event_loop()
        loop.run_until_complete(aidlc_write_artifact({
            "projectPath": initialized_project, "name": "plan.md",
            "content": "# Plan\nBuild stuff", "phase": "plan", "type": "plan"
        }))
        r = loop.run_until_complete(aidlc_read_artifact({"projectPath": initialized_project, "name": "plan.md"}))
        data = json.loads(r[0].text)
        assert "Build stuff" in data["content"]
        assert data["metadata"]["version"] == 1

    def test_list(self, initialized_project):
        loop = asyncio.get_event_loop()
        loop.run_until_complete(aidlc_write_artifact({
            "projectPath": initialized_project, "name": "arch.md",
            "content": "# Arch", "phase": "design", "type": "design"
        }))
        r = loop.run_until_complete(aidlc_list_artifacts({"projectPath": initialized_project}))
        assert "arch.md" in r[0].text

    def test_record_decision(self, initialized_project):
        loop = asyncio.get_event_loop()
        r = loop.run_until_complete(aidlc_record_decision({
            "projectPath": initialized_project, "title": "Use Postgres",
            "decision": "PostgreSQL for primary store", "rationale": "Best fit for relational data",
            "alternatives": ["DynamoDB", "MongoDB"], "phase": "design"
        }))
        assert "001-use-postgres" in r[0].text


class TestBlocks:
    def test_discover(self):
        r = asyncio.get_event_loop().run_until_complete(blocks_discover({}))
        data = json.loads(r[0].text)
        assert data["totalCount"] == 9

    def test_recommend(self):
        r = asyncio.get_event_loop().run_until_complete(blocks_recommend({"requirements": "user authentication and session storage"}))
        data = json.loads(r[0].text)
        names = [b["block"] for b in data["recommended"]]
        assert "AuthBasic" in names

    def test_spec(self):
        r = asyncio.get_event_loop().run_until_complete(blocks_spec({"block": "KVStore"}))
        data = json.loads(r[0].text)
        assert "get" in data["api"]


class TestScopeDetection:
    def test_fix_scope(self):
        assert detect_scope("fix the typo in readme", False) == "fix"

    def test_full_scope_greenfield(self):
        assert detect_scope("build an app", True) == "full"

    def test_small_scope(self):
        assert detect_scope("add a button", False) == "small"

    def test_standard_scope(self):
        assert detect_scope("implement a new user authentication system with MFA support and password recovery flow and integration with external identity providers", False) == "standard"


class TestPhaseEngine:
    def test_gate_pending_blocks(self):
        from aidlc_mcp.state.models import Manifest, PhaseState, Gate
        engine = PhaseEngine()
        manifest = Manifest(feature_id="test", project_type="greenfield", scope="standard", phases=["analyze", "plan", "design", "build", "verify", "integrate"])
        state = PhaseState(current_phase="plan", status="in_progress", pending_gate=Gate(gate_id="g1", phase="plan", title="Test"))
        with pytest.raises(TransitionError) as exc_info:
            engine.validate_transition(manifest, state, "plan", "completed")
        assert exc_info.value.code == "GATE_PENDING"
