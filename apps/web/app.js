const $ = id => document.getElementById(id);
let sid, busy = false, sessionMode = "demo", contextMode = "auto", approvedReport = null, count = 0;
const money = n => new Intl.NumberFormat("es-AR", { style: "currency", currency: "USD", minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n / 100);
const pct = n => n === null ? "—" : n.toFixed(2).replace(".", ",") + "%";
function element(tag, text, cls) { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n }
async function api(path, body) { const res = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); if (!res.ok) { const d = await res.json(); throw Error(typeof d.detail === "string" ? d.detail : "Solicitud inválida") } return res }
function draw(r) {
    if (!r) return; const t = r.totals; $("scope").textContent = (r.month === "all" ? "Oct – Dic 2026" : r.month) + " · " + (r.category === "all" ? "Todas las categorías" : r.category);
    $("kpis").replaceChildren();[["Ventas netas", money(t.net_cents), "Después de descuentos"], ["Costo de ventas", money(t.cost_cents), "Costo directo"], ["Beneficio bruto", money(t.profit_cents), "Venta neta − costo"], ["Margen bruto", pct(t.margin_pct), "Sobre ventas netas"]].forEach(([label, val, sub], i) => { const n = element("div", undefined, "kpi" + (i === 3 ? " highlight" : "")); n.append(element("span", label), element("strong", val), element("span", sub)); $("kpis").append(n) });
    $("bars").replaceChildren();[...r.products].sort((a, b) => b.margin_pct - a.margin_pct).forEach(p => { const row = element("div", undefined, "barrow"), track = element("div", undefined, "track"), bar = element("div", undefined, "bar"); bar.style.width = Math.max(0, Math.min(100, p.margin_pct || 0)) + "%"; track.append(bar); row.append(element("span", p.product), track, element("strong", pct(p.margin_pct))); $("bars").append(row) });
    $("bridge").replaceChildren();[["Venta bruta", t.gross_cents], ["− Descuentos", t.discount_cents], ["− Costos directos", t.cost_cents], ["Beneficio bruto", t.profit_cents]].forEach(([l, v]) => { const row = element("div", undefined, "bridge-row"); row.append(element("span", l), element("strong", money(v))); $("bridge").append(row) })
}
function bubble(text, role) { const n = element("div", text, "bubble " + role); $("chat").append(n); $("chat").scrollTop = $("chat").scrollHeight; return n }
function narrative(n) { return [n.summary, ...(n.findings || []).map(x => "• " + x), ...(n.recommendations || []).map(x => "→ " + x), ...(n.limitations || []).map(x => "Nota: " + x)].join("\n") }
function state(s) { if (!s) return; draw(s.last_report); approvedReport = s.approved_report; $("download").hidden = !approvedReport; let sc = s.last_scenario; $("scenario").hidden = !sc; if (sc) $("scenario").textContent = "Escenario " + sc.month + " / " + sc.category + " · " + sc.discount_pct + "% de descuento: beneficio " + money(sc.before.profit_cents) + " → " + money(sc.after.profit_cents) + ". Variación " + money(sc.delta_profit_cents) + ". " + sc.assumption }
function applySession(s) {
    sessionMode = s.mode;
    contextMode = s.context_mode;
    $("mode").value = sessionMode;
    $("context").value = contextMode;
    $("mode-label").textContent = sessionMode === "live" ? "Gemini · Strands" : "Demo sin IA";
    $("session-label").textContent = "Sesión " + sid.slice(0, 8);
    $("chat").replaceChildren();

    // Older sessions could end with unanswered messages after a failed request.
    const messages = s.pending.length
        ? s.messages
        : s.messages.slice(0, s.messages.findLastIndex(m => m.role === "assistant") + 1);
    if (!messages.length) bubble("¿Qué querés analizar hoy?", "bot");
    messages.forEach(m => {
        if (m.role === "user") bubble(m.content, "user");
        else bubble(narrative(m.content), "bot");
    });

    state(s.state);
    if (s.pending.length) showApproval(s.pending[0]);
    else $("approval").hidden = true;
}
async function newSession() { if (busy) return; try { const s = await (await api("/api/sessions", { mode: $("mode").value, context_mode: $("context").value })).json(); sid = s.id; localStorage.setItem("margenSession", sid); draw(await (await api("/api/overview")).json()); $("events").replaceChildren(element("li", "Esperando una consulta.")); count = 0; $("event-count").textContent = "0 eventos"; applySession(s) } catch (e) { bubble(e.message, "error") } }
function showApproval(item) { const a = $("approval"); a.hidden = false; a.replaceChildren(element("strong", "Se requiere aprobación humana"), element("p", JSON.stringify(item.reason))); for (const [label, yes] of [["Aprobar", true], ["Rechazar", false]]) { const b = element("button", label, yes ? "primary" : "secondary"); b.onclick = () => run("resume", { interrupt_id: item.id, approved: yes }); a.append(b) } }
function setBusy(v) { busy = v; $("send").disabled = v; $("reset").disabled = v; $("mode").disabled = v; $("context").disabled = v; document.querySelectorAll(".suggestions button,#approval button").forEach(b => b.disabled = v) }
async function run(endpoint, body) { if (busy || !sid) return; setBusy(true); if (endpoint === "chat") bubble(body.prompt, "user"); else bubble(body.approved ? "Aprobado" : "Rechazado", "user"); let response = bubble("", "bot"); try { const res = await api("/api/sessions/" + sid + "/" + endpoint, { ...body, context_mode: contextMode }); const reader = res.body.getReader(), decoder = new TextDecoder(); let buffer = ""; while (true) { const { value, done } = await reader.read(); if (done) break; buffer += decoder.decode(value, { stream: true }); let lines = buffer.split("\n"); buffer = lines.pop(); for (const line of lines) { if (!line.trim()) continue; const e = JSON.parse(line); if (e.type === "text") { response.textContent += e.text; $("chat").scrollTop = $("chat").scrollHeight } if (e.type === "tool") { if (count === 0) $("events").replaceChildren(); $("events").prepend(element("li", (e.simulated ? "SIMULADO · " : "TOOL · ") + e.name)); $("event-count").textContent = ++count + " eventos" } if (e.type === "interrupt") { response.textContent = "La ejecución quedó pausada."; showApproval(e.interrupts[0]) } if (e.type === "done") { response.textContent = narrative(e.narrative); state(e.state); if (e.usage) { $("events").prepend(element("li", "USO SDK · " + JSON.stringify(e.usage))) } $("approval").hidden = true } if (e.type === "error") { response.textContent = e.message; response.classList.add("error") } } } } catch (e) { response.textContent = e.message; response.classList.add("error") } finally { setBusy(false) } }
$("composer").onsubmit = e => { e.preventDefault(); const p = $("prompt").value.trim(); if (p) { $("prompt").value = ""; run("chat", { prompt: p }) } };
document.querySelectorAll("[data-q]").forEach(b => b.onclick = () => run("chat", { prompt: b.dataset.q }));
$("reset").onclick = newSession; $("mode").onchange = newSession; $("context").onchange = newSession;
$("download").onclick = () => { if (!approvedReport) return; const href = URL.createObjectURL(new Blob([JSON.stringify(approvedReport, null, 2)], { type: "application/json" })); const a = element("a"); a.href = href; a.download = "MarginMind-informe.json"; a.click(); URL.revokeObjectURL(href) };
(async () => { try { const cfg = await (await api("/api/config")).json(); $("mode").querySelector('[value=live]').disabled = !cfg.live; draw(await (await api("/api/overview")).json()); sid = localStorage.getItem("margenSession"); if (sid) { try { applySession(await (await api("/api/sessions/" + sid)).json()); return } catch { } } await newSession() } catch (e) { bubble(e.message, "error") } })();
