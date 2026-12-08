// 通知服务 Web 控制台
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

// ---------- 通用 ----------
function showResult(target, ok, msg) {
  const el = $(target);
  el.className = `result show ${ok ? "ok" : "err"}`;
  el.textContent = msg;
}
function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ---------- Tab 切换 ----------
$$(".tab").forEach(btn => {
  btn.addEventListener("click", () => {
    $$(".tab").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    $$(".panel").forEach(p => p.classList.remove("active"));
    $("#panel-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "history") loadHistory();
    if (btn.dataset.tab === "templates") loadTemplates();
  });
});

// ---------- 状态徽章 ----------
async function loadStatus() {
  try {
    const r = await fetch("/api/status").then(r => r.json());
    const smsOk = r.sms.ready;
    const mailOk = r.email.ready;
    $("#status").innerHTML = `
      短信 <span class="badge ${smsOk ? "ok" : "bad"}">${escapeHtml(r.sms.provider)}${smsOk ? "" : "（未就绪）"}</span>
      邮件 <span class="badge ${mailOk ? "ok" : "bad"}">${escapeHtml(r.email.provider)}${mailOk ? "" : "（未就绪）"}</span>
    `;
  } catch (e) {
    $("#status").innerHTML = `<span class="badge bad">离线</span>`;
  }
}

// ---------- 模板下拉 ----------
let _allTemplates = [];
async function loadTemplatesCache() {
  const r = await fetch("/api/templates").then(r => r.json());
  _allTemplates = r.items || [];
  const smsSel = $("#sms-template");
  const mailSel = $("#email-template");
  smsSel.innerHTML = '<option value="">-- 暂不使用模板 --</option>';
  mailSel.innerHTML = '<option value="">-- 暂不使用模板 --</option>';
  for (const t of _allTemplates) {
    const opt = document.createElement("option");
    opt.value = t.name;
    opt.dataset.channel = t.channel;
    opt.textContent = `${t.name}（${t.channel}）`;
    (t.channel === "sms" ? smsSel : mailSel).appendChild(opt);
  }
  rebuildVars("sms");
  rebuildVars("email");
}

function rebuildVars(channel) {
  const sel = $(`#${channel}-template`);
  const wrap = $(`#${channel}-vars`);
  wrap.innerHTML = "";
  const opt = sel.selectedOptions[0];
  if (!opt || !opt.value) return;
  const tpl = _allTemplates.find(t => t.name === opt.value && t.channel === channel);
  if (!tpl) return;
  for (const v of (tpl.variables || [])) {
    const id = `${channel}-var-${v}`;
    wrap.insertAdjacentHTML("beforeend", `
      <label class="var-input">${escapeHtml(v)}
        <input data-var="${escapeHtml(v)}" placeholder="${escapeHtml(v)}" />
      </label>
    `);
  }
}

$("#sms-template").addEventListener("change", () => rebuildVars("sms"));
$("#email-template").addEventListener("change", () => rebuildVars("email"));

// 短信字数统计
$$("#sms-form textarea[name=content]").forEach(el => {
  el.addEventListener("input", () => {
    $("#sms-count").textContent = `${el.value.length} / 500 字`;
  });
});

// ---------- 发短信 ----------
$("#sms-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const variables = {};
  $$('#sms-vars [data-var]').forEach(inp => variables[inp.dataset.var] = inp.value);
  const payload = {
    phone: fd.get("phone").trim(),
    region: (fd.get("region") || "+86").trim(),
    content: fd.get("content") || "",
    template: fd.get("template") || null,
    variables,
  };
  const btn = e.target.querySelector("button[type=submit]");
  btn.disabled = true; btn.textContent = "发送中…";
  try {
    const r = await fetch("/api/sms/send", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(r => r.json());
    showResult("#sms-result", r.ok, r.ok ? `✓ 发送成功（${r.provider}）${r.detail ? " · " + r.detail : ""}` : `✗ 失败：${r.error || "未知"}`);
  } catch (err) {
    showResult("#sms-result", false, "✗ 网络错误：" + err.message);
  } finally {
    btn.disabled = false; btn.textContent = "立即发送";
  }
});

// ---------- 发邮件 ----------
$("#email-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const toRaw = fd.get("to");
  const to = toRaw.split(/[,\n]/).map(s => s.trim()).filter(Boolean);
  const variables = {};
  $$('#email-vars [data-var]').forEach(inp => variables[inp.dataset.var] = inp.value);
  const payload = {
    to, subject: fd.get("subject").trim(),
    body: fd.get("body") || "",
    html: $("#email-html").checked,
    template: fd.get("template") || null,
    variables,
  };
  const btn = e.target.querySelector("button[type=submit]");
  btn.disabled = true; btn.textContent = "发送中…";
  try {
    const r = await fetch("/api/email/send", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(r => r.json());
    showResult("#email-result", r.ok, r.ok ? `✓ 发送成功（${r.provider}）${r.detail ? " · " + r.detail : ""}` : `✗ 失败：${r.error || "未知"}`);
  } catch (err) {
    showResult("#email-result", false, "✗ 网络错误：" + err.message);
  } finally {
    btn.disabled = false; btn.textContent = "立即发送";
  }
});

// ---------- 历史 ----------
$("#hist-refresh").addEventListener("click", loadHistory);
$("#hist-filter").addEventListener("change", loadHistory);

async function loadHistory() {
  const channel = $("#hist-filter").value;
  const url = "/api/messages" + (channel ? `?channel=${channel}` : "") + "&limit=200";
  const r = await fetch(url).then(r => r.json());
  const tbody = $("#hist-table tbody");
  tbody.innerHTML = "";
  for (const m of r.items) {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td>${m.id}</td>
        <td><span class="tag ${m.channel}">${m.channel}</span></td>
        <td>${escapeHtml(m.recipient)}</td>
        <td>
          ${m.subject ? `<b>${escapeHtml(m.subject)}</b><br>` : ""}
          <span class="muted">${escapeHtml(m.body_preview)}</span>
          ${m.error ? `<br><span style="color:#dc2626">${escapeHtml(m.error)}</span>` : ""}
        </td>
        <td><span class="tag ${m.status}">${m.status}</span></td>
        <td>${escapeHtml(m.provider)}</td>
        <td>${escapeHtml(m.created_at)}</td>
      </tr>
    `);
  }
  const s = await fetch("/api/stats").then(r => r.json());
  $("#hist-stats").textContent =
    `总计 ${s.total} 条 · 短信成功 ${s.sms.success} / 失败 ${s.sms.failed} · 邮件成功 ${s.email.success} / 失败 ${s.email.failed}`;
}

// ---------- 模板列表 ----------
async function loadTemplates() {
  if (!_allTemplates.length) await loadTemplatesCache();
  const tbody = $("#tpl-table tbody");
  tbody.innerHTML = "";
  for (const t of _allTemplates) {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td><b>${escapeHtml(t.name)}</b>${t.builtin ? ' <span class="tag sms">内置</span>' : ""}</td>
        <td><span class="tag ${t.channel}">${t.channel}</span></td>
        <td>${escapeHtml(t.subject || "—")}</td>
        <td>${(t.variables || []).map(v => `<code>${escapeHtml(v)}</code>`).join(" ") || '<span class="muted">无</span>'}</td>
        <td><pre style="white-space:pre-wrap;font-size:12px;margin:0">${escapeHtml(t.body)}</pre></td>
      </tr>
    `);
  }
}

// ---------- 启动 ----------
loadStatus();
loadTemplatesCache();
loadHistory();
