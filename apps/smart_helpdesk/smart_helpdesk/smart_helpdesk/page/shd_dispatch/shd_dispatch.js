// Shared controller is also used by /ops and /tech.
frappe.pages['shd-dispatch'].on_page_load = wrapper => {
  frappe.require('/assets/smart_helpdesk/js/modules/dispatch.js?v=workspace-1.js', () => {
    frappe.pages['shd-dispatch'].on_page_load(wrapper);
  });
};
