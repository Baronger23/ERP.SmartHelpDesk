// Frappe v16 detects the asset type from the query suffix; retain .js/.css in v.
frappe.pages['shd-purchasing'].on_page_load = function(wrapper) {
  frappe.require(['/assets/smart_helpdesk/js/c_reconciliation.js?v=c-ux-ede362f75f14.js','/assets/smart_helpdesk/css/shd_module.css','/assets/smart_helpdesk/js/c_ui.js?v=c-ux-75d9478761ce.js','/assets/smart_helpdesk/css/delivery.css?v=c-ux-dc85d99b43b6.css','/assets/smart_helpdesk/js/operations.js?v=c-ux-a89841362c22.js','/assets/smart_helpdesk/js/delivery.js?v=c-ux-5e777c1e49c5.js'], () => {
    window.shd_delivery.mount(wrapper,'purchasing');
  });
};

frappe.pages['shd-purchasing'].on_page_show = function(wrapper) { wrapper.shdDeliveryShow?.(); };
