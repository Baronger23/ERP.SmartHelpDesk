// Shared controller is also used by /ops and /tech.
frappe.pages['shd-kpi'].on_page_load = wrapper => {
  frappe.require('/assets/smart_helpdesk/js/modules/kpi.js?v=workspace-1.js', () => {
    frappe.pages['shd-kpi'].on_page_load(wrapper);
  });
};
