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
    return card;
  }));
  if (!lista.length) $("dialogsList").textContent = "Nenhum canal ou conversa encontrado.";
}
async function carregarCanais(refresh = false) {
  $("dialogsMeta").textContent = "Carregando...";
  try { allDialogs = (await api(`/api/dialogs?refresh=${refresh}`)).dialogs; renderDialogs(); }
  catch { $("dialogsMeta").textContent = "Não foi possível carregar."; }
}
$("aviso").onclick = () => $("aviso").classList.add("hidden");
$("selectDialogTipo").onchange = renderDialogs;
$("selectDialogLimite").onchange = renderDialogs;
$("inputBuscaDialog").oninput = renderDialogs;
$("btnLimparBusca").onclick = () => { $("inputBuscaDialog").value = ""; renderDialogs(); };
$("btnAtualizarCanais").onclick = () => carregarCanais(true);
carregarCanais();
