export interface Bootstrap {
  user: string | null
  is_admin: boolean
  can_register: boolean
  full_name: string | null
  signup_available: boolean
  applicant_pending: boolean
  can_sign_up?: boolean
  demo_signup_without_verification?: boolean
  csrf_token: string
  product: 'Smart HelpDesk'
  profile: 'vn-vnd-1'
  region: 'local'
  single_product: true
}
export type Action = 'confirm' | 'reject' | 'activate' | 'suspend' | 'resume' | 'retry' | 'renew' | 'decommission' | 'inspect' | 'adopt'
export interface Tenant {
  tenant_id: string; slug: string; display_name: string; owner: string
  activation_policy: 'Manual' | 'Approval'; registered_at: string | null; activated_at: string | null
  onboarding: {status: 'Requested' | 'Verified' | 'Rejected'; admin_email: string; contact_name: string | null;
    contact_phone: string | null; requirements: string | null; review_reason: string | null;
    reviewed_by: string | null; reviewed_at: string | null}
  lifecycle: string; provisioning_state: string; license_state: string
  valid_until: string | null; version: number; generation: number
  product: 'Smart HelpDesk'; modules: string[]; actions: Action[]
  operation_id: string | null; site_url: string | null
}
export interface Operation {
  operation_id: string; tenant_id: string; kind: string; status: string; step: string
  inspection?: {snapshot_hash:string;business_counts:Record<string,number>}
  attempts: number; error_code: string | null; next_retry_at: string | null; completed_steps: string[]
}
export interface TenantList { items: Tenant[]; next_cursor: string | null }
export interface MutationResult { tenant_id: string; operation_id?: string | null; tenant: Tenant }
export interface AuditList { items: {name: string; principal: string; operation: string | null; action: string;
  outcome: string; reason: string | null; recorded_at: string}[]; next_cursor: string | null }
