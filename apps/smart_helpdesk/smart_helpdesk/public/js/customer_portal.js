/* ERP customer portal. Layout informed by saas/P3; all writes retain the SHD command boundary. */
frappe.ready(async () => {
  "use strict";
  const content = document.querySelector("#portal-content");
  const status = document.querySelector("#portal-status");
  const dialog = document.querySelector("#portal-confirm");
  let generation = 0,
    timezone = "Asia/Ho_Chi_Minh",
    subjectLimit = 140;
  const states = {
    Received: "Đã tiếp nhận",
    Active: "Đang xử lý",
    Closed: "Đã đóng",
    Restored: "Đã khôi phục",
    Accepted: "Đã nghiệm thu",
    Planned: "Đã lập kế hoạch",
    Assigned: "Đã phân công",
    "In progress": "Đang thực hiện",
    "Technically complete": "Hoàn tất kỹ thuật",
    "Customer accepted": "Khách đã nghiệm thu",
    "Awaiting approval": "Chờ duyệt",
    Approved: "Đã duyệt",
    Rejected: "Đã từ chối",
    Superseded: "Đã có bản thay thế",
    Revoked: "Đã thu hồi",
    Paid: "Đã thanh toán",
    Unpaid: "Chưa thanh toán",
    "Partly paid": "Thanh toán một phần",
    Overdue: "Quá hạn",
    Repair: "Sửa chữa",
    PM: "Bảo trì định kỳ",
    Consultation: "Tư vấn",
  };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const label = (value) => states[value] || value || "Chưa xác định";
  const date = (value) =>
    value
      ? new Intl.DateTimeFormat("vi-VN", {
          dateStyle: "medium",
          ...(value.includes("T") ? { timeStyle: "short" } : {}),
          timeZone: value.includes("T") ? timezone : "UTC",
        }).format(new Date(value))
      : "Chưa xác định";
  const money = (value, currency = "VND") =>
    new Intl.NumberFormat("vi-VN", { style: "currency", currency }).format(
      Number(value)
    );
  const link = (text, href, cls = "") => {
    const a = el("a", cls, text);
    a.href = href;
    return a;
  };
  const button = (text, fn, cls = "") => {
    const b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  };
  const badge = (value, custom) =>
    el(
      "span",
      "badge " +
        (/Paid|Approved|accepted|Accepted|Closed/.test(value)
          ? "success"
          : /Rejected|Revoked|Overdue/.test(value)
          ? "error"
          : /approval|Restored|Partly/.test(value)
          ? "warning"
          : ""),
      custom || label(value)
    );
  const api = async (method, args = {}, legacy = false) => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      const name =
        "smart_helpdesk." +
        (legacy ? "portal_queries." : "portal_workspace.") +
        method;
      const response = await fetch("/api/method/" + name, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-Frappe-CSRF-Token": frappe.csrf_token,
        },
        body: JSON.stringify(args),
        signal: controller.signal,
      });
      if (!response.ok)
        throw Object.assign(new Error("Portal read unavailable"), {
          status: response.status,
        });
      const result = await response.json();
      if (!result.message) throw new Error("Portal read unavailable");
      timezone = result.message.timezone || timezone;
      return result.message;
    } finally {
      clearTimeout(timeout);
    }
  };
  const heading = (title, description, action) => {
    const box = el("div", "portal-heading"),
      text = el("div");
    text.append(el("h1", "", title), el("p", "", description));
    box.append(text);
    if (action) box.append(action);
    return box;
  };
  const card = (title) => {
    const node = el("section", "portal-card");
    if (title) node.append(el("h2", "", title));
    return node;
  };
  const empty = (text) => el("p", "portal-empty", text);
  const details = (items) => {
    const list = el("dl", "portal-details");
    for (const [name, value] of items) {
      const block = el("div");
      block.append(el("dt", "", name), el("dd", "", value ?? "Chưa xác định"));
      list.append(block);
    }
    return list;
  };
  const table = (headers, rows) => {
    const wrap = el("div", "portal-table-wrap"),
      t = el("table", "portal-table"),
      head = el("thead"),
      tr = el("tr");
    for (const h of headers) tr.append(el("th", "", h));
    head.append(tr);
    t.append(head);
    const body = el("tbody");
    for (const row of rows) {
      const r = el("tr");
      for (const value of row) {
        const cell = el("td");
        if (value instanceof Node) cell.append(value);
        else cell.textContent = value ?? "—";
        r.append(cell);
      }
      body.append(r);
    }
    t.append(body);
    wrap.append(t);
    return wrap;
  };
  const metric = (title, value, note) => {
    const n = el("div", "portal-metric");
    n.append(
      el("p", "", title),
      el("strong", "", String(value)),
      el("small", "", note)
    );
    return n;
  };
  const listLink = (title, id, kind, note) => {
    const n = el("div");
    n.append(link(title, "#" + kind + "/" + encodeURIComponent(id)));
    if (note) n.append(el("small", "", note));
    return n;
  };
  function failure(error) {
    const code = error?.status || error?.xhr?.status;
    const box = el("div", "portal-error");
    box.setAttribute("role", "alert");
    box.append(
      el(
        "p",
        "",
        code === 403
          ? "Bạn không có quyền xem hồ sơ này hoặc quyền đã thay đổi."
          : code === 401
          ? "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."
          : "Không tải được dữ liệu. Vui lòng thử lại; dữ liệu chưa tải không được tính là trống."
      )
    );
    box.append(button("Thử lại", () => route(), "secondary"));
    if (code === 401)
      box.append(
        link("Đăng nhập khách hàng", "/login?redirect-to=/shd_portal")
      );
    return box;
  }
  const pager = (page, href) => {
    const n = el("div", "portal-pagination");
    n.append(
      page.offset
        ? link("← Trang trước", href(Math.max(0, page.offset - page.limit)))
        : el("span")
    );
    n.append(
      el("span", "", `Trang ${Math.floor(page.offset / page.limit) + 1}`)
    );
    if (page.has_more)
      n.append(link("Trang tiếp →", href(page.offset + page.limit)));
    return n;
  };
  function requestTable(items) {
    return items.length
      ? table(
          ["Yêu cầu", "Địa điểm", "Trạng thái", "Tiếp nhận"],
          items.map((r) => [
            listLink(r.subject, r.name, "request", r.name),
            r.site_title,
            badge(r.status),
            date(r.received_at),
          ])
        )
      : empty("Chưa có yêu cầu phù hợp. Bạn có thể gửi yêu cầu bảo trì mới.");
  }
  function balances(items) {
    const box = card("Công nợ dịch vụ");
    if (!items.length) {
      box.append(
        empty(
          "Chưa có hóa đơn dịch vụ đã phát hành trong phạm vi tài chính được cấp."
        )
      );
      return box;
    }
    const grid = el("div", "portal-balance");
    for (const row of items) {
      const n = el("div");
      n.append(
        el("p", "", `Còn phải thanh toán · ${row.currency}`),
        el("strong", "portal-money", money(row.outstanding, row.currency)),
        el("p", "", `Trong đó quá hạn: ${money(row.overdue, row.currency)}`)
      );
      grid.append(n);
    }
    box.append(
      grid,
      el(
        "p",
        "entry-help",
        "Số dư theo hóa đơn ERPNext đã phát hành, bao gồm các khoản thanh toán và đối trừ đã ghi nhận."
      )
    );
    return box;
  }
  async function dashboard() {
    const { data } = await api("dashboard"),
      box = el("div");
    box.append(
      heading(
        "Tổng quan dịch vụ",
        "Theo dõi công việc, thiết bị và thông tin dịch vụ của doanh nghiệp bạn.",
        link("+ Gửi yêu cầu", "#new", "portal-button")
      )
    );
    const counts = Object.fromEntries(
        data.counts.map((r) => [r.status, Number(r.total)])
      ),
      metrics = el("div", "portal-metrics");
    metrics.append(
      metric(
        "Yêu cầu đang xử lý",
        (counts.Received || 0) + (counts.Active || 0),
        "Đã tiếp nhận và đang thực hiện"
      ),
      metric(
        "Đã khôi phục",
        counts.Restored || 0,
        "Theo dõi tiến độ nghiệm thu"
      ),
      metric("Thiết bị", data.equipment, "Trong phạm vi được cấp"),
      metric("Hợp đồng còn hiệu lực", data.agreements, "Tại thời điểm hiện tại")
    );
    box.append(metrics, balances(data.balances));
    const recent = card();
    const top = el("div", "portal-card-header");
    top.append(
      el("h2", "", "Yêu cầu gần đây"),
      link("Xem tất cả →", "#requests")
    );
    recent.append(top, requestTable(data.recent));
    box.append(recent);
    return box;
  }
  async function requestsView(params) {
    const offset = Number(params.get("offset") || 0),
      search = params.get("search") || "",
      equipment = params.get("equipment") || "";
    const { data, page } = await api("requests", { offset, search, equipment }),
      box = el("div");
    box.append(
      heading(
        "Yêu cầu dịch vụ",
        "Xem tình trạng tiếp nhận, xử lý và nghiệm thu.",
        link("+ Gửi yêu cầu", "#new", "portal-button")
      )
    );
    const form = el("form", "portal-search"),
      input = el("input");
    input.type = "search";
    input.placeholder = "Tìm theo nội dung yêu cầu";
    input.setAttribute("aria-label", "Tìm yêu cầu");
    input.maxLength = 140;
    input.value = search;
    const submit = el("button", "", "Tìm kiếm");
    submit.type = "submit";
    form.append(input, submit);
    form.onsubmit = (e) => {
      e.preventDefault();
      location.hash =
        "requests?" +
        new URLSearchParams({
          search: input.value,
          ...(equipment ? { equipment } : {}),
        });
    };
    box.append(form);
    const section = card();
    section.append(
      requestTable(data.items),
      pager(
        page,
        (n) =>
          "#requests?" +
          new URLSearchParams({
            offset: n,
            search,
            ...(equipment ? { equipment } : {}),
          })
      )
    );
    box.append(section);
    return box;
  }
  async function agreementList(params) {
    const { data, page } = await api("agreements", {
        offset: Number(params.get("offset") || 0),
      }),
      box = el("div");
    box.append(
      heading("Hợp đồng dịch vụ", "Phạm vi dịch vụ, thời hạn và cam kết xử lý.")
    );
    const section = card();
    section.append(
      data.items.length
        ? table(
            ["Hợp đồng", "Địa điểm", "Dịch vụ", "Hiệu lực", "Trạng thái"],
            data.items.map((r) => [
              listLink(r.title, r.name, "agreement", r.name),
              r.site_title,
              label(r.service_type),
              `${date(r.valid_from)} – ${date(r.valid_until)}`,
              badge(
                r.status,
                r.status === "Revoked"
                  ? "Đã thu hồi"
                  : r.effective
                  ? "Đang hiệu lực"
                  : "Ngoài thời hạn"
              ),
            ])
          )
        : empty("Chưa có hợp đồng được công bố trong phạm vi của bạn."),
      pager(page, (n) => "#agreements?offset=" + n)
    );
    box.append(section);
    return box;
  }
  async function agreementDetail(name) {
    const { data: d } = await api("agreement_detail", { agreement: name }),
      box = el("div");
    box.append(
      link("← Hợp đồng", "#agreements", "portal-back"),
      heading(d.title, "Thông tin hợp đồng đã được đơn vị bảo trì công bố.")
    );
    const section = card("Phạm vi & thời hạn");
    section.append(
      details([
        ["Mã hợp đồng", d.source.name],
        [
          "Trạng thái",
          d.status === "Active" ? "Đang hiệu lực" : label(d.status),
        ],
        ["Địa điểm", d.site_title],
        ["Dịch vụ", label(d.service_type)],
        ["Từ ngày", date(d.valid_from)],
        ["Đến ngày", date(d.valid_until)],
        ["Thiết bị", d.equipment?.equipment_code || "Theo phạm vi hợp đồng"],
      ])
    );
    box.append(section);
    const sla = card("Cam kết xử lý");
    sla.append(
      details([
        [
          "Phản hồi",
          d.policy.response_minutes == null
            ? "Theo thỏa thuận"
            : d.policy.response_minutes + " phút",
        ],
        [
          "Khôi phục",
          d.policy.restoration_minutes == null
            ? "Theo thỏa thuận"
            : d.policy.restoration_minutes + " phút",
        ],
        ["Lịch dịch vụ", d.policy.calendar],
        ["Múi giờ", d.policy.timezone],
      ])
    );
    box.append(sla);
    return box;
  }
  async function equipmentList(params) {
    const { data, page } = await api("equipment_list", {
        offset: Number(params.get("offset") || 0),
      }),
      box = el("div");
    box.append(
      heading("Thiết bị của bạn", "Hồ sơ máy và các yêu cầu dịch vụ liên quan.")
    );
    const section = card();
    section.append(
      data.items.length
        ? table(
            ["Thiết bị", "Model", "Số serial", "Địa điểm", "Trạng thái"],
            data.items.map((r) => [
              listLink(r.equipment_code, r.name, "equipment", r.criticality),
              r.model,
              r.serial_number,
              r.site_title,
              badge(
                r.status,
                r.status === "Active" ? "Đang hoạt động" : label(r.status)
              ),
            ])
          )
        : empty("Chưa có thiết bị trong phạm vi được cấp."),
      pager(page, (n) => "#equipment?offset=" + n)
    );
    box.append(section);
    return box;
  }
  async function equipmentDetail(name) {
    const { data: d } = await api("equipment_detail", { equipment: name }),
      history = await api("requests", { equipment: name, limit: 5 }),
      box = el("div");
    box.append(
      link("← Thiết bị", "#equipment", "portal-back"),
      heading(
        d.equipment_code,
        "Hồ sơ thiết bị và lịch sử yêu cầu dịch vụ.",
        link(
          "+ Báo sự cố",
          "#new?equipment=" + encodeURIComponent(name),
          "portal-button"
        )
      )
    );
    const section = card("Thông tin thiết bị");
    section.append(
      details([
        ["Model", d.model],
        ["Số serial", d.serial_number],
        ["Địa điểm", d.site_title],
        [
          "Trạng thái",
          d.status === "Active" ? "Đang hoạt động" : label(d.status),
        ],
        ["Mức quan trọng", d.criticality || "Chưa ghi nhận"],
      ])
    );
    const recent = card("Yêu cầu gần đây");
    recent.append(
      requestTable(history.data.items),
      link(
        "Xem tất cả yêu cầu của thiết bị →",
        "#requests?equipment=" + encodeURIComponent(name)
      )
    );
    box.append(section, recent);
    return box;
  }
  async function invoiceList(params) {
    const { data, page } = await api("invoices", {
        offset: Number(params.get("offset") || 0),
      }),
      box = el("div");
    box.append(
      heading(
        "Hóa đơn & công nợ",
        "Theo dõi hóa đơn đã phát hành và số dư thanh toán."
      )
    );
    box.append(balances(data.balances));
    const section = card("Hóa đơn dịch vụ");
    section.append(
      data.items.length
        ? table(
            [
              "Hóa đơn",
              "Ngày / hạn thanh toán",
              "Địa điểm",
              "Tổng tiền",
              "Còn phải trả",
              "Trạng thái",
            ],
            data.items.map((r) => [
              listLink(r.name, r.name, "invoice"),
              `${date(r.posting_date)} / ${date(r.due_date)}`,
              r.site_title,
              money(r.total, r.currency),
              money(r.outstanding_amount, r.currency),
              badge(r.payment_status),
            ])
          )
        : empty(
            "Chưa có hóa đơn đã phát hành trong phạm vi tài chính của bạn."
          ),
      pager(page, (n) => "#invoices?offset=" + n)
    );
    box.append(section);
    return box;
  }
  async function invoiceDetail(name) {
    const { data: d } = await api("invoice_detail", { invoice: name }),
      box = el("div");
    box.append(
      link("← Hóa đơn & công nợ", "#invoices", "portal-back"),
      heading(d.name, "Thông tin hóa đơn dịch vụ đã phát hành.")
    );
    const section = card("Thông tin thanh toán");
    section.append(
      details([
        ["Ngày phát hành", date(d.posting_date)],
        ["Hạn thanh toán", date(d.due_date)],
        ["Địa điểm", d.site_title],
        ["Trạng thái", label(d.payment_status)],
        ["Tổng tiền", money(d.total, d.currency)],
        ["Đã thanh toán / đối trừ", money(d.settled_amount, d.currency)],
        ["Còn phải thanh toán", money(d.outstanding_amount, d.currency)],
      ])
    );
    const lines = card("Nội dung hóa đơn");
    lines.append(
      table(
        ["Hàng hóa / dịch vụ", "Số lượng", "Đơn vị", "Đơn giá", "Thành tiền"],
        d.lines.map((r) => [
          r.item_name || r.item_code,
          r.qty,
          r.uom,
          money(r.rate, d.currency),
          money(r.amount, d.currency),
        ])
      )
    );
    box.append(
      section,
      lines,
      el(
        "p",
        "portal-notice",
        "Cần đối chiếu hoặc hướng dẫn thanh toán? Liên hệ đơn vị bảo trì và cung cấp mã hóa đơn phía trên."
      )
    );
    return box;
  }
  function confirm(title, description, initial = "") {
    return new Promise((resolve) => {
      document.querySelector("#confirm-title").textContent = title;
      document.querySelector("#confirm-description").textContent = description;
      const reason = document.querySelector("#confirm-reason");
      reason.value = initial;
      dialog.returnValue = "";
      dialog.addEventListener(
        "close",
        () =>
          resolve(
            dialog.returnValue === "confirm" ? reason.value.trim() : null
          ),
        { once: true }
      );
      dialog.showModal();
    });
  }
  async function command(command, payload, slot) {
    const storageKey =
      "shd.erp.portal.intent:" + frappe.session.user + ":" + slot;
    const fingerprint = JSON.stringify({ command, payload });
    let intent;
    try {
      intent = JSON.parse(sessionStorage.getItem(storageKey));
    } catch {}
    if (!intent || intent.fingerprint !== fingerprint) {
      const now =
        command === "receive_request" || command === "accept_work"
          ? (await api("profile")).observed_at
          : null;
      intent = {
        fingerprint,
        key: crypto.randomUUID(),
        payload: {
          ...payload,
          ...(command === "receive_request"
            ? { reported_at: now, received_at: now }
            : command === "accept_work"
            ? { occurred_at: now }
            : {}),
        },
      };
      sessionStorage.setItem(storageKey, JSON.stringify(intent));
    }
    const response = await frappe.call({
      silent: true,
      method: "smart_helpdesk.api.execute",
      type: "POST",
      args: {
        command,
        payload: JSON.stringify(intent.payload),
        idempotency_key: intent.key,
      },
    });
    sessionStorage.removeItem(storageKey);
    return response.message;
  }
  function decisionButton(text, cmd, payload, slot, description, initial = "") {
    return button(text, async (event) => {
      const b = event.currentTarget;
      b.disabled = true;
      try {
        const reason = await confirm(text, description, initial);
        if (!reason) return;
        await command(
          cmd,
          {
            ...payload,
            ...(cmd === "accept_work" ? { evidence: reason } : { reason }),
          },
          slot
        );
        status.textContent =
          "Đã ghi nhận quyết định. Thông tin đã được cập nhật.";
        await route();
      } catch (error) {
        status.textContent =
          "Chưa xác nhận được kết quả. Kiểm tra quyền, nội dung và thời hạn. Khi thử lại cùng quyết định, hệ thống giữ nguyên mã gửi để tránh ghi trùng.";
      } finally {
        b.disabled = false;
      }
    });
  }
  async function requestDetail(name) {
    const { data: d } = await api("get_request", { request: name }, true),
      box = el("div");
    box.append(
      link("← Yêu cầu dịch vụ", "#requests", "portal-back"),
      heading(d.request.subject, "Mã yêu cầu: " + d.request.source.name)
    );
    const section = card("Tiến độ yêu cầu");
    section.append(badge(d.request.status));
    const timeline = el("div", "portal-timeline");
    for (const [title, value] of [
      ["Hạn phản hồi", d.request.response_due],
      ["Hạn khôi phục", d.request.restoration_due],
      ["Đã khôi phục", d.request.restored_at],
      ["Đã nghiệm thu", d.request.accepted_at],
    ]) {
      if (value || title.startsWith("Hạn"))
        timeline.append(
          el(
            "div",
            "",
            title + " · " + (value ? date(value) : "Đang xác nhận cam kết")
          )
        );
    }
    for (const wait of d.active_waits)
      timeline.append(
        el("div", "", `Đang chờ · ${wait.reason} · Dự kiến ${date(wait.eta)}`)
      );
    section.append(timeline);
    box.append(section);
    for (const estimate of d.estimates) {
      const quote = card("Dự toán chi phí");
      quote.append(
        badge(estimate.status),
        el("p", "code", estimate.source.name),
        table(
          ["Hạng mục", "Số lượng", "Đơn giá"],
          estimate.lines.map((r) => [
            r.item,
            r.quantity,
            money(r.rate, estimate.currency),
          ])
        ),
        el(
          "p",
          "portal-money",
          "Tổng dự toán: " + money(estimate.amount, estimate.currency)
        ),
        el("p", "", "Hạn quyết định: " + date(estimate.expires_at))
      );
      if (estimate.can_decide) {
        const actions = el("div", "portal-actions"),
          payload = {
            estimate: estimate.source.name,
            binding_hash: estimate.binding_hash,
          };
        actions.append(
          decisionButton(
            "Duyệt chi phí",
            "decide_estimate",
            { ...payload, approve: true },
            "estimate:" + estimate.source.name,
            "Xác nhận duyệt đúng nội dung và tổng dự toán đang hiển thị.",
            "Đồng ý dự toán đã xem"
          ),
          decisionButton(
            "Từ chối dự toán",
            "decide_estimate",
            { ...payload, approve: false },
            "estimate:" + estimate.source.name,
            "Nhập lý do để đơn vị bảo trì xem xét lại."
          )
        );
        quote.append(actions);
      } else
        quote.append(
          el(
            "p",
            "entry-help",
            "Thao tác quyết định chỉ khả dụng khi dự toán còn hạn và tài khoản có đủ thẩm quyền."
          )
        );
      box.append(quote);
    }
    for (const wo of d.work_orders) {
      const work = card("Công việc bảo trì");
      work.append(el("h3", "", wo.scope), badge(wo.status));
      if (wo.can_accept)
        work.append(
          decisionButton(
            "Nghiệm thu công việc",
            "accept_work",
            { work_order_id: wo.source.name },
            "accept:" + wo.source.name,
            "Ghi nhận kết quả kiểm tra thực tế trước khi xác nhận nghiệm thu."
          )
        );
      box.append(work);
    }
    return box;
  }
  async function newRequest(params) {
    const { data: catalog } = await api("intake_catalog", {}, true),
      box = el("div");
    box.append(
      heading(
        "Gửi yêu cầu bảo trì",
        "Chọn đúng địa điểm và thiết bị, mô tả rõ tình trạng cần hỗ trợ."
      )
    );
    const layout = el("div", "portal-intake-layout"),
      section = card(),
      form = el("form", "portal-form portal-intake-form");
    section.classList.add("portal-intake-card");
    const formTitle = el("div", "intake-section-heading");
    formTitle.append(
      el("span", "intake-step", "01"),
      el("h2", "", "Thiết bị cần hỗ trợ")
    );
    section.append(
      formTitle,
      el(
        "p",
        "intake-section-copy",
        "Chọn địa điểm và thiết bị để chúng tôi tiếp nhận đúng thông tin."
      )
    );
    form.id = "intake";
    const fields = el("div", "field-row");
    const makeSelect = (name, text) => {
      const wrap = el("div"),
        l = el("label", "", text),
        select = el("select");
      select.name = name;
      select.id = "intake-" + name;
      select.required = true;
      l.htmlFor = select.id;
      wrap.append(l, select);
      fields.append(wrap);
      return select;
    };
    const site = makeSelect("site", "Địa điểm"),
      equipment = makeSelect("equipment", "Thiết bị");
    const option = (value, text) => {
      const n = el("option", "", text);
      n.value = value;
      return n;
    };
    for (const row of catalog.sites) site.append(option(row.name, row.title));
    function equipmentOptions() {
      equipment.replaceChildren(
        ...catalog.equipment
          .filter((r) => r.site === site.value)
          .map((r) => option(r.name, r.equipment_code + " · " + r.model))
      );
    }
    site.onchange = equipmentOptions;
    const preset = catalog.equipment.find(
      (r) => r.name === params.get("equipment")
    );
    if (preset) site.value = preset.site;
    equipmentOptions();
    if (preset) equipment.value = preset.name;
    const l = el("label", "", "Nội dung yêu cầu"),
      subject = el("textarea");
    l.htmlFor = "request-subject";
    subject.id = "request-subject";
    subject.name = "subject";
    subject.maxLength = subjectLimit;
    subject.required = true;
    subject.placeholder = "Ví dụ: Máy nén khí rung bất thường khi vận hành…";
    const send = el("button", "intake-submit", "Gửi yêu cầu");
    send.append(el("span", "", "→"));
    send.type = "submit";
    send.disabled = !catalog.sites.length || !equipment.options.length;
    site.addEventListener(
      "change",
      () => (send.disabled = !equipment.options.length)
    );
    const descriptionTitle = el(
      "div",
      "intake-section-heading intake-description-heading"
    );
    descriptionTitle.append(
      el("span", "intake-step", "02"),
      el("h2", "", "Mô tả tình trạng")
    );
    const required = el("span", "intake-required", " *");
    required.setAttribute("aria-hidden", "true");
    l.append(required);
    const hint = el("div", "intake-hint");
    const guidance = el(
      "small",
      "",
      "Nêu triệu chứng chính và thời điểm xảy ra."
    );
    guidance.id = "request-guidance";
    const counter = el("span", "intake-counter", `0 / ${subjectLimit}`);
    counter.id = "request-counter";
    subject.setAttribute(
      "aria-describedby",
      "request-guidance request-counter"
    );
    hint.append(guidance, counter);
    const footer = el("div", "intake-form-footer");
    const footerCopy = el("div");
    footerCopy.append(
      el("strong", "", "Sẵn sàng gửi yêu cầu?"),
      el("p", "", "Đơn vị bảo trì sẽ tiếp nhận và phản hồi cho bạn.")
    );
    const controls = el("div", "intake-controls");
    controls.append(link("Quay lại", "#requests", "intake-cancel"), send);
    footer.append(footerCopy, controls);
    form.append(fields, descriptionTitle, l, subject, hint, footer);
    const aside = el("aside", "intake-aside");
    aside.setAttribute("aria-label", "Thông tin hỗ trợ gửi yêu cầu");
    const context = card();
    context.classList.add("intake-device-card");
    context.append(el("p", "intake-eyebrow", "THIẾT BỊ ĐANG CHỌN"));
    const deviceName = el("h2"),
      deviceModel = el("p", "intake-device-model"),
      deviceSite = el("p", "intake-device-site");
    context.append(
      el("span", "intake-device-mark", "⚙"),
      deviceName,
      deviceModel,
      deviceSite
    );
    const updateContext = () => {
      const selected = catalog.equipment.find(
        (row) => row.name === equipment.value
      );
      deviceName.textContent = selected?.equipment_code || "Chưa chọn thiết bị";
      deviceModel.textContent =
        selected?.model || "Chọn một thiết bị để báo sự cố.";
      deviceSite.textContent =
        catalog.sites.find((row) => row.name === site.value)?.title ||
        "Chưa có địa điểm";
    };
    equipment.addEventListener("change", updateContext);
    site.addEventListener("change", updateContext);
    updateContext();
    const next = card("Tiếp theo là gì?");
    next.classList.add("intake-next-card");
    const nextSteps = el("ol", "intake-next-steps");
    for (const [title, detail] of [
      ["Tiếp nhận", "Đơn vị bảo trì kiểm tra yêu cầu của bạn."],
      ["Theo dõi xử lý", "Cập nhật tiến độ và duyệt chi phí khi cần."],
      ["Kiểm tra kết quả", "Xác nhận nghiệm thu khi công việc hoàn tất."],
    ]) {
      const item = el("li");
      item.append(el("strong", "", title), el("p", "", detail));
      nextSteps.append(item);
    }
    next.append(nextSteps);
    aside.append(context, next);
    if (!catalog.sites.length)
      section.append(
        empty(
          "Tài khoản chưa được cấp địa điểm gửi yêu cầu. Vui lòng liên hệ đơn vị bảo trì."
        )
      );
    form.onsubmit = async (event) => {
      event.preventDefault();
      send.disabled = true;
      try {
        const selected = catalog.sites.find((r) => r.name === site.value),
          values = {
            site: selected.name,
            company: selected.company,
            customer: selected.customer,
            equipment: equipment.value,
            subject: subject.value.trim(),
          };
        if (!values.subject) {
          subject.setCustomValidity("Vui lòng nhập nội dung yêu cầu.");
          subject.reportValidity();
          return;
        }
        const result = await command("receive_request", values, "intake");
        status.textContent = "Đã tiếp nhận yêu cầu " + result.name;
        location.hash = "request/" + encodeURIComponent(result.name);
      } catch (error) {
        status.textContent =
          "Chưa xác nhận được kết quả gửi. Giữ nguyên nội dung và gửi lại để kiểm tra cùng lượt yêu cầu.";
      } finally {
        send.disabled = false;
      }
    };
    subject.oninput = () => {
      subject.setCustomValidity("");
      counter.textContent = `${subject.value.length} / ${subjectLimit}`;
      counter.classList.toggle(
        "near-limit",
        subject.value.length >= subjectLimit - 20
      );
    };
    section.append(form);
    layout.append(section, aside);
    box.append(layout);
    return box;
  }
  async function route() {
    const current = ++generation;
    content.replaceChildren(el("p", "portal-empty", "Đang tải dữ liệu…"));
    content.setAttribute("aria-busy", "true");
    const raw = location.hash.slice(1) || "dashboard",
      [path, query = ""] = raw.split("?"),
      [view, id] = path.split("/"),
      params = new URLSearchParams(query);
    for (const a of document.querySelectorAll("[data-view]")) {
      const active =
        a.dataset.view ===
        (view === "request" || view === "new"
          ? "requests"
          : view === "agreement"
          ? "agreements"
          : view === "invoice"
          ? "invoices"
          : view);
      if (active) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    document.querySelector("#portal-sidebar").classList.remove("open");
    document
      .querySelector("#nav-toggle")
      .setAttribute("aria-expanded", "false");
    try {
      let node;
      const name = id ? decodeURIComponent(id) : "";
      if (view === "dashboard") node = await dashboard();
      else if (view === "requests") node = await requestsView(params);
      else if (view === "request" && name) node = await requestDetail(name);
      else if (view === "agreements") node = await agreementList(params);
      else if (view === "agreement" && name) node = await agreementDetail(name);
      else if (view === "equipment")
        node = name ? await equipmentDetail(name) : await equipmentList(params);
      else if (view === "invoices") node = await invoiceList(params);
      else if (view === "invoice" && name) node = await invoiceDetail(name);
      else if (view === "new") node = await newRequest(params);
      else {
        node = heading(
          "Không tìm thấy trang",
          "Chọn một mục trong điều hướng để tiếp tục."
        );
        node.append(link("Về tổng quan", "#dashboard"));
      }
      if (current !== generation) return;
      content.replaceChildren(node);
      window.scrollTo(0, 0);
    } catch (error) {
      if (current === generation) content.replaceChildren(failure(error));
    } finally {
      if (current === generation) content.setAttribute("aria-busy", "false");
    }
  }
  document.querySelector("#nav-toggle").onclick = () => {
    const open = document
      .querySelector("#portal-sidebar")
      .classList.toggle("open");
    document
      .querySelector("#nav-toggle")
      .setAttribute("aria-expanded", String(open));
  };
  document.querySelector("#portal-refresh").onclick = () => route();
  document.querySelector("#portal-logout").onclick = async (event) => {
    event.currentTarget.disabled = true;
    try {
      await frappe.call({ silent: true, method: "logout", type: "POST" });
      location.href = "/customer";
    } catch (error) {
      status.textContent = "Chưa đăng xuất được. Vui lòng thử lại.";
      event.currentTarget.disabled = false;
    }
  };
  window.addEventListener("hashchange", () => route());
  try {
    const { data } = await api("profile");
    subjectLimit = data.subject_max_length;
    document.querySelector("#customer-name").textContent = data.full_name;
  } catch (error) {
    content.replaceChildren(failure(error));
    return;
  }
  await route();
});
