frappe.pages['shd-knowledge-catalog'].on_page_load = function(wrapper) {
  frappe.require(['/assets/smart_helpdesk/js/operations.js','/assets/smart_helpdesk/js/delivery.js'], () => {
    window.shd_delivery.mount(wrapper,'knowledge');
  });
};
