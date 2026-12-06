"use strict";

const machines = [
  {
    id: "EQ-001",
    name: "Máy nén khí số 1",
    site: "Xưởng cơ khí A",
    serial: "ACC-SERIAL-001",
    model: "ACC-R1",
  },
  {
    id: "EQ-002",
    name: "Bơm tuần hoàn nước",
    site: "Trạm cấp nước",
    serial: "PMP-24018",
    model: "WP-40",
  },
  {
    id: "EQ-003",
    name: "Máy nén khí số 2",
    site: "Xưởng cơ khí A",
    serial: "SN-B05-UI-A9B0B",
    model: "ACC-R1",
  },
];
const technicians = [
  { name: "Minh An", skill: "Máy nén khí" },
  { name: "Quốc Huy", skill: "Bơm nước" },
  { name: "Thu Hà", skill: "Máy nén khí" },
];
const ticketRows = [
  [
    "YC-024",
    "Áp suất giảm khi máy chạy tải",
    "EQ-001",
    "Cao",
    "Trễ phản hồi",
    "Đã phân loại",
    "08:00",
    "08:30",
    "11:00",
  ],
  [
    "YC-023",
    "Bơm kêu lớn khi khởi động",
    "EQ-002",
    "Cao",
    "Đang chờ",
    "Đang xử lý",
    "07:40",
    "08:10",
    "11:40",
  ],
  [
    "YC-022",
    "Kiểm tra nhiệt độ đầu nén",
    "EQ-003",
    "Trung bình",
    "Trong hạn",
    "Đã phân loại",
    "07:30",
    "09:30",
    "14:30",
  ],
  [
    "YC-021",
    "Kiểm tra rung sau khi thay van",
    "EQ-001",
    "Trung bình",
    "Trong hạn",
    "Đã khôi phục",
    "07:10",
    "08:10",
    "11:10",
  ],
  [
    "YC-020",
    "Rò nước tại mặt bích",
    "EQ-002",
    "Cao",
    "Trễ khôi phục",
    "Đang xử lý",
    "05:30",
    "06:00",
    "08:00",
  ],
  [
    "YC-019",
    "Xác minh tiếng ồn ở cụm nén",
    "EQ-003",
    "Thấp",
    "Thiếu hạn",
    "Mới tiếp nhận",
    "08:15",
    "",
    "",
  ],
];
function initialState() {
  const tickets = ticketRows.map(
    ([id, name, machine, priority, sla, status, at, response, restore]) => ({
      id,
      name,
      machine,
      priority,
      sla,
      status,
      reported: at,
      received: at,
      response,
      restore,
      owner: status === "Mới tiếp nhận" ? "Chưa giao" : "Điều phối",
      events: [{ name: "AIS nhận yêu cầu", at }],
    }),
  );
  tickets[1].wait = "Chờ khách mở cửa trạm";
  tickets[1].eta = "2026-12-06T10:00";
  for (const i of [1, 3, 4])
    tickets[i].events.push({
      name: "Đã phản hồi khách",
      at: tickets[i].response,
    });
  tickets[3].events.push({ name: "Đã khôi phục sau thử máy", at: "08:05" });
  return {
    tickets,
    orders: [
      {
        id: "WO-014",
        name: ticketRows[0][1],
        machine: "EQ-001",
        source: "YC-024",
        skill: "Máy nén khí",
        status: "Chờ phân công",
        visits: [],
      },
      {
        id: "WO-013",
        name: ticketRows[2][1],
        machine: "EQ-003",
        source: "YC-022",
        skill: "Máy nén khí",
        status: "Đã phân công",
        tech: "Minh An",
        start: "2026-12-06T09:00",
        end: "2026-12-06T11:00",
        visits: [],
      },
      {
        id: "WO-012",
        name: ticketRows[4][1],
        machine: "EQ-002",
        source: "YC-020",
        skill: "Bơm nước",
        status: "Đang thực hiện",
        tech: "Quốc Huy",
        start: "2026-12-06T07:00",
        end: "2026-12-06T10:00",
        visits: [{ start: "07:10" }],
      },
    ],
    periods: [
      {
        id: "PM-012",
        machine: "EQ-003",
        due: "2026-12-06",
        status: "Đến kỳ",
        tech: "Minh An",
      },
      {
        id: "PM-011",
        machine: "EQ-003",
        due: "2026-11-30",
        status: "Hoàn thành",
        tech: "Minh An",
        pressure: "0",
        vibration: "0.3",
        result: "Bất thường",
      },
      {
        id: "PM-013",
        machine: "EQ-002",
        due: "2026-12-09",
        status: "Đến kỳ",
        tech: "Quốc Huy",
      },
    ],
    findings: [
      {
        id: "BT-003",
        machine: "EQ-003",
        pm: "PM-011",
        name: "Tiếng ồn nhẹ ở cụm đầu nén",
        owner: "Điều phối",
        status: "Mới phát hiện",
      },
    ],
  };
}

const $ = (s) => document.querySelector(s);
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const key = "shd.member2.preview.v1";
let db;
try {
  db = JSON.parse(sessionStorage.getItem(key)) || initialState();
} catch {
  db = initialState();
}
const mods = {
  M02: "Tiếp nhận & SLA",
  M03: "Điều phối & tác nghiệp",
  M04: "Thiết bị & bảo trì",
  M08: "Báo cáo & KPI",
};
let mod = "M02",
  role = "dispatch",
  ticketId = db.tickets[0].id,
  workId = db.orders[0].id,
  machineId = "EQ-003",
  pmId = "PM-012",
  findingId = "BT-003",
  pane = "machines",
  slaFilter = "Tất cả",
  q = "",
  person = "Minh An",
  day = "2026-12-06",
  version = 2,
  kpi = "response",
  bucket = "all",
  compare = false,
  kpiMode = "live",
  toastTimer,
  handler,
  dirty = false;
