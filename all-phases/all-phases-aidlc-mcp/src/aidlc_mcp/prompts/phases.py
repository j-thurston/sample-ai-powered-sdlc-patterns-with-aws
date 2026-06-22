"""Phase instruction templates — ONE FILE to customize all phase prompts.

Edit PHASE_TEMPLATES to change how the AI agent is instructed at each phase.
Each template receives context variables via str.format_map().

Available variables:
  {project_type}   - "greenfield" or "brownfield"
  {languages}      - comma-separated detected languages
  {frameworks}     - comma-separated detected frameworks
  {scope}          - "fix", "small", "standard", "full"
  {blocks_available} - True/False whether AWS Blocks are detected/applicable
  {feature_id}     - feature slug
"""

PHASE_TEMPLATES: dict[str, dict] = {
    "analyze": {
        "objective": "Understand the project context and confirm scope",
        "instructions": """Analyze the project at the given path:
1. Confirm the detected project type ({project_type}), languages ({languages}), and frameworks ({frameworks}).
2. Review the intent and confirm the detected scope ({scope}) is appropriate.
3. If brownfield: identify existing patterns, conventions, and architecture.
4. If scope needs adjustment, explain why and use aidlc_set_phase_status to proceed.

This phase is automatic for 'fix' scope — proceed directly to build.""",
        "required_outputs": ["Scope confirmation or adjustment"],
        "quality_criteria": ["Project context understood", "Scope validated"],
        "tools": ["aidlc_set_phase_status"],
    },
    "plan": {
        "objective": "Define what to build: requirements, scope, acceptance criteria",
        "instructions": """Create a plan for the work:
1. Break down the intent into concrete requirements.
2. Define acceptance criteria for each requirement.
3. Identify any unknowns or decisions needed.
4. Ask at most ONE round of clarifying questions if needed.
5. Write the plan using aidlc_write_artifact with type="plan".
6. Request approval via aidlc_request_approval before proceeding.

Keep it concise. No multi-page specs — focus on what's being built and how you'll know it's done.""",
        "required_outputs": ["plan.md artifact with requirements and acceptance criteria"],
        "quality_criteria": ["Requirements are specific and testable", "Scope is bounded", "No open questions remain"],
        "tools": ["aidlc_write_artifact", "aidlc_request_approval"],
    },
    "design": {
        "objective": "Define the architecture and technical approach",
        "instructions": """Design the technical solution:
1. Define the architecture: components, data flow, interfaces.
2. Choose technologies and patterns appropriate to the project ({languages}, {frameworks}).
3. Define data models and API contracts if applicable.
4. Record key decisions using aidlc_record_decision.
5. If blocks_available: check blocks_recommend for infrastructure needs.
6. Write design using aidlc_write_artifact with type="design".
7. Request approval via aidlc_request_approval.

Focus on decisions that affect implementation. Skip obvious patterns.""",
        "required_outputs": ["architecture.md artifact"],
        "quality_criteria": ["All components identified", "Data flow clear", "Key decisions recorded"],
        "tools": ["aidlc_write_artifact", "aidlc_record_decision", "blocks_recommend", "aidlc_request_approval"],
    },
    "build": {
        "objective": "Implement the solution: code + tests",
        "instructions": """Build the implementation:
1. Follow the plan and design artifacts.
2. Write code in .aidlc/staging/ for later integration.
3. Write tests alongside the implementation.
4. If blocks_available: use blocks_scaffold for Block initialization code.
5. Keep commits logical and incremental.

Write production-quality code. Include error handling, input validation, and documentation.""",
        "required_outputs": ["Implementation code in staging/", "Tests for all new code"],
        "quality_criteria": ["Code follows project conventions ({languages})", "Tests pass", "No TODO/FIXME left unresolved"],
        "tools": ["aidlc_write_artifact", "blocks_scaffold", "blocks_spec"],
    },
    "verify": {
        "objective": "Validate the implementation meets quality criteria",
        "instructions": """Verify the build:
1. Run aidlc_verify to check structure, tests, imports, naming.
2. Run the project's test suite if available.
3. Fix any issues found.
4. Generate a diff summary using aidlc_diff_summary.

If all checks pass, proceed to integrate. If issues exist, fix them first.""",
        "required_outputs": ["All verify checks passing", "Test suite green"],
        "quality_criteria": ["No structural issues", "Tests pass", "No broken imports"],
        "tools": ["aidlc_verify", "aidlc_diff_summary", "aidlc_set_phase_status"],
    },
    "integrate": {
        "objective": "Move staged code into the main project structure",
        "instructions": """Integrate the implementation:
1. Run aidlc_integrate_code with dryRun=true to preview.
2. Review the operations list with the human.
3. Request approval via aidlc_request_approval.
4. On approval, run aidlc_integrate_code to execute.

If anything goes wrong, use aidlc_rollback with the rollbackId.""",
        "required_outputs": ["Code integrated into project", "Integration logged"],
        "quality_criteria": ["All files placed correctly", "No conflicts", "Project still builds"],
        "tools": ["aidlc_integrate_code", "aidlc_rollback", "aidlc_request_approval"],
    },
    "deploy": {
        "objective": "Configure infrastructure and deployment",
        "instructions": """Set up deployment:
1. Define infrastructure requirements.
2. If blocks_available: Blocks handle infra automatically via CDK — verify with blocks_dev_status.
3. Otherwise: create deployment configuration (IaC, CI/CD, env config).
4. Write deployment artifacts using aidlc_write_artifact with type="runbook".
5. Request approval before deploying.

This phase is skipped for libraries, CLIs, or projects without infrastructure needs.""",
        "required_outputs": ["Deployment configuration or runbook"],
        "quality_criteria": ["Infrastructure defined", "Deploy is reproducible", "Secrets handled securely"],
        "tools": ["aidlc_write_artifact", "blocks_dev_status", "aidlc_request_approval"],
    },
    "validate": {
        "objective": "Confirm the deployed system is working",
        "instructions": """Validate the deployment:
1. Run smoke tests against the deployed system.
2. Verify key user flows work end-to-end.
3. Check logs for errors.
4. Document any known limitations.

This phase is skipped if deploy was skipped.""",
        "required_outputs": ["Validation results", "Known limitations documented"],
        "quality_criteria": ["Core flows working", "No critical errors in logs"],
        "tools": ["aidlc_write_artifact", "aidlc_set_phase_status"],
    },
}
