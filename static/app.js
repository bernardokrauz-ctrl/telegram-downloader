const $ = (id) => document.getElementById(id);
let allDialogs = [], currentChat = null, items = [], next = null, pedido = 0;
const selected = new Map();
let pollTimer = null;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function avisar(msg) { $("aviso").textContent = msg; $("aviso").classList.remove("hidden"); }
async function api(url, method = "GET", body) {
  let res;
  try {
    res = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  } catch (e) {
    avisar("Sem resposta do app. Confira se a janela dele continua aberta.");
    throw e;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { avisar(data.detail || `Erro ${res.status}`); throw new Error(res.status); }
  return data;
}
const thumbObserver = new IntersectionObserver((entries) => {
  for (const en of entries) {
    if (!en.isIntersecting) continue;
    en.target.src = en.target.dataset.src;
    thumbObserver.unobserve(en.target);
  }
}, { rootMargin: "200px" });

function tamanho(b) {
  if (!b) return "0 MB";
  if (b >= 1024 ** 3) return `${(b / 1024 ** 3).toFixed(2).replace(".", ",")} GB`;
  return `${(b / 1024 ** 2).toFixed(1).replace(".", ",")} MB`;
}
function tempo(s) {
  if (s === null || s === undefined) return "";
  return s >= 3600 ? `${Math.floor(s / 3600)}h ${Math.floor(s % 3600 / 60)}min` : s >= 60 ? `${Math.floor(s / 60)}min ${s % 60}s` : `${s}s`;
}

function renderDialogs() {
  const tipo = $("selectDialogTipo").value, limite = Number($("selectDialogLimite").value);
  const termo = $("inputBuscaDialog").value.trim().toLowerCase();
  let lista = allDialogs.filter((d) => (tipo === "ALL" || d.type === tipo) && (!termo || d.name.toLowerCase().includes(termo) || String(d.id).includes(termo)));
  const total = lista.length;
  if (limite > 0) lista = lista.slice(0, limite);
  $("dialogsMeta").textContent = `Exibindo ${lista.length} de ${total} (${allDialogs.length} no total)`;
  $("dialogsList").replaceChildren(...lista.map((d) => {
    const card = el("div", "dialog-card");
    card.append(el("div", "dialog-type", d.type), el("div", "dialog-name", d.name), el("div", "dialog-id", `ID: ${d.id}`));
    card.onclick = () => abrirCanal(d);
    return card;
  }));
  if (!lista.length) $("dialogsList").textContent = "Nenhum canal ou conversa encontrado.";
}
async function carregarCanais(refresh = false) {
  $("dialogsMeta").textContent = "Carregando...";
  try { allDialogs = (await api(`/api/dialogs?refresh=${refresh}`)).dialogs; renderDialogs(); }
  catch { $("dialogsMeta").textContent = "Não foi possível carregar."; }
}
function mostrar(chat) {
  $("viewDialogs").classList.toggle("hidden", chat);
  $("btnAtualizarCanais").classList.toggle("hidden", chat);
  $("viewChat").classList.toggle("hidden", !chat);
  $("btnVoltar").classList.toggle("hidden", !chat);
}
function abrirCanal(d) {
  currentChat = d; $("inputLegenda").value = "";
  selected.clear();
  mostrar(true);
  $("tituloAtual").textContent = `${d.name} (${d.id})`;
  carregar(false);
}
async function carregar(mais) {
  if (!currentChat) return;
  const meu = ++pedido;
  const p = new URLSearchParams({ start: $("inputStart").value || 1, media_type: $("selectTipo").value, q: $("inputLegenda").value });
  if ($("inputEnd").value) p.set("end", $("inputEnd").value);
  if (mais && next) { p.set("cursor", next.cursor); p.set("index", next.index); }
  else { items = []; next = null; $("mediaGrid").textContent = "Carregando mídias..."; $("btnMais").classList.add("hidden"); }
  $("btnMais").disabled = true;
  try {
    const data = await api(`/api/chats/${currentChat.id}/messages?${p}`);
    if (meu !== pedido) return;
    items.push(...data.items);
    next = data.next_cursor ? { cursor: data.next_cursor, index: data.next_index } : null;
    $("infoPasta").textContent = `Destino: ${data.dest_folder} — ${items.length} item(ns) carregado(s)`;
    renderGrid();
  } catch { if (!mais) $("mediaGrid").textContent = "Não foi possível carregar."; }
  finally { $("btnMais").disabled = false; }
}
function renderGrid() {
  const ordem = $("selectOrdem").value;
  const lista = [...items].sort((a, b) => ({ antigos: a.date - b.date, novos: b.date - a.date, maiores: b.size_bytes - a.size_bytes, menores: a.size_bytes - b.size_bytes })[ordem]);
  thumbObserver.disconnect();
  $("mediaGrid").replaceChildren(...lista.map((it) => {
    const card = el("div", "media-card" + (selected.has(it.id) ? " selected" : ""));
    const check = el("input", "media-check");
    check.type = "checkbox"; check.checked = selected.has(it.id);
    check.onchange = () => { check.checked ? selected.set(it.id, it) : selected.delete(it.id); card.classList.toggle("selected", check.checked); contar(); };
const box = el("div", "thumb-box");
    if (it.thumb_url) {
      const img = el("img"); img.alt = it.name; img.dataset.src = it.thumb_url;
      thumbObserver.observe(img); box.append(img);
    } else box.append(el("div", "file-icon", it.type === "video" ? "🎬" : "📄"));
    if (it.duration) box.append(el("span", "badge", it.duration));
    if (it.downloaded) box.append(el("span", "badge ok", "✓ baixado"));
    const info = el("div", "media-info");
    const nome = el("div", "media-name", `#${it.index} ${it.name}`); nome.title = it.name;
    info.append(nome, el("div", "media-meta", `${it.type.toUpperCase()} • ${it.size_mb} MB`));
    card.append(check, box, info);
    return card;
  }));
  if (!lista.length) $("mediaGrid").textContent = "Nenhuma mídia encontrada.";
  $("btnMais").classList.toggle("hidden", !next);
  contar();
}
function contar() {
  let bytes = 0;
  for (const it of selected.values()) bytes += it.size_bytes;
  $("btnBaixar").textContent = `Baixar selecionados (${selected.size} • ${tamanho(bytes)})`;
  $("resumoSelecao").textContent = `Total selecionado: ${selected.size} arquivo(s) • ${tamanho(bytes)}`;
}

const NOMES = { queued: "na fila", downloading: "baixando", waiting: "aguardando o Telegram", done: "concluído", skipped: "já baixado", error: "erro", cancelled: "cancelado", interrupted: "interrompido", running: "em andamento" };
function botao(texto, fn, cls) { const b = el("button", cls, texto); b.onclick = async () => { try { await fn(); } finally { atualizar(); } }; return b; }
function renderJob(job) {
  const feitos = job.files.filter((f) => ["done", "skipped"].includes(f.status)).length;
  const div = el("div", "job"), head = el("div", "job-head");
  head.append(el("strong", "", `${job.chat_name} — ${NOMES[job.status]} — ${feitos}/${job.files.length}`), el("span"));
  head.lastChild.style.flex = 1;
  if (job.status === "running") head.append(botao("Cancelar", () => api(`/api/downloads/${job.id}/cancel`, "POST"), "danger"));
  else {
    if (job.status !== "done") head.append(botao("Retomar", () => api(`/api/downloads/${job.id}/resume`, "POST"), "primary"));
    head.append(botao("Remover", () => api(`/api/downloads/${job.id}`, "DELETE")));
  }
  div.append(head);
  if (job.error) div.append(el("div", "media-meta", job.error));
  const visiveis = job.status === "done" ? [] : job.files.filter((f) => !["done", "skipped", "queued"].includes(f.status));
  for (const f of visiveis) {
    let txt = `${f.name} — ${NOMES[f.status]} (${f.progress}%)`;
    if (f.status === "downloading" && f.speed) txt += ` • ${tamanho(f.speed)}/s • falta ${tempo(f.eta)}`;
    if (f.status === "waiting") txt += ` • ${tempo(f.wait)}`;
    if (f.error) txt += ` • ${f.error}`;
    const bar = el("div", "progress-bar"), fill = el("div", "progress-fill");
    fill.style.width = `${f.progress}%`; bar.append(fill);
    const linha = el("div", "file-progress"); linha.append(el("div", "", txt), bar); div.append(linha);
  }
  return div;
}
async function atualizar() {
  clearTimeout(pollTimer);
  let jobs;
  try { jobs = (await api("/api/downloads")).jobs; } catch { return; }
  $("listaJobs").replaceChildren(...jobs.reverse().map(renderJob));
  if (!jobs.length) $("listaJobs").textContent = "Nenhum download.";
  if (jobs.some((j) => j.status === "running")) pollTimer = setTimeout(atualizar, 800);
  return jobs;
}
function abrirDrawer() { $("progressDrawer").style.display = "block"; atualizar(); }

$("aviso").onclick = () => $("aviso").classList.add("hidden");
$("selectDialogTipo").onchange = renderDialogs;
$("selectDialogLimite").onchange = renderDialogs;
$("inputBuscaDialog").oninput = renderDialogs;
$("btnLimparBusca").onclick = () => { $("inputBuscaDialog").value = ""; renderDialogs(); };
$("btnVoltar").onclick = () => { currentChat = null; pedido++; mostrar(false); $("tituloAtual").textContent = ""; };
$("btnAtualizarCanais").onclick = () => carregarCanais(true);
$("btnCarregar").onclick = () => carregar(false);
$("inputLegenda").onkeydown = (e) => { if (e.key === "Enter") carregar(false); };
$("selectTipo").onchange = () => carregar(false);
$("selectOrdem").onchange = renderGrid;
$("btnMais").onclick = () => carregar(true);
$("btnMarcarTodos").onclick = () => { for (const it of items) selected.set(it.id, it); renderGrid(); };
$("btnLimparSelecao").onclick = () => { selected.clear(); renderGrid(); };
$("btnAbrirPasta").onclick = () => api("/api/open-folder", "POST", { chat_id: currentChat.id });
$("btnBaixar").onclick = async () => {
  if (!currentChat || !selected.size) return;
  await api("/api/downloads", "POST", { chat_id: currentChat.id, message_ids: [...selected.keys()], 
    skip_downloaded: $("checkPular").checked,
   });
  abrirDrawer();
};
$("btnDownloads").onclick = abrirDrawer;
$("btnFecharDrawer").onclick = () => { $("progressDrawer").style.display = "none"; };
carregarCanais();
atualizar().then((jobs) => { if (jobs && jobs.some((j) => j.status !== "done")) $("progressDrawer").style.display = "block"; });
