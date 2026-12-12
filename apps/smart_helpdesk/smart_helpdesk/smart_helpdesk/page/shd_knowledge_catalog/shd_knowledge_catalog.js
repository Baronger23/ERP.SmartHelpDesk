// Frappe v16 detects the asset type from the query suffix; retain .js/.css in v.
frappe.pages['shd-knowledge-catalog'].on_page_load = function(wrapper) {
  frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/shd_module.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-a8f0a4bd31bd.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-ae435415f0e0.css','/assets/smart_helpdesk/js/operations.js?v=c-ux-90f5ba5c9ee6.js','/assets/smart_helpdesk/js/delivery.js?v=c-ux-b2e46ccb69b0.js'], () => {
    window.shd_delivery.mount(wrapper,'knowledge');
  });
};
