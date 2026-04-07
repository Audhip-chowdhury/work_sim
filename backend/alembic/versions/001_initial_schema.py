"""initial schema with RLS

Revision ID: 001
Revises:
Create Date: 2026-04-07

"""
from typing import Sequence, Union

from alembic import op

from app.db.rls import rls_enable_table

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TENANT_TABLES = [
    "departments",
    "locations",
    "job_catalog",
    "grade_bands",
    "employees",
    "employee_lifecycle_events",
    "notifications",
    "inbox_tasks",
    "activity_logs",
    "scoring_rules",
    "audit_trail",
    "workflow_templates",
    "workflow_instances",
    "workflow_actions",
    "requisitions",
    "job_postings",
    "applications",
    "interviews",
    "offers",
    "leave_policies",
    "leave_requests",
    "leave_balances",
    "attendance_records",
    "holiday_calendars",
]


def upgrade() -> None:
    # Tables created via SQL for reproducibility without autogenerate
    op.execute("""
    CREATE EXTENSION IF NOT EXISTS pgcrypto;
    """)
    op.execute("""
    CREATE TABLE tenants (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      name VARCHAR(255) NOT NULL,
      logo_url VARCHAR(512),
      industry VARCHAR(128),
      config_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE users (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      firebase_uid VARCHAR(128) UNIQUE,
      email VARCHAR(320) NOT NULL UNIQUE,
      password_hash VARCHAR(255),
      name VARCHAR(255) NOT NULL,
      avatar_url VARCHAR(512),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE tenant_memberships (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      role VARCHAR(64) NOT NULL,
      status VARCHAR(32) NOT NULL DEFAULT 'active',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ,
      UNIQUE (tenant_id, user_id)
    );
    CREATE TABLE user_roles (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      role_type VARCHAR(64) NOT NULL,
      modules_access_json JSONB NOT NULL DEFAULT '{}'
    );
    CREATE TABLE departments (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      name VARCHAR(255) NOT NULL,
      parent_id UUID REFERENCES departments(id) ON DELETE SET NULL,
      head_id UUID,
      level INTEGER NOT NULL DEFAULT 0,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE locations (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      name VARCHAR(255) NOT NULL,
      address TEXT,
      timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
      country VARCHAR(128),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE job_catalog (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      title VARCHAR(255) NOT NULL,
      family VARCHAR(128),
      level VARCHAR(64),
      grade VARCHAR(32),
      salary_band_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE grade_bands (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      code VARCHAR(16) NOT NULL,
      name VARCHAR(100) NOT NULL,
      min_ctc DOUBLE PRECISION,
      mid_ctc DOUBLE PRECISION,
      max_ctc DOUBLE PRECISION,
      config JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE employees (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE SET NULL,
      employee_code VARCHAR(64) NOT NULL,
      department_id UUID REFERENCES departments(id) ON DELETE SET NULL,
      job_id UUID REFERENCES job_catalog(id) ON DELETE SET NULL,
      grade_band_id UUID REFERENCES grade_bands(id) ON DELETE SET NULL,
      manager_id UUID REFERENCES employees(id) ON DELETE SET NULL,
      location_id UUID REFERENCES locations(id) ON DELETE SET NULL,
      status VARCHAR(32) NOT NULL DEFAULT 'active',
      hire_date DATE,
      personal_info_json JSONB NOT NULL DEFAULT '{}',
      documents_json JSONB NOT NULL DEFAULT '[]',
      employment_history_json JSONB NOT NULL DEFAULT '[]',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ,
      UNIQUE (tenant_id, employee_code)
    );
    CREATE TABLE employee_lifecycle_events (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
      event_type VARCHAR(64) NOT NULL,
      payload_json JSONB NOT NULL DEFAULT '{}',
      status VARCHAR(32) NOT NULL DEFAULT 'completed',
      initiated_by UUID,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE notifications (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      type VARCHAR(64) NOT NULL,
      title VARCHAR(255) NOT NULL,
      message TEXT NOT NULL,
      entity_type VARCHAR(64),
      entity_id UUID,
      read BOOLEAN NOT NULL DEFAULT false,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE inbox_tasks (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      type VARCHAR(64) NOT NULL,
      title VARCHAR(255) NOT NULL,
      entity_type VARCHAR(64),
      entity_id UUID,
      priority VARCHAR(32) NOT NULL DEFAULT 'normal',
      status VARCHAR(32) NOT NULL DEFAULT 'open',
      due_at TIMESTAMPTZ,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE activity_logs (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      role VARCHAR(64),
      module VARCHAR(64),
      action_type VARCHAR(32),
      action_detail VARCHAR(128),
      entity_type VARCHAR(64),
      entity_id UUID,
      started_at TIMESTAMPTZ,
      completed_at TIMESTAMPTZ,
      duration_seconds INTEGER,
      quality_score DOUBLE PRECISION,
      quality_factors_json JSONB NOT NULL DEFAULT '{}',
      context_json JSONB NOT NULL DEFAULT '{}',
      session_id UUID
    );
    CREATE TABLE scoring_rules (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      module VARCHAR(64) NOT NULL,
      action_type VARCHAR(64) NOT NULL,
      sla_seconds INTEGER,
      weight_completeness DOUBLE PRECISION NOT NULL DEFAULT 0.25,
      weight_accuracy DOUBLE PRECISION NOT NULL DEFAULT 0.30,
      weight_timeliness DOUBLE PRECISION NOT NULL DEFAULT 0.20,
      weight_process DOUBLE PRECISION NOT NULL DEFAULT 0.25,
      criteria_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE audit_trail (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      user_id UUID,
      entity_type VARCHAR(64) NOT NULL,
      entity_id UUID NOT NULL,
      action VARCHAR(64) NOT NULL,
      changes_json JSONB NOT NULL DEFAULT '{}',
      ip_address INET,
      timestamp TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE TABLE workflow_templates (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      name VARCHAR(255) NOT NULL,
      module VARCHAR(64) NOT NULL,
      steps_json JSONB NOT NULL DEFAULT '[]',
      conditions_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE workflow_instances (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      template_id UUID REFERENCES workflow_templates(id) ON DELETE SET NULL,
      entity_type VARCHAR(64) NOT NULL,
      entity_id UUID NOT NULL,
      current_step INTEGER NOT NULL DEFAULT 0,
      status VARCHAR(32) NOT NULL DEFAULT 'active',
      initiated_by UUID,
      initiated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE workflow_actions (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      instance_id UUID NOT NULL REFERENCES workflow_instances(id) ON DELETE CASCADE,
      step INTEGER NOT NULL,
      actor_id UUID,
      action VARCHAR(64) NOT NULL,
      comments TEXT,
      acted_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE TABLE requisitions (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      created_by UUID NOT NULL REFERENCES users(id),
      department_id UUID REFERENCES departments(id) ON DELETE SET NULL,
      job_id UUID REFERENCES job_catalog(id) ON DELETE SET NULL,
      headcount INTEGER NOT NULL DEFAULT 1,
      status VARCHAR(32) NOT NULL DEFAULT 'draft',
      approval_chain_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE job_postings (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      requisition_id UUID NOT NULL REFERENCES requisitions(id) ON DELETE CASCADE,
      description TEXT NOT NULL,
      requirements TEXT,
      deadline DATE,
      status VARCHAR(32) NOT NULL DEFAULT 'draft',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE applications (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      posting_id UUID NOT NULL REFERENCES job_postings(id) ON DELETE CASCADE,
      candidate_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      resume_url VARCHAR(512),
      status VARCHAR(32) NOT NULL DEFAULT 'active',
      stage VARCHAR(64) NOT NULL DEFAULT 'applied',
      applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE interviews (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
      scheduled_at TIMESTAMPTZ NOT NULL,
      panel_json JSONB NOT NULL DEFAULT '[]',
      format VARCHAR(64) NOT NULL DEFAULT 'video',
      feedback_json JSONB NOT NULL DEFAULT '{}',
      status VARCHAR(32) NOT NULL DEFAULT 'scheduled',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE offers (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
      compensation_json JSONB NOT NULL DEFAULT '{}',
      start_date DATE,
      status VARCHAR(32) NOT NULL DEFAULT 'draft',
      sent_at TIMESTAMPTZ,
      responded_at TIMESTAMPTZ,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE leave_policies (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      type VARCHAR(64) NOT NULL,
      accrual_rules_json JSONB NOT NULL DEFAULT '{}',
      carry_forward_limit INTEGER,
      applicable_to_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE leave_requests (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
      type VARCHAR(64) NOT NULL,
      start_date DATE NOT NULL,
      end_date DATE NOT NULL,
      reason VARCHAR(500),
      status VARCHAR(32) NOT NULL DEFAULT 'pending',
      approved_by UUID,
      approver_comment VARCHAR(500),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    CREATE TABLE leave_balances (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
      type VARCHAR(64) NOT NULL,
      balance DOUBLE PRECISION NOT NULL DEFAULT 0,
      year INTEGER NOT NULL,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ,
      UNIQUE (tenant_id, employee_id, type, year)
    );
    CREATE TABLE attendance_records (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
      work_date DATE NOT NULL,
      clock_in TIME,
      clock_out TIME,
      status VARCHAR(32) NOT NULL DEFAULT 'present',
      timesheet_json JSONB NOT NULL DEFAULT '{}',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ,
      UNIQUE (tenant_id, employee_id, work_date)
    );
    CREATE TABLE holiday_calendars (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
      location_id UUID REFERENCES locations(id) ON DELETE CASCADE,
      date DATE NOT NULL,
      name VARCHAR(255) NOT NULL,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ
    );
    """)

    for t in TENANT_TABLES:
        op.execute(rls_enable_table(t))


def downgrade() -> None:
    for t in reversed(TENANT_TABLES):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_select ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_insert ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_update ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_delete ON {t};")
        op.execute(f"ALTER TABLE {t} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY;")

    op.execute("""
    DROP TABLE holiday_calendars;
    DROP TABLE attendance_records;
    DROP TABLE leave_balances;
    DROP TABLE leave_requests;
    DROP TABLE leave_policies;
    DROP TABLE offers;
    DROP TABLE interviews;
    DROP TABLE applications;
    DROP TABLE job_postings;
    DROP TABLE requisitions;
    DROP TABLE workflow_actions;
    DROP TABLE workflow_instances;
    DROP TABLE workflow_templates;
    DROP TABLE audit_trail;
    DROP TABLE scoring_rules;
    DROP TABLE activity_logs;
    DROP TABLE inbox_tasks;
    DROP TABLE notifications;
    DROP TABLE employee_lifecycle_events;
    DROP TABLE employees;
    DROP TABLE grade_bands;
    DROP TABLE job_catalog;
    DROP TABLE locations;
    DROP TABLE departments;
    DROP TABLE user_roles;
    DROP TABLE tenant_memberships;
    DROP TABLE users;
    DROP TABLE tenants;
    """)
