frappe.pages['shd-administration'].on_page_load = wrapper => {
  frappe.require(['/assets/smart_helpdesk/js/operations.js', '/assets/smart_helpdesk/js/desk_pages.js?v=desk-2.js'],
    () => shd_desk_pages.mountRegister(wrapper, 'administration'));
};
frappe.pages['shd-administration'].on_page_show = wrapper => wrapper.shdDeskController?.refresh();
