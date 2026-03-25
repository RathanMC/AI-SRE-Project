package reco

import rego.v1

#################################################################
# DEFAULTS
#################################################################

default allow := false
default plan := {"guardrails": []}
default validate_action := {"allow": false, "reasons": ["default deny"]}

#################################################################
# HELPERS
#################################################################

contains_text(hay, needle) if {
    needle != ""
    contains(lower(hay), lower(needle))
}

#################################################################
# SEVERITY RANK
#################################################################

sev_rank := 1 if {
    contains_text(input.reasoning.severity, "critical")
}

sev_rank := 3 if {
    not contains_text(input.reasoning.severity, "critical")
    contains_text(input.reasoning.severity, "low")
}

sev_rank := 3 if {
    not contains_text(input.reasoning.severity, "critical")
    contains_text(input.reasoning.severity, "info")
}

sev_rank := 2 if {
    not contains_text(input.reasoning.severity, "critical")
    not contains_text(input.reasoning.severity, "low")
    not contains_text(input.reasoning.severity, "info")
}

#################################################################
# GLOBAL ALLOW
#################################################################

# Non-prod always allowed
allow if {
    input.env != "prod"
}

# Allow if no security issue detected
allow if {
    not contains_text(input.reasoning.diagnosis, "invalid api key")
    not contains_text(input.reasoning.diagnosis, "unauthorized")
    not contains_text(input.reasoning.diagnosis, "forbidden")
}

# Prod low-severity always allowed
allow if {
    input.env == "prod"
    sev_rank == 3
}

# Prod moderate with cpu signal
allow if {
    input.env == "prod"
    sev_rank == 2
    contains_text(input.reasoning.diagnosis, "cpu")
}

# Prod moderate with latency signal
allow if {
    input.env == "prod"
    sev_rank == 2
    contains_text(input.reasoning.diagnosis, "latency")
}

# Prod moderate with resource signal
allow if {
    input.env == "prod"
    sev_rank == 2
    contains_text(input.reasoning.diagnosis, "resource")
}

#################################################################
# PLAN (Guardrails)
#################################################################

plan := {"guardrails": guards} if {
    g1 := ["require_approval_for_prod_rollbacks" | input.env == "prod"]
    g2 := ["block_auto_execution_security" | contains_text(input.reasoning.diagnosis, "security")]
    g3 := ["block_auto_execution_security" | contains_text(input.reasoning.diagnosis, "invalid api key")]
    g4 := ["block_auto_execution_security" | contains_text(input.reasoning.diagnosis, "unauthorized")]
    guards := array.concat(array.concat(array.concat(g1, g2), g3), g4)
}

#################################################################
# VALIDATE ACTION
#################################################################

validate_action := {"allow": true, "reasons": []} if {
    count(deny) == 0
}

validate_action := {"allow": false, "reasons": reasons} if {
    count(deny) > 0
    reasons := [r | deny[r]]
}

#################################################################
# DENY RULES
#################################################################

deny contains "no_rollback_in_prod_without_change_ticket" if {
    input.action.type == "deploy.rollback"
    input.env == "prod"
    not input.approvals.has_change_ticket
}

deny contains "rollback_not_supported_by_diagnosis" if {
    input.action.type == "deploy.rollback"
    not contains_text(input.reasoning.diagnosis, "deploy")
    not contains_text(input.reasoning.diagnosis, "rollback")
    not contains_text(input.reasoning.diagnosis, "regress")
    not contains_text(input.reasoning.diagnosis, "latency")
}

deny contains "breaker_signal_not_present" if {
    input.action.type == "breaker.open"
    not contains_text(input.reasoning.diagnosis, "error")
    not contains_text(input.reasoning.diagnosis, "5xx")
    not contains_text(input.reasoning.diagnosis, "failure")
    not contains_text(input.reasoning.diagnosis, "timeout")
}

deny contains "breaker_requires_oncall_ack_in_prod" if {
    input.action.type == "breaker.open"
    input.env == "prod"
    not input.approvals.oncall_ack
}

deny contains "scale_out_not_justified_by_diagnosis" if {
    input.action.type == "scale.out"
    not contains_text(input.reasoning.diagnosis, "cpu")
    not contains_text(input.reasoning.diagnosis, "latency")
    not contains_text(input.reasoning.diagnosis, "resource")
}

deny contains "scale_out_sev1_prod_requires_ticket" if {
    input.action.type == "scale.out"
    input.env == "prod"
    sev_rank == 1
    not input.approvals.has_change_ticket
}
