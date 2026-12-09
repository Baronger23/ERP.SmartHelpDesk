// Synthetic-only resolver for native Frappe realtime authentication through TLS.
// No machine-wide hosts changes, external hostname overrides or TLS bypass.
const fs = require('node:fs');
const path = require('node:path');
const dns = require('node:dns');
const runtime = process.env.SHD_LOCAL_RUNTIME;
const marker = JSON.parse(fs.readFileSync(path.join(runtime, 'owner.json'), 'utf8'));
if (!marker.synthetic || !marker.domain_suffix.endsWith('.localhost')) throw new Error('Synthetic runtime required');
const original = dns.lookup;
dns.lookup = function(host, options, callback) {
  if (typeof options === 'function') {callback = options; options = {};}
  let owned = false;
  if (host.endsWith('.' + marker.domain_suffix)) {
    const projection = JSON.parse(fs.readFileSync(path.join(runtime, 'data/config/platform-registry.json'), 'utf8'));
    owned = projection.tenants.some(entry => entry.site_key === host);
  }
  if (!owned) return original.call(dns, host, options, callback);
  const all = options && typeof options === 'object' && options.all;
  process.nextTick(() => all ? callback(null, [{address: '127.0.0.1', family: 4}]) : callback(null, '127.0.0.1', 4));
};
