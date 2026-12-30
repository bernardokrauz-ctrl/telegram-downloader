const $ = (id) => document.getElementById(id);
let allDialogs = [], currentChat = null, items = [], next = null, pedido = 0;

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
    const card = el("div", "media-card");
const box = el("div", "thumb-box");
    if (it.thumb_url) {
      const img = el("img"); img.alt = it.name; img.dataset.src = it.thumb_url;
      thumbObserver.observe(img); box.append(img);
    } else box.append(el("div", "file-icon", it.type === "video" ? "🎬" : "📄"));
    if (it.duration) box.append(el("span", "badge", it.duration));
    const info = el("div", "media-info");
    const nome = el("div", "media-name", `#${it.index} ${it.name}`); nome.title = it.name;
    info.append(nome, el("div", "media-meta", `${it.type.toUpperCase()} • ${it.size_mb} MB`));
    card.append(box, info);
    return card;
  }));
  if (!lista.length) $("mediaGrid").textContent = "Nenhuma mídia encontrada.";
  $("btnMais").classList.toggle("hidden", !next);
}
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
carregarCanais();
