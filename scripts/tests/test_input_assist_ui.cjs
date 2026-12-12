/* Exercise the shipped pure helpers against independent elapsed-time and retry expectations. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
const source = fs.readFileSync('apps/smart_helpdesk/smart_helpdesk/public/js/operations.js', 'utf8');
const context = vm.createContext({Date, Number, Math, JSON, crypto});
for (const [start, end] of [
  ['  function suggestedVisitHours(', '\n  function argumentField('],
  ['  function commandIntent(', '\n  async function submit('],
]) {
  const offset = source.indexOf(start);
  assert(offset >= 0);
  vm.runInContext(source.slice(offset, source.indexOf(end, offset)), context);
}
const visit = (seconds, logged = 0, displayed = seconds / 3600 - logged) => ({
  started_at:'2026-12-11T08:00:00+07:00',
  ended_at:new Date(Date.parse('2026-12-11T08:00:00+07:00') + seconds * 1000).toISOString(),
  remaining_loggable_hours:displayed,
  time_logs:logged ? [{hours:logged}] : [],
});
const checks = {};
function check(name, fn) { fn(); checks[name] = true; }
check('two_seconds_rounds_down_below_server_limit', () => assert.equal(context.suggestedVisitHours(visit(2, 0, 0.0006)), 0.0005));
check('three_seconds_rounds_down', () => assert.equal(context.suggestedVisitHours(visit(3, 0, 0.0008)), 0.0008));
check('subtract_confirmed_logs', () => assert.equal(context.suggestedVisitHours(visit(5400, 0.25)), 1.25));
check('no_negative_time', () => assert.equal(context.suggestedVisitHours(visit(3600, 2, 0)), 0));
check('no_fabricated_time_without_timestamps', () => assert.equal(context.suggestedVisitHours({time_logs:[],remaining_loggable_hours:1}), 0));
check('cap_to_authorized_remaining', () => assert.equal(context.suggestedVisitHours(visit(3600, 0, 0.5)), 0.5));
const intent = context.commandIntent();
const at = intent.timestamp('start_visit', {work_order_id:'A'}, () => '2026-12-11 08:00:00');
const key = intent.key('start_visit', {work_order_id:'A',occurred_at:at});
check('retry_keeps_timestamp', () => assert.equal(intent.timestamp('start_visit', {work_order_id:'A'}, () => '2026-12-11 08:01:00'), at));
check('retry_keeps_key', () => assert.equal(intent.key('start_visit', {work_order_id:'A',occurred_at:at}), key));
check('changed_business_input_gets_new_timestamp', () => assert.equal(intent.timestamp('start_visit', {work_order_id:'B'}, () => '2026-12-11 08:02:00'), '2026-12-11 08:02:00'));
intent.clear();
check('success_releases_timestamp', () => assert.equal(intent.timestamp('start_visit', {work_order_id:'A'}, () => '2026-12-11 08:03:00'), '2026-12-11 08:03:00'));
const result = {scope:'input_assist_ui_helpers',success:true,checks};
if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result));
