// Shared controller is also used by /ops and /tech.
frappe.pages['shd-maintenance'].on_page_load = wrapper => {
  frappe.require('/assets/smart_helpdesk/js/modules/maintenance.js?v=workspace-1.js', () => {
    frappe.pages['shd-maintenance'].on_page_load(wrapper);
  });
};
