"""Standard, additive Control Plane schema; deliberately no pricing tiers."""
ROLES = ["SHD Platform Admin", "SHD Tenant Owner", "SHD Platform Worker"]


def f(name, fieldtype="Data", options=None, **kwargs):
    value = {"fieldname": name, "label": name.replace("_", " ").title(), "fieldtype": fieldtype, **kwargs}
    if options is not None:
        value["options"] = options
    return value


def tenant():
    return f("tenant", "Link", "Platform Tenant", reqd=1, in_list_view=1, read_only=1)


MODELS = {
    "Platform Pool": [f("region", reqd=1), f("capacity", "Int", reqd=1, default=20),
        f("status", "Select", "Enabled\nQuarantined", reqd=1), f("release_digest")],
    "Platform Tenant": [
        f("slug", unique=1, reqd=1, in_list_view=1), f("display_name", reqd=1, in_list_view=1),
        f("principal", "Link", "User", reqd=1), f("region", reqd=1), f("profile", reqd=1),
        f("activation_policy", "Select", "Manual\nApproval", default="Manual"), f("activated_at", "Datetime"),
        f("lifecycle", "Select", "Requested\nVerified\nProvisioning\nReady\nActive\nFailed\nSuspended\nDecommissioning\nArchived", reqd=1, in_list_view=1),
        f("provisioning_state", "Select", "Pending\nQueued\nRunning\nReady\nFailed\nManualReview", reqd=1),
        f("license_state", "Select", "Pending\nActive\nSuspended\nExpired\nRevoked", reqd=1),
        f("valid_until", "Datetime"), f("version", "Int", default=1), f("generation", "Int", default=1),
        f("binding", "Link", "Platform Site Binding"), f("canonical_host", unique=1), f("last_operation", "Link", "Platform Provisioning Job")],
    "Platform Membership": [tenant(), f("principal", "Link", "User", reqd=1), f("membership_role", "Select", "Owner", reqd=1), f("status", "Select", "Active\nRevoked", reqd=1)],
    "Platform Onboarding Request": [tenant(), f("principal", "Link", "User", reqd=1), f("status", "Select", "Requested\nVerified\nRejected", reqd=1), f("request_hash", reqd=1), f("confirmed_by", "Link", "User"), f("confirmed_at", "Datetime"),
        f("admin_email"), f("contact_name"), f("contact_phone"), f("requirements", "Small Text"), f("review_reason", "Small Text")],
    "Platform Site Binding": [tenant(), f("pool", reqd=1), f("generation", "Int", reqd=1), f("site_key", reqd=1, unique=1), f("resource_ref", reqd=1), f("db_identity"), f("release_digest"), f("status", "Select", "Allocated\nReady\nPublished\nRetired", reqd=1)],
    "Platform Provisioning Job": [tenant(), f("kind", "Select", "provision\nactivate\nsuspend\nresume\nrenew\nexpire\ninspect\nadopt\ndecommission", reqd=1), f("status", "Select", "Queued\nRunning\nSucceeded\nFailed\nManualReview", reqd=1, in_list_view=1), f("step"), f("desired_hash", reqd=1), f("payload", "JSON", reqd=1), f("generation", "Int", reqd=1), f("fence", "Int", default=0), f("lease_until", "Datetime"), f("attempts", "Int", default=0), f("next_retry_at", "Datetime"), f("error_code"), f("receipts", "JSON")],
    "Platform Operation Attempt": [tenant(), f("operation", "Link", "Platform Provisioning Job", reqd=1), f("attempt", "Int", reqd=1), f("fence", "Int", reqd=1), f("status", "Select", "Running\nSucceeded\nFailed\nLeaseLost", reqd=1), f("started_at", "Datetime", reqd=1), f("finished_at", "Datetime"), f("error_code"), f("details", "JSON")],
    "Platform Request Receipt": [f("principal", "Link", "User", reqd=1), f("method", reqd=1), f("idempotency_key", reqd=1), f("body_hash", reqd=1), f("response", "JSON"), f("http_status", "Int")],
    "Platform Audit Log": [f("tenant", "Link", "Platform Tenant"), f("principal", "Link", "User", reqd=1), f("operation", "Link", "Platform Provisioning Job"), f("action", reqd=1), f("outcome", reqd=1), f("reason", "Small Text"), f("correlation_id", reqd=1), f("recorded_at", "Datetime", reqd=1), f("details", "JSON")],
    "Platform Usage Event": [tenant(), f("producer", reqd=1), f("event_id", reqd=1), f("metric", "Select", "site_count\nprovisioning_attempt", reqd=1), f("quantity", "Int", reqd=1), f("occurred_at", "Datetime", reqd=1), f("recorded_at", "Datetime", reqd=1), f("body_hash", reqd=1)],
    "Platform License Event": [tenant(), f("action", reqd=1), f("before_state", reqd=1), f("after_state", reqd=1), f("effective_at", "Datetime", reqd=1), f("valid_until", "Datetime"), f("reference"), f("reason", "Small Text", reqd=1), f("confirmed_by", "Link", "User", reqd=1)],
    "Platform Registry Publication": [f("pool", reqd=1), f("generation", "Int", reqd=1), f("status", "Select", "Prepared\nPublished\nRolledBack\nFailed", reqd=1), f("desired_hash", reqd=1), f("manifest", "JSON", reqd=1), f("details", "JSON")],
}

UNIQUE = {
    "Platform Membership": ["tenant", "principal"], "Platform Onboarding Request": ["tenant"],
    "Platform Site Binding": ["tenant", "generation"], "Platform Request Receipt": ["principal", "method", "idempotency_key"],
    "Platform Operation Attempt": ["operation", "attempt"], "Platform Usage Event": ["tenant", "producer", "event_id"],
    "Platform Registry Publication": ["pool", "generation"],
}