const machine = (id) => machines.find((m) => m.id === id);
const getTicket = () => db.tickets.find((t) => t.id === ticketId);
const getOrder = () => db.orders.find((w) => w.id === workId);
const getPM = () => db.periods.find((p) => p.id === pmId);
const getFinding = () => db.findings.find((f) => f.id === findingId);
const time = () => "08:45";
const showDate = (v) => (v ? String(v).replace("T", " · ") : "Chưa xác định");
const next = (rows, prefix) =>
  prefix +
  "-" +
  String(
    Math.max(0, ...rows.map((r) => Number(r.id.split("-")[1]))) + 1,
  ).padStart(3, "0");
const actions = (...items) =>
  `<div class="actions">${items.filter(Boolean).join("")}</div>`;
function btn(label, act, id = "", primary = false) {
  return `<button type="button" data-act="${esc(act)}" data-id="${esc(id)}" class="${primary ? "primary" : ""}">${esc(label)}</button>`;
}
function pill(t) {
  let color = /Trễ|Cao|Bất thường/.test(t)
    ? "red"
    : /chờ|Chờ|Đến kỳ|Thiếu|Mới/.test(t)
      ? "amber"
      : /hoàn|Hoàn|khôi phục|Trong hạn|Đạt/.test(t)
        ? "green"
        : "blue";
  return `<span class="pill ${color}">${esc(t)}</span>`;
}
const facts = (rows) =>
  `<dl class="facts">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v ?? "—")}</dd>`).join("")}</dl>`;
const panel = (title, body, meta = "") =>
  `<section class="panel"><header class="panel-head"><h2>${esc(title)}</h2><small>${esc(meta)}</small></header>${body}</section>`;
const empty = (s) => `<p class="empty">${esc(s)}</p>`;
function record(id, title, sub, status, act, selected) {
  return `<button type="button" class="record ${selected ? "current" : ""}" data-act="${act}" data-id="${esc(id)}"><span class="row-head"><span class="id">${esc(id)}</span>${pill(status)}</span><strong>${esc(title)}</strong><span class="meta">${esc(sub)}</span></button>`;
}
function metric(label, value, act, id, active = false, foot = "") {
  return `<button class="metric ${active ? "active" : ""}" data-act="${act}" data-id="${esc(id)}"><span>${esc(label)}</span><strong>${esc(value)}</strong>${foot ? `<small>${esc(foot)}</small>` : ""}</button>`;
}
function title(kicker, name, sub, action = "") {
  return `<div class="title"><div><div class="eyebrow">${esc(kicker)}</div><h1>${esc(name)}</h1><p class="sub">${esc(sub)}</p></div>${action}</div>`;
}
function selected(recordId) {
  return recordId === ticketId;
}
const option = (value, current) =>
  `<option${value === current ? " selected" : ""}>${esc(value)}</option>`;
const dayField = (name, label, val, type = "datetime-local") =>
  field(name, label, type, val);
function field(name, label, type = "text", value = "", opts = []) {
  return `<label>${esc(label)}${type === "select" ? `<select name="${name}">${opts.map((v) => option(v, value)).join("")}</select>` : type === "textarea" ? `<textarea name="${name}" required>${esc(value)}</textarea>` : `<input name="${name}" type="${type}" value="${esc(value)}" required ${type === "number" ? 'step="any" min="0"' : ""}>`}</label>`;
}
const form = $("#form"),
  dlg = $("#editor");
function edit(context, name, fields, submit, onSave) {
  handler = onSave;
  dirty = false;
  $("#dialog-context").textContent = context;
  $("#dialog-title").textContent = name;
  $("#fields").innerHTML = fields;
  $("#form-error").textContent = "";
  $("#submit").textContent = submit;
  dlg.showModal();
}
function cancel() {
  if (!dirty || window.confirm("Bỏ nội dung vừa nhập?")) dlg.close();
}
function notice(msg) {
  $("#toast").textContent = msg;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("#toast").textContent = ""), 3400);
}
function persist() {
  try {
    sessionStorage.setItem(key, JSON.stringify(db));
  } catch {}
}
function route(m) {
  mod = m;
  render();
}
function detail(html) {
  return `<section class="panel detail pad" id="detail">${html}</section>`;
}
function focusDetail() {
  if (matchMedia("(max-width:800px)").matches)
    $("#detail")?.scrollIntoView({ block: "start" });
}
function filteredTickets() {
  return db.tickets.filter(
    (t) =>
      (slaFilter === "Tất cả" || t.sla === slaFilter) &&
      `${t.id} ${t.name} ${machine(t.machine).name}`
        .toLocaleLowerCase("vi")
        .includes(q.toLocaleLowerCase("vi")),
  );
}
function ticketRowsHtml() {
  return (
    filteredTickets()
      .map((t) =>
        record(
          t.id,
          t.name,
          `${machine(t.machine).name} · ${machine(t.machine).site} · ${t.owner} · ${t.wait ? t.wait + " / ETA " + showDate(t.eta) : "Hạn " + ((t.events.some((e) => e.name === "Đã phản hồi khách") ? t.restore : t.response) || "chưa xác định")}`,
          t.sla,
          "ticket",
          selected(t.id),
        ),
      )
      .join("") || empty("Chưa có yêu cầu khớp bộ lọc.")
  );
}
function ticketPage() {
  const visible = filteredTickets();
  if (!visible.some((x) => x.id === ticketId) && visible.length)
    ticketId = visible[0].id;
  const t = getTicket(),
    m = machine(t.machine),
    w = db.orders.find((x) => x.source === t.id);
  const cards = ["Tất cả", "Trễ phản hồi", "Trễ khôi phục", "Đang chờ"]
    .map((s) =>
      metric(
        s === "Tất cả" ? "Tất cả yêu cầu" : s,
        db.tickets.filter((x) => s === "Tất cả" || x.sla === s).length,
        "sla",
        s,
        slaFilter === s,
      ),
    )
    .join("");
  const tools = `<div class="tools"><input id="search" aria-label="Tìm yêu cầu" placeholder="Tìm mã ca, nội dung, thiết bị…" value="${esc(q)}"><select aria-label="Lọc SLA" id="sla-select">${["Tất cả", "Trễ phản hồi", "Trễ khôi phục", "Đang chờ", "Trong hạn", "Thiếu hạn"].map((s) => option(s, slaFilter)).join("")}</select></div>`;
  return (
    title(
      "M02 / Tiếp nhận",
      "Hàng đợi dịch vụ",
      "Theo dõi cam kết phản hồi và khôi phục theo từng yêu cầu.",
      role === "dispatch"
        ? btn("＋ Tiếp nhận yêu cầu", "new-ticket", "", true)
        : "",
    ) +
    `<div class="metrics">${cards}</div><div class="grid">${panel("Yêu cầu dịch vụ", tools + `<div id="results">${ticketRowsHtml()}</div>`, "06/12/2026 · 08:45 (mẫu)")}${
      visible.length
        ? detail(
            `<div class="line"><span class="id">${esc(t.id)}</span>${pill(t.status)}</div><h2>${esc(t.name)}</h2>${facts(
              [
                ["Thiết bị", m.name],
                ["Địa điểm", m.site],
                ["Ưu tiên", t.priority],
                ["Phụ trách", t.owner],
                ["Hạn phản hồi", t.response || "Thiếu hạn"],
                ["Hạn khôi phục", t.restore || "Thiếu hạn"],
                ...(t.wait
                  ? [
                      ["Lý do chờ", t.wait],
                      ["ETA", showDate(t.eta)],
                    ]
                  : []),
              ],
            )}<hr class="divider"><h3>Tiến trình yêu cầu</h3><ul class="timeline">${t.events.map((e) => `<li>${esc(e.name)}<small>${esc(e.at)}${e.note ? " · " + esc(e.note) : ""}</small></li>`).join("")}</ul>${actions(role === "dispatch" && t.status === "Mới tiếp nhận" && btn("Phân loại", "triage", "", true), role === "dispatch" && t.status !== "Đã khôi phục" && !t.events.some((e) => e.name === "Đã phản hồi khách") && btn("Phản hồi khách", "reply"), role === "dispatch" && !["Đã khôi phục", "Mới tiếp nhận"].includes(t.status) && btn(t.wait ? "Kết thúc chờ" : "Ghi nhận chờ", t.wait ? "unwait" : "wait"), w ? btn("Mở " + w.id + " →", "go-wo", w.id) : role === "dispatch" && t.status === "Đã phân loại" && btn("Tạo gói công việc", "create-wo"))}`,
          )
        : detail(empty("Chọn bộ lọc khác để xem chi tiết yêu cầu."))
    }</div>`
  );
}
function ticketAction(a) {
  const t = getTicket(),
    m = machine(t.machine);
  if (a === "new-ticket")
    edit(
      "M02 · Tiếp nhận",
      "Tiếp nhận yêu cầu",
      field("name", "Nội dung khách báo", "textarea") +
        field("customer", "Khách hàng", "select", "ACC Customer A", [
          "ACC Customer A",
        ]) +
        field(
          "machine",
          "Thiết bị và địa điểm",
          "select",
          "",
          machines.map((x) => x.id + " · " + x.name + " / " + x.site),
        ) +
        dayField("reported", "Thời điểm khách báo", "2026-12-06T08:15") +
        dayField("received", "Thời điểm AIS nhận", "2026-12-06T08:20"),
      "Lưu yêu cầu",
      (v) => {
        if (v.received.slice(0, 10) !== "2026-12-06")
          throw Error(
            "Bộ mẫu đang mở ngày 06/12/2026. Chọn giờ nhận trong ngày này.",
          );
        if (v.received < v.reported)
          throw Error("Giờ AIS nhận phải bằng hoặc sau giờ khách báo.");
        ticketId = next(db.tickets, "YC");
        db.tickets.unshift({
          id: ticketId,
          name: v.name,
          machine: v.machine.split(" · ")[0],
          received: v.received,
          reported: v.reported,
          priority: "Chưa phân loại",
          status: "Mới tiếp nhận",
          sla: "Thiếu hạn",
          owner: "Chưa giao",
          events: [
            { name: "Khách báo", at: showDate(v.reported) },
            { name: "AIS nhận yêu cầu", at: showDate(v.received) },
          ],
        });
        q = "";
        slaFilter = "Tất cả";
        return "Đã tiếp nhận " + ticketId;
      },
    );
  if (a === "triage")
    edit(
      t.id,
      "Phân loại yêu cầu",
      field("priority", "Mức ưu tiên", "select", "Trung bình", [
        "Cao",
        "Trung bình",
        "Thấp",
      ]) +
        field("why", "Căn cứ phân loại", "textarea") +
        field("response", "Hạn phản hồi ngày nhận", "time", "09:30") +
        field("restore", "Hạn khôi phục ngày nhận", "time", "14:30"),
      "Lưu phân loại",
      (v) => {
        if (
          v.restore < v.response ||
          v.response < (t.received || "00:00").slice(-5)
        )
          throw Error("Hai hạn phải theo thứ tự sau thời điểm nhận.");
        t.response = v.response;
        t.restore = v.restore;
        t.sla = v.response < "08:45" ? "Trễ phản hồi" : "Trong hạn";
        t.status = "Đã phân loại";
        t.owner = "Điều phối";
        t.priority = v.priority;
        t.events.push({ name: "Đã phân loại", at: time(), note: v.why });
        return "Đã phân loại " + t.id;
      },
    );
  if (a === "reply" || a === "wait")
    edit(
      t.id,
      a === "wait" ? "Ghi nhận chờ" : "Phản hồi khách",
      field(
        "note",
        a === "wait" ? "Lý do và người theo tiếp" : "Nội dung phản hồi",
        "textarea",
      ) +
        (a === "wait"
          ? dayField("eta", "Dự kiến tiếp tục (ETA)", "2026-12-06T13:00")
          : ""),
      "Ghi nhận",
      (v) => {
        if (a === "wait") {
          t.previousSla = t.sla;
          t.wait = v.note;
          t.eta = v.eta;
          t.sla = "Đang chờ";
        } else if (t.sla === "Trễ phản hồi") {
          t.sla = "Trong hạn";
        }
        t.events.push({
          name: a === "wait" ? "Bắt đầu chờ" : "Đã phản hồi khách",
          at: time(),
          note:
            (a === "reply" && t.response && time() > t.response
              ? "Trễ hạn phản hồi " + t.response + " · "
              : "") + v.note,
        });
        return "Đã cập nhật " + t.id;
      },
    );
  if (a === "unwait") {
    t.wait = "";
    t.sla = t.previousSla || "Trong hạn";
    t.events.push({ name: "Kết thúc chờ", at: time() });
    persist();
    render();
  }
  if (a === "create-wo")
    edit(
      t.id,
      "Tạo gói công việc",
      field("name", "Phạm vi công việc", "text", t.name) +
        field(
          "skill",
          "Kỹ năng yêu cầu",
          "select",
          m.id === "EQ-002" ? "Bơm nước" : "Máy nén khí",
          ["Máy nén khí", "Bơm nước"],
        ),
      "Tạo và mở lịch",
      (v) => {
        workId = next(db.orders, "WO");
        db.orders.unshift({
          id: workId,
          name: v.name,
          skill: v.skill,
          source: t.id,
          machine: t.machine,
          status: "Chờ phân công",
          visits: [],
        });
        t.status = "Đang xử lý";
        t.events.push({ name: "Tạo " + workId, at: time() });
        mod = "M03";
        return "Đã bàn giao " + workId + " cho điều phối";
      },
    );
}

function workPage() {
  const techView = role === "tech",
    visible = db.orders.filter((w) => !techView || w.tech === person);
  if (!visible.some((w) => w.id === workId)) workId = visible[0]?.id;
  const w = getOrder();
  const selector = techView
    ? `<label>Kỹ thuật viên <select id="person">${technicians.map((t) => option(t.name, person)).join("")}</select></label>`
    : `<label>Ngày điều phối <input id="schedule-day" type="date" value="${esc(day)}"></label>`;
  const calendar = technicians
    .filter((t) => !techView || t.name === person)
    .map((t) => {
      const slots = db.orders.filter(
        (w) =>
          w.tech === t.name &&
          w.start.slice(0, 10) <= day &&
          w.end.slice(0, 10) >= day,
      );
      return panel(
        t.name,
        `<div class="pad"><small>${esc(t.skill)}</small>${slots.map((w) => `<div class="slot">${esc(w.start.slice(11))} – ${esc(w.end.slice(11))}${btn(w.id, "work", w.id)}</div>`).join("") || '<p class="meta">Chưa có lịch ngày này</p>'}</div>`,
      );
    })
    .join("");
  const rows = visible
    .map((o) =>
      record(
        o.id,
        o.name,
        `${machine(o.machine).name} · ${o.tech || "Chưa giao người"}`,
        o.status,
        "work",
        w === o,
      ),
    )
    .join("");
  const info = w
    ? `<div class="line"><span class="id">${esc(w.id)}</span>${pill(w.status)}</div><h2>${esc(w.name)}</h2>${facts(
        [
          ["Thiết bị", machine(w.machine).name],
          ["Kỹ năng cần", w.skill],
          ["Kỹ thuật viên", w.tech || "Chưa phân công"],
          ["Bắt đầu", showDate(w.start)],
          ["Kết thúc", showDate(w.end)],
        ],
      )}<h3>Nhật ký hiện trường</h3>${w.visits.length ? w.visits.map((v, i) => `<div class="hint">Lần ${i + 1} · ${esc(showDate(v.start))} → ${esc(v.end ? showDate(v.end) : "Đang thực hiện")}${v.hours != null ? `<br>${esc(v.hours)} giờ · ${esc(v.note)}` : ""}</div>`).join("") : empty("Chưa ghi nhận lượt đến.")}${w.recovery ? facts([["Kết quả chạy thử", w.recovery]]) : ""}${w.visits.some((v) => v.hours != null) ? facts([["Tổng giờ công", w.visits.reduce((s, v) => s + (v.hours || 0), 0) + " giờ"]]) : ""}${actions(!techView && ["Chờ phân công", "Đã phân công"].includes(w.status) && btn(w.start ? "Đổi lịch" : "Phân công", "assign", "", true), techView && ["Đã phân công", "Cần quay lại"].includes(w.status) && btn("Bắt đầu lượt đến", "visit-start", "", true), techView && w.status === "Đang thực hiện" && btn("Kết thúc lượt đến", "visit-end", "", true), techView && w.status === "Đã xong tại hiện trường" && btn("Ghi nhận khôi phục", "restore", "", true), !techView && btn("Nguồn " + w.source, "source", w.source))}`
    : empty("Kỹ thuật viên này chưa có gói công việc.");
  return (
    title(
      "M03 / Điều phối",
      techView ? "Việc của kỹ thuật viên" : "Lịch điều phối",
      techView
        ? "Ghi giờ thực tế và kết quả của từng lượt đến."
        : "Chọn gói công việc để kiểm tra người và khung giờ trước khi giao.",
    ) +
    `<div class="tools section">${selector}</div><div class="schedule">${calendar}</div><div class="grid">${panel(techView ? "Việc được giao" : "Gói công việc", rows || empty("Chưa có công việc."), `${visible.length} gói`)}${detail(info)}</div>`
  );
}
function checkAssignment(w, v) {
  if (v.end <= v.start) throw Error("Giờ kết thúc phải sau giờ bắt đầu.");
  if (technicians.find((t) => t.name === v.tech)?.skill !== w.skill)
    throw Error(`${v.tech} không có kỹ năng ${w.skill}.`);
  const clash = db.orders.find(
    (o) => o !== w && o.tech === v.tech && v.start < o.end && o.start < v.end,
  );
  if (clash)
    throw Error(
      `Trùng lịch ${clash.id} (${showDate(clash.start)} → ${showDate(clash.end)}).`,
    );
}
function workAction(a) {
  const w = getOrder();
  if (a === "assign") {
    edit(
      w.id,
      "Phân công kỹ thuật viên",
      facts([
        ["Kỹ năng cần", w.skill],
        [
          "Lịch hiện tại",
          w.tech ? `${w.tech} · ${showDate(w.start)}` : "Chưa xếp lịch",
        ],
      ]) +
        field(
          "tech",
          "Kỹ thuật viên",
          "select",
          w.tech || "Minh An",
          technicians.map((t) => t.name),
        ) +
        dayField("start", "Từ", w.start || day + "T09:00") +
        dayField("end", "Đến", w.end || day + "T10:00") +
        btn("Kiểm tra lịch và kỹ năng", "precheck") +
        '<p id="check-result" class="feedback" role="status"></p>',
      "Lưu phân công",
      (v) => {
        checkAssignment(w, v);
        Object.assign(w, {
          tech: v.tech,
          start: v.start,
          end: v.end,
          status: "Đã phân công",
        });
        day = v.start.slice(0, 10);
        return "Đã cập nhật lịch " + w.id;
      },
    );
  }
  if (a === "visit-start")
    edit(
      w.id,
      "Bắt đầu lượt đến",
      dayField("start", "Có mặt lúc", w.visits.at(-1)?.end || w.start),
      "Bắt đầu",
      (v) => {
        if (w.visits.at(-1)?.end > v.start)
          throw Error("Lượt mới cần bắt đầu sau khi kết thúc lượt trước.");
        w.visits.push({ start: v.start });
        w.status = "Đang thực hiện";
        return "Đã mở lượt đến";
      },
    );
  if (a === "visit-end") {
    const visit = w.visits.at(-1),
      start = visit.start.includes("T")
        ? visit.start
        : w.start.slice(0, 10) + "T" + visit.start;
    edit(
      w.id,
      "Kết thúc lượt đến",
      facts([["Bắt đầu thực tế", showDate(start)]]) +
        dayField("end", "Rời hiện trường lúc", w.end) +
        field("hours", "Số giờ công", "number", "1") +
        field("note", "Việc đã làm", "textarea") +
        field(
          "status",
          "Kết quả lượt đến",
          "select",
          "Đã xong tại hiện trường",
          ["Đã xong tại hiện trường", "Cần quay lại"],
        ),
      "Lưu lượt đến",
      (v) => {
        const max = (new Date(v.end) - new Date(start)) / 3600000;
        if (!(max > 0) || Number(v.hours) > max)
          throw Error("Giờ công phải nằm trong thời lượng của lượt đến.");
        Object.assign(visit, {
          end: v.end,
          hours: Number(v.hours),
          note: v.note,
        });
        w.status = v.status;
        return "Đã lưu giờ công và kết quả";
      },
    );
  }
  if (a === "restore")
    edit(
      w.id,
      "Ghi nhận khôi phục",
      field("reading", "Áp suất đo sau chạy thử (bar)", "number") +
        field("note", "Tiêu chí đạt và kết quả chạy thử", "textarea"),
      "Chuyển chờ nghiệm thu",
      (v) => {
        w.recovery = v.reading + " bar · " + v.note + " · " + person;
        w.status = "Chờ nghiệm thu";
        const t = db.tickets.find((t) => t.id === w.source);
        if (t) {
          t.status = "Đã khôi phục";
          t.wait = "";
          t.sla =
            t.restore && w.visits.at(-1).end.slice(-5) > t.restore
              ? "Trễ khôi phục"
              : t.restore
                ? "Trong hạn"
                : "Thiếu hạn";
          t.events.push({
            name: "Đã khôi phục",
            at: showDate(w.visits.at(-1).end),
            note: v.note,
          });
        }
        return "Đã chuyển " + w.id + " sang chờ nghiệm thu";
      },
    );
}
const paneNames = {
  machines: "Hồ sơ máy",
  periods: "Kỳ bảo trì",
  findings: "Bất thường",
};
let machineQuery = "";
function machineRows() {
  const search = machineQuery.trim().toLocaleLowerCase("vi");
  return (
    machines
      .filter((x) =>
        [x.id, x.name, x.serial, x.site]
          .join(" ")
          .toLocaleLowerCase("vi")
          .includes(search),
      )
      .map((x) => {
        const due = db.periods
          .filter((p) => p.machine === x.id && p.status !== "Hoàn thành")
          .sort((a, b) => a.due.localeCompare(b.due))[0];
        const count = db.findings.filter(
          (f) =>
            f.machine === x.id &&
            ["Mới phát hiện", "Cần sửa chữa", "Theo dõi"].includes(f.status),
        ).length;
        return record(
          x.id,
          x.name,
          x.serial +
            " · " +
            x.site +
            " · " +
            (due ? "Kỳ tới " + due.due : "Chưa xếp kỳ") +
            " · " +
            count +
            " bất thường mở",
          x.model,
          "machine",
          x.id === machineId,
        );
      })
      .join("") ||
    empty("Không tìm thấy thiết bị. Thử mã máy, serial hoặc địa điểm khác.")
  );
}
function assetPage() {
  const p = getPM(),
    f = getFinding(),
    m = machine(machineId);
  const tabs = Object.entries(paneNames)
    .map(
      ([id, name]) =>
        `<button data-act="pane" data-id="${id}" class="${id === pane ? "selected" : ""}">${name}</button>`,
    )
    .join("");
  let rows, info;
  if (pane === "machines") {
    rows = `<div class="tools"><input id="machine-search" aria-label="Tìm máy" placeholder="Tìm mã máy, serial, tên hoặc site…" value="${esc(machineQuery)}"></div><div id="machine-results">${machineRows()}</div>`;
    const pm = db.periods.filter((x) => x.machine === m.id),
      wo = db.orders.filter((x) => x.machine === m.id),
      fs = db.findings.filter((x) => x.machine === m.id);
    info = `<span class="id">${m.id}</span><h2>${m.name}</h2>${facts([
      ["Số sê-ri", m.serial],
      ["Model", m.model],
      ["Vị trí lắp", m.site],
    ])}<h3>Lịch bảo trì của máy</h3>${pm.map((x) => record(x.id, "Hạn " + x.due, x.tech, x.status, "pm", false)).join("") || empty("Chưa có kỳ bảo trì.")}<h3>Lịch sử công việc và bất thường</h3>${actions(...wo.filter((x) => role !== "tech" || x.tech === person).map((x) => btn(x.id, "go-wo", x.id)), ...fs.map((x) => btn(x.id, "finding", x.id)))}${!wo.length && !fs.length ? empty("Chưa có hồ sơ liên quan.") : ""}`;
  } else if (pane === "periods") {
    rows = db.periods
      .map((x) =>
        record(
          x.id,
          machine(x.machine).name,
          "Hạn " + x.due + " · " + x.tech,
          x.status,
          "pm",
          x === p,
        ),
      )
      .join("");
    info = `<div class="line"><span class="id">${p.id}</span>${pill(p.status)}</div><h2>${esc(machine(p.machine).name)}</h2>${facts(
      [
        ["Kỹ thuật viên", p.tech],
        ["Hạn thực hiện", p.due],
        ...(p.oldDue
          ? [
              ["Hạn gốc", p.oldDue],
              ["Lý do dời", p.reason],
            ]
          : []),
        ...(p.result
          ? [
              ["Áp suất (bar)", p.pressure],
              ["Độ rung (mm/s)", p.vibration],
              ["Kết quả", p.result],
            ]
          : []),
      ],
    )}${actions(btn("Hồ sơ máy", "machine", p.machine), p.status !== "Hoàn thành" && role === "dispatch" && btn("Dời kỳ", "postpone"), p.status !== "Hoàn thành" && role === "tech" && p.tech === person && btn("Điền checklist", "checklist", "", true), ...db.findings.filter((x) => x.pm === p.id).map((x) => btn("Mở " + x.id, "finding", x.id)))}${p.status !== "Hoàn thành" && role === "dispatch" ? `<p class="hint">Chọn vai trò Kỹ thuật viên (${esc(p.tech)}) để ghi chỉ số cho kỳ này.</p>` : ""}`;
  } else {
    rows = db.findings
      .map((x) =>
        record(
          x.id,
          x.name,
          machine(x.machine).name,
          x.status,
          "finding",
          x === f,
        ),
      )
      .join("");
    info = `<div class="line"><span class="id">${f.id}</span>${pill(f.status)}</div><h2>${esc(f.name)}</h2>${facts(
      [
        ["Thiết bị", machine(f.machine).name],
        ["Nguồn", f.pm],
        ["Phụ trách", f.owner],
        ["Đánh giá", f.level || "Chưa phân loại"],
      ],
    )}${actions(btn("Mở kỳ " + f.pm, "pm", f.pm), role === "dispatch" && f.status === "Mới phát hiện" && btn("Phân loại bất thường", "classify", "", true), role === "dispatch" && f.status === "Cần sửa chữa" && btn("Tạo gói sửa chữa", "repair", "", true), f.work && (role !== "tech" || db.orders.find((w) => w.id === f.work)?.tech === person) && btn("Mở " + f.work, "go-wo", f.work))}`;
  }
  return (
    title(
      "M04 / Quản lý thiết bị",
      "Thiết bị & bảo trì",
      "Theo dõi từng máy từ kỳ kiểm tra đến bất thường và gói sửa chữa.",
    ) +
    `<div class="tabs">${tabs}</div>${role === "tech" ? `<div class="tools section"><label>Kỹ thuật viên <select id="person">${technicians.map((t) => option(t.name, person)).join("")}</select></label></div>` : ""}<div class="grid">${panel(paneNames[pane], rows)}${detail(info)}</div>`
  );
}
function assetAction(a) {
  const p = getPM(),
    f = getFinding();
  if (a === "postpone")
    edit(
      p.id,
      "Dời kỳ bảo trì",
      facts([["Hạn hiện tại", p.due]]) +
        dayField("due", "Hạn mới", p.due, "date") +
        field("reason", "Lý do dời kỳ", "textarea"),
      "Lưu hạn mới",
      (v) => {
        if (v.due <= p.due) throw Error("Chọn hạn mới sau hạn hiện tại.");
        p.oldDue = p.oldDue || p.due;
        p.due = v.due;
        p.reason = v.reason;
        return "Đã cập nhật hạn bảo trì";
      },
    );
  if (a === "checklist")
    edit(
      p.id,
      "Checklist bảo trì",
      field("pressure", "Áp suất (bar)", "number") +
        field("vibration", "Độ rung (mm/s)", "number") +
        field("result", "Kết luận tại máy", "select", "Đạt", [
          "Đạt",
          "Bất thường",
        ]) +
        '<label>Mô tả khi có bất thường<textarea name="note"></textarea></label>',
      "Hoàn thành kỳ",
      (v) => {
        if (v.result === "Bất thường" && !v.note)
          throw Error("Nhập hiện tượng để điều phối có thể xử lý.");
        Object.assign(p, {
          pressure: v.pressure,
          vibration: v.vibration,
          result: v.result,
          status: "Hoàn thành",
        });
        if (v.result === "Bất thường") {
          findingId = next(db.findings, "BT");
          db.findings.unshift({
            id: findingId,
            machine: p.machine,
            pm: p.id,
            name: v.note,
            owner: "Điều phối",
            status: "Mới phát hiện",
          });
          pane = "findings";
          return "Đã lưu checklist và tạo " + findingId;
        }
        return "Đã hoàn thành " + p.id;
      },
    );
  if (a === "classify")
    edit(
      f.id,
      "Phân loại bất thường",
      field("level", "Mức độ", "select", "Trung bình", [
        "Cao",
        "Trung bình",
        "Thấp",
      ]) +
        field("status", "Hướng xử lý", "select", "Cần sửa chữa", [
          "Cần sửa chữa",
          "Theo dõi",
          "Không có lỗi",
        ]),
      "Lưu phân loại",
      (v) => {
        f.level = v.level;
        f.status = v.status;
        return "Đã phân loại " + f.id;
      },
    );
  if (a === "repair")
    edit(
      f.id,
      "Tạo gói sửa chữa",
      field("name", "Nội dung sửa chữa", "text", f.name) +
        field(
          "skill",
          "Kỹ năng cần",
          "select",
          f.machine === "EQ-002" ? "Bơm nước" : "Máy nén khí",
          technicians.slice(0, 2).map((t) => t.skill),
        ),
      "Tạo và mở gói",
      (v) => {
        workId = next(db.orders, "WO");
        db.orders.unshift({
          id: workId,
          name: v.name,
          machine: f.machine,
          source: f.id,
          skill: v.skill,
          status: "Chờ phân công",
          visits: [],
        });
        f.work = workId;
        f.status = "Đã tạo gói sửa";
        mod = "M03";
        return "Đã tạo " + workId + " từ " + f.id;
      },
    );
}
const labels = {
  response: "Phản hồi đúng SLA",
  first: "Sửa xong lần đầu",
  pm: "Bảo trì đúng hạn",
  revenue: "Doanh thu ghi nhận",
};
const archives = {
  response: [
    ["YC-021", "Phản hồi trước hạn 08:10", 1],
    ["YC-023", "Phản hồi đúng hạn 08:10", 1],
    ["YC-018", "Phản hồi sau hạn 07:45", 0],
    ["YC-016", "Bổ sung sau chốt · trễ 18 phút", 0],
    ["YC-015", "Bổ sung sau chốt · trễ 9 phút", 0],
  ],
  first: [
    ["WO-010", "Đã khôi phục sau một lượt đến", 1],
    ["WO-009", "Cần lượt thứ hai để thay van", 0],
    ["WO-007", "Bổ sung sau chốt · hai lượt đến", 0],
  ],
  pm: [
    ["PM-011", "Hoàn thành trong ngày đến hạn", 1],
    ["PM-010", "Hoàn thành muộn hai ngày", 0],
  ],
  revenue: [
    ["HĐ-007", "Hóa đơn đã ghi sổ", 120],
    ["HĐ-008", "Hóa đơn nháp", 0],
  ],
};
function archived(metricId, v) {
  if (metricId === "revenue" && v === 2)
    return [
      ["HĐ-007", "Hóa đơn đã hủy sau lần chốt đầu", 0],
      ["HĐ-008", "Hóa đơn nháp", 0],
    ];
  const rows = archives[metricId];
  return rows.slice(
    0,
    v === 1 ? { response: 3, first: 2 }[metricId] || rows.length : rows.length,
  );
}
function score(id, v) {
  const rows = archived(id, v),
    n = rows.reduce((sum, r) => sum + r[2], 0);
  return id === "revenue" ? n + " tr ₫" : `${n}/${rows.length} · ${Math.round(n * 100 / rows.length)}%`;
}
function liveSections() {
  return [
    [
      "open",
      "Yêu cầu đang mở",
      db.tickets
        .filter((t) => t.status !== "Đã khôi phục")
        .map((t) => [t.id, t.name, t.sla, "go-ticket"]),
    ],
    [
      "queue",
      "Chờ phân công",
      db.orders
        .filter((o) => o.status === "Chờ phân công")
        .map((o) => [o.id, o.name, o.status, "go-wo"]),
    ],
    [
      "due",
      "Kỳ cần thực hiện",
      db.periods
        .filter((p) => p.status !== "Hoàn thành")
        .map((p) => [p.id, machine(p.machine).name, "Hạn " + p.due, "go-pm"]),
    ],
    [
      "finding",
      "Bất thường mới",
      db.findings
        .filter((f) => f.status === "Mới phát hiện")
        .map((f) => [f.id, f.name, f.status, "go-finding"]),
    ],
  ];
}
let liveId = "open";
function reportPage() {
  const tabs = `<div class="tabs">${(role === "finance"
    ? [["archive", "Kỳ đã chốt"]]
    : [
        ["live", "Đang vận hành"],
        ["archive", "Kỳ đã chốt"],
      ]
  )
    .map(
      ([id, l]) =>
        `<button data-act="mode" data-id="${id}" class="${id === kpiMode ? "selected" : ""}">${l}</button>`,
    )
    .join("")}</div>`;
  const heading = title(
    "M08 / Báo cáo",
    "Báo cáo dịch vụ",
    "Chọn một chỉ số để xem những hồ sơ đã tạo nên con số đó.",
  );
  if (kpiMode === "live") {
    const sections = liveSections(),
      s = sections.find((x) => x[0] === liveId);
    return (
      heading +
      tabs +
      `<div class="metrics">${sections.map(([id, l, rows]) => metric(l, rows.length, "live", id, id === liveId)).join("")}</div>${panel(s[1], s[2].map(([id, l, status, act]) => record(id, l, "Mở hồ sơ vận hành", status, act, false)).join("") || empty("Không có hồ sơ trong nhóm này."), "Dữ liệu của tab hiện tại")}`
    );
  }
  const keys = Object.keys(labels).filter(
      (id) => id !== "revenue" || role === "finance",
    ),
    financial = kpi === "revenue",
    rows = archived(kpi, version).filter(
      (r) => bucket === "all" || (bucket === "yes") === r[2] > 0,
    );
  const diff = compare
    ? panel(
        "So sánh hai lần chốt",
        `<div class="pad"><table class="compare"><thead><tr><th>Chỉ số</th><th>v1</th><th>v2</th></tr></thead><tbody>${keys.map((id) => `<tr><td>${labels[id]}</td><td>${score(id, 1)}</td><td>${score(id, 2)}</td></tr>`).join("")}</tbody></table></div>`,
      )
    : "";
  return (
    heading +
    tabs +
    `<div class="tools section"><strong>Tháng 11/2026</strong><label>Phiên bản <select id="version"><option value="1" ${version === 1 ? "selected" : ""}>v1 · Chốt lần đầu</option><option value="2" ${version === 2 ? "selected" : ""}>v2 · Chốt bổ sung</option></select></label>${btn(compare ? "Ẩn so sánh" : "So sánh v1 và v2", "compare")}</div><div class="metrics">${keys.map((id) => metric(labels[id], score(id, version), "kpi", id, kpi === id, id === "revenue" ? "Triệu đồng" : "Số đạt / số đủ điều kiện")).join("")}</div>${diff}${panel(labels[kpi], `<div class="tools"><label>Hồ sơ <select id="bucket"><option value="all">Tất cả</option><option value="yes" ${bucket === "yes" ? "selected" : ""}>${financial ? "Ghi nhận" : "Đạt"}</option><option value="no" ${bucket === "no" ? "selected" : ""}>${financial ? "Không ghi nhận" : "Chưa đạt"}</option></select></label></div>${rows.map((r) => record(r[0], r[1], `Tháng 11/2026 · Bản chốt v${version}`, financial ? r[2] + " tr ₫" : r[2] ? "Đạt" : "Chưa đạt", "evidence", false)).join("") || empty("Chưa có hồ sơ khớp bộ lọc.")}`, `${rows.length} hồ sơ`)}${financial ? '<p class="hint">Chỉ hóa đơn đã ghi sổ đóng góp vào doanh thu. Dòng nháp và dòng hủy có giá trị ghi nhận bằng 0.</p>' : ""}`
  );
}
function showEvidence(id) {
  const r = archived(kpi, version).find((r) => r[0] === id);
  edit(
    `M08 · Tháng 11/2026 · v${version}`,
    id,
    facts([
      ["Chỉ số", labels[kpi]],
      ["Căn cứ", r[1]],
      ["Đóng góp", kpi === "revenue" ? r[2] + " triệu đồng" : r[2] + " / 1"],
    ]),
    "Đóng",
    () => null,
  );
}
function render() {
  const available =
    role === "tech"
      ? ["M03", "M04"]
      : role === "finance"
        ? ["M08"]
        : Object.keys(mods);
  $("#navigation").innerHTML = available
    .map(
      (id) =>
        `<button data-act="module" data-id="${id}" ${mod === id ? 'aria-current="page"' : ""}><span class="navcode">${id}</span>${mods[id]}</button>`,
    )
    .join("");
  $("#crumb").textContent = mods[mod];
  $("#role").value = role;
  $("#content").innerHTML = {
    M02: ticketPage,
    M03: workPage,
    M04: assetPage,
    M08: reportPage,
  }[mod]();
}
function openSource(id) {
  if (id.startsWith("YC-")) {
    ticketId = id;
    if (!filteredTickets().some((ticket) => ticket.id === id)) {
      q = "";
      slaFilter = "Tất cả";
    }
    route("M02");
  }
  if (id.startsWith("BT-")) {
    findingId = id;
    pane = "findings";
    route("M04");
  }
}
function values() {
  return Object.fromEntries(
    [...new FormData(form)].map(([k, v]) => [k, v.trim()]),
  );
}
document.addEventListener("click", (e) => {
  const button = e.target.closest("button");
  if (!button) return;
  if (button.hasAttribute("data-close")) {
    cancel();
    return;
  }
  const a = button.dataset.act,
    id = button.dataset.id;
  if (!a) return;
  switch (a) {
    case "module":
      route(id);
      return;
    case "ticket":
      ticketId = id;
      break;
    case "sla":
      slaFilter = id;
      break;
    case "go-ticket":
    case "source":
      openSource(id);
      return;
    case "go-wo":
      workId = id;
      route("M03");
      return;
    case "go-pm":
    case "pm":
      pane = "periods";
      pmId = id;
      route("M04");
      focusDetail();
      return;
    case "go-finding":
    case "finding":
      pane = "findings";
      findingId = id;
      route("M04");
      focusDetail();
      return;
    case "work":
      workId = id;
      break;
    case "pane":
      pane = id;
      break;
    case "machine":
      pane = "machines";
      machineId = id;
      break;
    case "mode":
      kpiMode = id;
      break;
    case "live":
      liveId = id;
      break;
    case "kpi":
      kpi = id;
      bucket = "all";
      break;
    case "compare":
      compare = !compare;
      break;
    case "evidence":
      showEvidence(id);
      return;
    case "precheck": {
      const out = $("#check-result");
      try {
        if (!form.reportValidity()) return;
        checkAssignment(getOrder(), values());
        out.textContent = "Có thể phân công. Kỹ năng phù hợp và lịch trống.";
      } catch (err) {
        out.textContent = err.message;
      }
      return;
    }
    default:
      if (mod === "M02") ticketAction(a);
      if (mod === "M03") workAction(a);
      if (mod === "M04") assetAction(a);
      return;
  }
  render();
  if (["ticket", "machine", "work"].includes(a)) focusDetail();
});
document.addEventListener("change", (e) => {
  switch (e.target.id) {
    case "role":
      role = e.target.value;
      kpi = "response";
      bucket = "all";
      kpiMode = role === "finance" ? "archive" : "live";
      route(role === "tech" ? "M03" : role === "finance" ? "M08" : "M02");
      return;
    case "person":
      person = e.target.value;
      break;
    case "schedule-day":
      day = e.target.value || "2026-12-06";
      break;
    case "version":
      version = Number(e.target.value);
      break;
    case "bucket":
      bucket = e.target.value;
      break;
    case "sla-select":
      slaFilter = e.target.value;
      break;
    default:
      return;
  }
  render();
});
document.addEventListener("input", (e) => {
  if (e.target.id === "machine-search") {
    machineQuery = e.target.value;
    $("#machine-results").innerHTML = machineRows();
  }
  if (e.target.id === "search") {
    q = e.target.value;
    const page = document.createElement("template");
    page.innerHTML = ticketPage();
    $("#results").replaceChildren(
      ...page.content.querySelector("#results").childNodes,
    );
    $("#detail").replaceWith(page.content.querySelector("#detail"));
  }
  if (form.contains(e.target)) {
    dirty = true;
    $("#form-error").textContent = "";
    if ($("#check-result")) $("#check-result").textContent = "";
  }
});
form.addEventListener("submit", (e) => {
  e.preventDefault();
  try {
    const v = values();
    if ([...form.querySelectorAll("[required]")].some((el) => !v[el.name]))
      throw Error("Điền đủ các trường bắt buộc.");
    const msg = handler(v);
    dlg.close();
    if (msg) {
      persist();
      render();
      notice(msg);
    }
  } catch (err) {
    $("#form-error").textContent = err.message;
  }
});
dlg.addEventListener("cancel", (e) => {
  e.preventDefault();
  cancel();
});
$("#reset").onclick = () => {
  if (window.confirm("Đặt lại toàn bộ dữ liệu mẫu trong tab này?")) {
    sessionStorage.removeItem(key);
    location.reload();
  }
};
render();
