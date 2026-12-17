// Shared controller is also used by /ops and /tech.
frappe.pages['shd-intake'].on_page_load = wrapper => {
  frappe.require('/assets/smart_helpdesk/js/modules/intake.js?v=m02-queue-views-1.js', () => {
    frappe.pages['shd-intake'].on_page_load(wrapper);
  });
};
