// All source links, including opening in a new tab, stay inside the web app.
window.shd_workspace_url = path => {
  if (!path || !String(path).startsWith('/')) return path;
  const url = new URL(path, location.origin);
  const parts = url.pathname.split('/').filter(Boolean);
  const techOnly = typeof document !== 'undefined' && document.querySelector('.shd-web-app')?.dataset.opsAccess === '0';
  const moduleIds = {'shd-home':'','smart-helpdesk':'','shd-customers':'M01','shd-intake':'M02','shd-dispatch':'M03','shd-maintenance':'M04','shd-materials':'M05','shd-purchasing':'M06','shd-finance':'M07','shd-kpi':'M08','shd-knowledge-catalog':'M09','shd-administration':'M10'};
  if (parts[0] === 'shd_portal') return '/customer' + url.search + url.hash;
  if (['shd_agent','shd_work','shd_knowledge'].includes(parts[0])) {
    const view = {shd_agent:'assistant',shd_work:'work',shd_knowledge:'knowledge'}[parts[0]];
    url.searchParams.set('view', view);
    return (location.pathname === '/tech' ? '/tech' : '/ops') + '?' + url.searchParams + url.hash;
  }
  if (!['desk','app'].includes(parts[0])) return path;
  if (parts[1] in moduleIds) {
    if (techOnly) {
      url.searchParams.delete('module');
      url.searchParams.set('view',moduleIds[parts[1]]==='M09'?'knowledge':'work');
      return '/tech?' + url.searchParams;
    }
    if (moduleIds[parts[1]]) url.searchParams.set('module', moduleIds[parts[1]]);
    return '/ops' + (url.searchParams.size ? '?' + url.searchParams : '');
  }
  if (parts[1]) {
    const name = decodeURIComponent(parts[1]);
    const native = {'sales-invoice':'Sales Invoice','payment-entry':'Payment Entry','stock-entry':'Stock Entry','stock-reconciliation':'Stock Reconciliation','purchase-order':'Purchase Order','purchase-receipt':'Purchase Receipt','material-request':'Material Request'};
    const doctype = native[name] || (name.startsWith('shd-') ? 'SHD ' + name.slice(4).split('-').map(word => ({pm:'PM',kpi:'KPI',ai:'AI'}[word] || word[0].toUpperCase()+word.slice(1))).join(' ') : null);
    if (doctype) {
      if (techOnly) {
        if (doctype === 'SHD Work Order' && parts[2]) return '/tech?' + new URLSearchParams({view:'work',work_order_id:decodeURIComponent(parts[2])});
        if (doctype === 'SHD Knowledge' && parts[2]) return '/tech?' + new URLSearchParams({view:'knowledge',knowledge:decodeURIComponent(parts[2])});
        return '/tech?' + new URLSearchParams({view:'source',doctype,...(parts[2]?{name:decodeURIComponent(parts[2])}:{})});
      }
      url.searchParams.set('doctype', doctype);
      if (parts[2]) url.searchParams.set('name', decodeURIComponent(parts[2]));
      return '/ops?' + url.searchParams;
    }
  }
  return '/app-entry';
};
frappe.ready(() => {
  const rewrite = root => root.querySelectorAll('a[href^="/desk"],a[href^="/app/"],a[href^="/shd_"]').forEach(link => {
    const before = link.getAttribute('href'), after = shd_workspace_url(before);
    if (before !== after) link.setAttribute('href', after);
  });
  rewrite(document);
  const observer = new MutationObserver(() => rewrite(document));
  observer.observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['href']});
  document.getElementById('workspace-toggle')?.addEventListener('click', event => {
    const open = document.getElementById('workspace-nav').classList.toggle('is-open');
    event.currentTarget.setAttribute('aria-expanded', String(open));
  });
});
