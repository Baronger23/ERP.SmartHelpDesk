// Uses the installed Frappe Socket.IO client against the real TLS ingress.
const fs = require('node:fs');
const path = require('node:path');
const root = process.argv[2];
const {io} = require(path.join(root, 'apps/frappe/node_modules/socket.io-client'));
const inputs = JSON.parse(fs.readFileSync(path.join(root, 'transport-private.json'), 'utf8'));
const ca = fs.readFileSync(path.join(root, 'tls/ca.crt'));
const sockets = [];
const events = [[], []];
let ready = 0;
let foreignConnected = false;
const errors = [];
for (let i = 0; i < inputs.length; i++) {
  const input = inputs[i];
  const socket = io(input.base + '/' + input.site, {
    transports: ['websocket'], reconnection: false, timeout: 10000, ca,
    extraHeaders: {Origin: input.base, Cookie: 'sid=' + input.sid},
  });
  socket.on('connect', () => {
    ready++;
    if (ready === 2) fs.writeFileSync(path.join(root, 'realtime-ready'), 'ready');
  });
  socket.on('connect_error', e => errors.push({site: input.site, error: e.message}));
  socket.on('p1_probe', event => events[i].push(event));
  sockets.push(socket);
}
const foreign = io(inputs[0].base + '/' + inputs[1].site, {
  transports: ['websocket'], reconnection: false, timeout: 10000, ca,
  extraHeaders: {Origin: inputs[0].base, Cookie: 'sid=' + inputs[0].sid},
});
foreign.on('connect', () => {foreignConnected = true;});
foreign.on('connect_error', () => {});
setTimeout(() => {
  for (const s of [...sockets, foreign]) s.disconnect();
  const result = {ready, events, foreignConnected, errors};
  fs.writeFileSync(path.join(root, 'realtime-result.json'), JSON.stringify(result));
}, 18000);
