app_name = "shd_platform"
app_title = "Smart HelpDesk Platform"
app_publisher = "Smart HelpDesk"
app_description = "Single-product SaaS lifecycle and provisioning"
app_email = "maintainers@example.invalid"
app_license = "MIT"
before_install = "shd_platform.install.before_install"
after_install = "shd_platform.install.sync"
after_migrate = "shd_platform.install.sync"
extend_doctype_class = {"User": ["shd_platform.applicants.LocalApplicantMail"]}
before_request = ["shd_platform.security.before_request"]
after_request = ["shd_platform.security.after_request"]
website_route_rules = [{"from_route": "/console/<path:app_path>", "to_route": "console"}]
doc_events = {"*": {"validate": "shd_platform.security.guard_write", "on_trash": "shd_platform.security.guard_delete"}}
doc_events["User"] = {"validate": "shd_platform.applicants.guard_verification_fields",
                      "validate_reset_password": "shd_platform.applicants.verified_password_reset"}

from shd_platform.schema import MODELS

has_permission = {name: "shd_platform.security.has_permission" for name in MODELS}
permission_query_conditions = {name: "shd_platform.security.query_" + name.lower().replace(" ", "_") for name in MODELS}
