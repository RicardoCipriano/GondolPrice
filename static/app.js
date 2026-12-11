/* GondolPrice — Frontend Studio */

// Intercepta sessoes expiradas (401) e redireciona para /login
const _origFetch = window.fetch.bind(window);
window.fetch = async function (...args) {
  const resp = await _origFetch(...args);
  if (resp.status === 401 && !window.location.pathname.startsWith("/login")) {
    window.location.href = "/login";
  }
  return resp;
};

const COMMON_BLOCKS = [
  { type: "text",      icon: "𝐓",   label: "Text" },
  { type: "number",    icon: "123", label: "Number / Preço" },
  { type: "barcode",   icon: "║▌║", label: "Barcode" },
  { type: "qrcode",    icon: "⊞",   label: "QR code" },
  { type: "rect",      icon: "▭",   label: "Rect" },
  { type: "circle",    icon: "◯",   label: "Circle" },
  { type: "starburst", icon: "✹",   label: "Starburst" },
  { type: "diagonal",  icon: "◿",   label: "Diagonal" },
  { type: "wave",      icon: "〰",  label: "Onda / Pincel" },
  { type: "arch",      icon: "∩",   label: "Arco" },
  { type: "heart",     icon: "♥",   label: "Coração" },
  { type: "ribbon",    icon: "⚑",   label: "Faixa Ribbon" },
  { type: "triangle",  icon: "◤",   label: "Triângulo" },
  { type: "line",      icon: "╱",   label: "Line" },
  { type: "image",     icon: "🖼",  label: "Image" },
  { type: "rank",      icon: "★",   label: "Rank" },
  { type: "date",      icon: "📅",  label: "Date" },
  { type: "time",      icon: "🕒",  label: "Time" },
  { type: "code",      icon: "</>", label: "Code" },
  { type: "badge",     icon: "🏷",  label: "Selos Varejo" },
  { type: "atacarejo", icon: "⚖",   label: "Atacarejo" },
  { type: "icon",      icon: "🛒",  label: "Ícones Setor" },
];

const TONE_SUPPORTED_TYPES = ["rect", "circle", "starburst", "diagonal", "wave", "arch", "heart", "ribbon", "triangle", "arrow_header", "brush_top", "wave_footer", "double_frame", "badge", "atacarejo"];

const SECTOR_ICONS = [
  { id: "hortifruti", label: "Hortifrúti" },
  { id: "acougue",    label: "Açougue / Churrasco" },
  { id: "padaria",    label: "Padaria" },
  { id: "adega",      label: "Adega / Vinhos" },
  { id: "gelado",     label: "Gelado / Freezer" },
  { id: "sem_gluten", label: "Sem Glúten" },
  { id: "organico",   label: "Orgânico" },
  { id: "clube",      label: "Clube / App VIP" },
  { id: "carrinho",   label: "Supermercado" },
  { id: "desconto",   label: "Desconto %" },
];

const PALETA_COLORS = {
  BW:   ["#000000", "#FFFFFF"],
  BWR:  ["#000000", "#FFFFFF", "#FF0000"],
  BWRY: ["#000000", "#FFFFFF", "#FF0000", "#FFFF00"],
  "6C": ["#000000", "#FFFFFF", "#FF0000", "#FFFF00", "#0055FF", "#00AA44"],
};

const state = {
  catalog: null,
  template: null,
  selectedId: null,
  zoom: 2,
  hdEdit: true,
  useBindData: false,
  stagePan: { x: 0, y: 0 },
  history: [],
  historyIdx: -1,
  renderTimer: null,
  favorites: JSON.parse(localStorage.getItem("gondol_studio_favorites") || "[]"),
  libraryCache: null,
  imagePickerCallback: null,
  selectedLibraryUrl: null,
  selectedUploadDither: null,
  dragInfo: null,
  clipboard: null,
  pasteCount: 0,
};

const $ = (id) => document.getElementById(id);

function uid(prefix = "blk") {
  return `${prefix}_${Math.random().toString(36).slice(2, 8)}`;
}

function activeModel() {
  const code = state.template?.model_code || "ESL-42BWRY";
  return state.catalog?.models.find((m) => m.code === code) || {
    code, width: state.template?.width || 400, height: state.template?.height || 300, paleta: state.template?.paleta || "BWRY"
  };
}

function activePaletteColors() {
  const pal = state.template?.paleta || "BWRY";
  return PALETA_COLORS[pal] || PALETA_COLORS.BWRY;
}

function activeMaxColors() {
  const pal = state.template?.paleta || "BWRY";
  if (pal === "BW") return 2;
  if (pal === "BWR") return 3;
  if (pal === "6C") return 6;
  return 4;
}

function supportedGondolTones(includePure = false) {
  const maxC = activeMaxColors();
  const all = state.catalog?.gondoltone || [];
  return all.filter((t) => t.minColors <= maxC && (includePure || !t.isPure));
}

function selectedBlock() {
  if (!state.template || !state.selectedId) return null;
  return state.template.blocks.find((b) => b.id === state.selectedId) || null;
}

/* ---------- HISTORY ---------- */
function persistActiveDraft() {
  try {
    if (state.template) localStorage.setItem("gp_active_template", JSON.stringify(state.template));
  } catch (_) {}
}

function pushHistory() {
  const snap = JSON.stringify(state.template);
  persistActiveDraft();
  if (state.historyIdx >= 0 && state.history[state.historyIdx] === snap) return;
  state.history = state.history.slice(0, state.historyIdx + 1);
  state.history.push(snap);
  if (state.history.length > 60) state.history.shift();
  state.historyIdx = state.history.length - 1;
}

function undo() {
  if (state.historyIdx <= 0) return;
  state.historyIdx -= 1;
  state.template = JSON.parse(state.history[state.historyIdx]);
  persistActiveDraft();
  if (!selectedBlock()) state.selectedId = null;
  syncAllUI();
  scheduleRender(true);
}

function redo() {
  if (state.historyIdx >= state.history.length - 1) return;
  state.historyIdx += 1;
  state.template = JSON.parse(state.history[state.historyIdx]);
  persistActiveDraft();
  if (!selectedBlock()) state.selectedId = null;
  syncAllUI();
  scheduleRender(true);
}

/* ---------- INIT ---------- */
async function init() {
  const [catResp, meResp, czResp] = await Promise.all([
    fetch("/api/catalog"),
    fetch("/api/auth/me").catch(() => null),
    fetch("/api/cartazista").catch(() => null),
  ]);
  state.catalog = await catResp.json();
  if (meResp && meResp.ok) {
    const meData = await meResp.json().catch(() => ({}));
    state.currentUser = meData.user || null;
  }
  if (czResp && czResp.ok) {
    const czData = await czResp.json().catch(() => ({}));
    state.cartazista = czData.items || [];
  } else {
    state.cartazista = [];
  }

  populateSelectors();
  renderCommonBlocks();
  renderCartazistaPanel();
  bindEvents();

  // Restaura o rascunho atual somente se pertencer ao mesmo usuario logado (ao dar F5);
  // ao fazer login/cadastro, o login.js limpa gp_active_template para abrir sempre em branco.
  const currentUsername = (state.currentUser && state.currentUser.username) ? state.currentUser.username : "";
  let restored = null;
  try {
    const savedOwner = localStorage.getItem("gp_active_owner") || "";
    const savedDraft = localStorage.getItem("gp_active_template");
    if (savedDraft && savedOwner === currentUsername) {
      const parsed = JSON.parse(savedDraft);
      if (parsed && parsed.width && parsed.height && Array.isArray(parsed.blocks)) {
        restored = parsed;
      }
    } else if (savedDraft && savedOwner !== currentUsername) {
      localStorage.removeItem("gp_active_template");
    }
    localStorage.setItem("gp_active_owner", currentUsername);
  } catch (_) {}

  if (restored) {
    state.template = restored;
    if (restored.model_code) $("modelSelect").value = restored.model_code;
  } else {
    $("modelSelect").value = "ESL-37BWRY";
    const m = state.catalog.models.find((x) => x.code === "ESL-37BWRY") || state.catalog.models[0];
    state.template = {
      name: `Novo Template ${m.code}`,
      model_code: m.code,
      width: m.width,
      height: m.height,
      paleta: m.paleta,
      bg_mode: "solid",
      bg_color: "#FFFFFF",
      rotation: 0,
      temp_rule: "return 'NORMAL';",
      blocks: [],
    };
  }
  pushHistory();
  syncAllUI();
  await renderNow();
  requestAnimationFrame(() => fitZoom());
}

function populateSelectors() {
  const mSel = $("modelSelect");
  mSel.innerHTML = "";
  const grpMain = document.createElement("optgroup");
  grpMain.label = "Modelos Principais Mapeados";
  const grpMore = document.createElement("optgroup");
  grpMore.label = "Catálogo Completo Hypoink / Zkong";
  const grp6c = document.createElement("optgroup");
  grp6c.label = "Modelos 6 Cores (Spectra 6 — Full Color)";

  state.catalog.models.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m.code;
    opt.textContent = `${m.code} (${m.width}×${m.height} • ${m.paleta})`;
    if (m.paleta === "6C") grp6c.appendChild(opt);
    else if (m.featured) grpMain.appendChild(opt);
    else grpMore.appendChild(opt);
  });
  mSel.appendChild(grpMain);
  mSel.appendChild(grpMore);
  if (grp6c.children.length) mSel.appendChild(grp6c);
  mSel.value = "ESL-42BWRY";
}

function renderCommonBlocks() {
  const grid = $("commonBlocksGrid");
  grid.innerHTML = "";
  COMMON_BLOCKS.forEach((b) => {
    const tile = document.createElement("div");
    tile.className = "block-tile";
    tile.draggable = true;
    tile.innerHTML = `<div class="b-ico">${b.icon}</div><div class="b-lbl">${b.label}</div>`;
    tile.addEventListener("click", () => addBlock(b.type));
    tile.addEventListener("dragstart", (e) => {
      e.dataTransfer.setData("text/block-type", b.type);
    });
    grid.appendChild(tile);
  });
}

function renderQuickPresetsSidebar() {
  const box = $("quickPresetsSidebar");
  const blankBtn = `
    <button class="quick-btn" id="btnSideNewBlank" style="border-color:#10b981;background:#ecfdf5;">
      <strong style="color:#065f46;">＋ Novo Template em Branco</strong>
      <span>Limpa o canvas mantendo o tamanho da etiqueta atual</span>
    </button>`;
  box.innerHTML = blankBtn + state.catalog.presets.map((p) => `
    <button class="quick-btn" data-preset="${p.id}">
      <strong>${p.name}</strong>
      <span>${p.desc}</span>
    </button>
  `).join("");
  $("btnSideNewBlank").addEventListener("click", newBlankTemplate);
  box.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => loadPreset(btn.dataset.preset, state.template.model_code));
  });
}

function newBlankTemplate() {
  const m = activeModel();
  state.template = {
    name: `Novo Template ${m.code}`,
    model_code: m.code,
    width: m.width,
    height: m.height,
    paleta: m.paleta,
    bg_mode: "solid",
    bg_color: "#FFFFFF",
    rotation: 0,
    temp_rule: "return 'NORMAL';",
    blocks: [],
  };
  state.selectedId = null;
  pushHistory();
  syncAllUI();
  fitZoom();
  scheduleRender(true);
}

async function loadPreset(presetId, modelCode) {
  const m = state.catalog.models.find((x) => x.code === modelCode) || state.catalog.models[0];
  const resp = await fetch(`/api/preset/${presetId}?model_code=${encodeURIComponent(m.code)}`);
  state.template = await resp.json();
  state.selectedId = null;
  state.history = [];
  state.historyIdx = -1;
  pushHistory();
  syncAllUI();
  await renderNow();
}

/* ---------- BLOCK CREATION ---------- */
function defaultBlock(type, cx = null, cy = null) {
  const w = state.template.width;
  const h = state.template.height;
  const colors = activePaletteColors();
  const accent = colors.includes("#FF0000") ? "#FF0000" : "#000000";
  const yellow = colors.includes("#FFFF00") ? "#FFFF00" : accent;

  const offset = (state.template.blocks?.length || 0) % 5 * 10;
  const base = {
    id: uid(type),
    type,
    name: type.charAt(0).toUpperCase() + type.slice(1),
    x: cx !== null ? Math.max(0, Math.round(cx - 45)) : Math.min(w - 40, Math.round(w * 0.14) + offset),
    y: cy !== null ? Math.max(0, Math.round(cy - 18)) : Math.min(h - 30, Math.round(h * 0.14) + offset),
    w: 110,
    h: 34,
    color: "#000000",
    bg_color: "#FFFFFF",
    bg_transparent: true,
    rotation: 0,
    visible: true,
    locked: false,
  };

  if (type === "text") {
    return { ...base, text: "Novo Texto", bind: "", font_family: "segoe_bold", font_size: 14, text_align: "left", valign: "top", auto_scale: false, show_border: false };
  }
  if (type === "number") {
    return { ...base, w: 130, h: 52, value: "19.99", bind: "#pp", prefix: "R$", suffix: "", price_mode: "split", pill_prefix: true, pill_bg: accent, pill_fg: "#FFFFFF", font_family: "arial_black", font_size: 38, text_align: "right" };
  }
  if (type === "barcode") {
    return { ...base, w: 180, h: 32, text: "7891000100103", bind: "#pc", bg_transparent: false, show_digits: true };
  }
  if (type === "qrcode") {
    return { ...base, w: 72, h: 72, text: "https://gondoleye.com.br", bind: "#pqr", bg_transparent: false, show_border: false };
  }
  if (type === "rect") {
    return { ...base, w: 110, h: 50, color: yellow, color2: "#FFFFFF", dither_pattern: "none", border_radius: 4, border_color: "#000000", border_width: 0, bg_transparent: false };
  }
  if (type === "circle") {
    return { ...base, w: 68, h: 68, color: accent, border_color: "#000000", border_width: 0, bg_transparent: false };
  }
  if (type === "starburst") {
    return { ...base, w: 92, h: 92, color: "#000000", border_color: "#FFFFFF", border_width: 2, spikes: 12, inner_ratio: 0.72, bg_transparent: false };
  }
  if (type === "diagonal") {
    return { ...base, x: 0, y: 0, w: w, h: Math.round(h * 0.42), color: "#000000", slant: 0.28, border_width: 0, bg_transparent: false };
  }
  if (type === "wave") {
    return { ...base, x: 0, y: 0, w: w, h: Math.round(h * 0.38), color: accent, wave_amp: 0.14, wave_count: 2, border_width: 0, bg_transparent: false };
  }
  if (type === "arch") {
    return { ...base, w: Math.round(w * 0.34), h: Math.round(h * 0.72), color: yellow, border_width: 0, bg_transparent: false };
  }
  if (type === "heart") {
    return { ...base, w: 84, h: 76, color: accent, border_width: 0, bg_transparent: false };
  }
  if (type === "ribbon") {
    return { ...base, w: 130, h: 34, color: accent, border_width: 0, bg_transparent: false };
  }
  if (type === "triangle") {
    return { ...base, x: 0, y: 0, w: 80, h: 80, color: accent, border_width: 0, bg_transparent: false };
  }
  if (type === "line") {
    return { ...base, w: 120, h: 10, color: accent, orientation: "horizontal", stroke_width: 2 };
  }
  if (type === "image") {
    return { ...base, w: 90, h: 90, image_src: "/assets/library/limao_demo.png", dithering: "nearest", auto_scale: true, bg_transparent: true };
  }
  if (type === "rank") {
    return { ...base, w: 90, h: 18, color: accent, border_color: "#000000", value: 5, max_stars: 5, bind: "#rank" };
  }
  if (type === "date") {
    return { ...base, w: 90, h: 20, format: "%d/%m/%Y", font_family: "segoe_bold", font_size: 12, text_align: "left" };
  }
  if (type === "time") {
    return { ...base, w: 60, h: 20, format: "%H:%M", font_family: "segoe_bold", font_size: 12, text_align: "left" };
  }
  if (type === "code") {
    return { ...base, w: 120, h: 24, code_expr: "f'-{round((1 - pp/pop)*100)}% OFF' if pop > pp else 'OFERTA'", font_family: "arial_black", font_size: 12, color: accent, text_align: "center" };
  }
  if (type === "badge") {
    return { ...base, name: "Selo Varejo", w: 112, h: 34, text: "OFERTA", badge_style: "pill", color: accent, text_color: "#FFFFFF", border_color: "#000000", font_family: "arial_black", font_size: 16, show_border: false, bg_transparent: false };
  }
  if (type === "atacarejo") {
    return { ...base, name: "Caixa Atacarejo", w: Math.min(w - 16, 236), h: Math.min(h - 16, 84), color: accent, bg_color: "#FFFFFF", text_color: "#FFFFFF", border_color: "#000000", border_radius: 6, label_varejo: "Varejo (1 un.)", preco_varejo: "R$ 19,90", label_atacado: "A partir de 3 un.", preco_atacado: "R$ 16,90", bg_transparent: false };
  }
  if (type === "icon") {
    return { ...base, name: "Ícone Setor", w: 48, h: 48, icon_name: "hortifruti", icon_frame: "circle", color: "#000000", bg_color: yellow, bg_transparent: false };
  }
  return base;
}

function addBlock(type, cx = null, cy = null) {
  const blk = defaultBlock(type, cx, cy);
  blk.x = Math.max(0, Math.min(state.template.width - 10, blk.x));
  blk.y = Math.max(0, Math.min(state.template.height - 10, blk.y));
  state.template.blocks.push(blk);
  state.selectedId = blk.id;
  pushHistory();
  syncAllUI();
  scheduleRender(true);

  if (type === "image") {
    openImageModal((url, ditherChoice) => {
      blk.image_src = url;
      if (ditherChoice) blk.dithering = ditherChoice;
      pushHistory();
      syncAllUI();
      scheduleRender(true);
    });
  } else if (type === "icon") {
    openIconPickerModal((iconName, frame) => {
      blk.icon_name = iconName;
      blk.icon_frame = frame;
      blk.name = `Ícone ${SECTOR_ICONS.find((x) => x.id === iconName)?.label || iconName}`;
      pushHistory();
      syncAllUI();
      scheduleRender(true);
    });
  }
}

/* ---------- RENDERING (PYTHON BACKEND) ---------- */
function scheduleRender(immediate = false) {
  clearTimeout(state.renderTimer);
  state.renderTimer = setTimeout(renderNow, immediate ? 15 : 110);
}

async function renderNow() {
  if (!state.template) return;
  try {
    const resp = await fetch("/api/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        template: state.template,
        use_bind_data: state.useBindData,
        scale: 1,
        hd_edit: state.hdEdit,
      }),
    });
    const data = await resp.json();
    const imgEl = $("stageRenderImg");
    imgEl.classList.toggle("hd-mode", state.hdEdit);
    imgEl.src = (state.hdEdit && data.preview_hd) ? data.preview_hd : data.preview_1x;
    $("minimapImg").src = data.preview_1x;
    $("minimapDim").textContent = `${data.width}×${data.height}`;
    const m = activeModel();
    const mm = m.hardware?.mm ? `${m.hardware.mm} • ` : "";
    $("minimapMeta").textContent = `${mm}${data.paleta} • ${data.colors_count} cores usadas`;
    const pill = $("renderStatus");
    if (pill) {
      pill.style.display = "none";
      pill.classList.remove("busy");
    }
  } catch (err) {
    const pill = $("renderStatus");
    if (pill) {
      pill.style.display = "inline-flex";
      pill.textContent = "Erro ao renderizar";
    }
  }
}

function syncHardwareMockup() {
  const m = activeModel();
  const hw = m.hardware;
  if (!hw) return;

  const brandEl = $("minimapBrand");
  if (brandEl) brandEl.textContent = hw.brand_label || m.code;

  const applyTo = (frameId, scrId) => {
    const fEl = $(frameId);
    const sEl = $(scrId);
    if (!fEl || !sEl) return;
    if (fEl.dataset.url !== hw.frame_url) {
      fEl.src = hw.frame_url;
      fEl.dataset.url = hw.frame_url;
    }
    sEl.style.left = `${hw.screen.left_pct}%`;
    sEl.style.top = `${hw.screen.top_pct}%`;
    sEl.style.width = `${hw.screen.width_pct}%`;
    sEl.style.height = `${hw.screen.height_pct}%`;
  };

  applyTo("minimapHwFrame", "minimapImg");
  applyTo("previewHwFrame", "previewHwScreen");
  const pLbl = $("previewHwLabel");
  if (pLbl) pLbl.textContent = `${m.code} — ${hw.brand_label}${hw.mm ? " • " + hw.mm : ""}`;
}

/* ---------- SYNC UI ---------- */
function syncAllUI() {
  if (!state.template) return;
  $("modelSelect").value = state.template.model_code || "ESL-42BWRY";
  syncHardwareMockup();
  renderPaletaBadges();
  resizeStageDOM();
  renderRulers();
  renderOverlayBoxes();
  renderToolbarSelection();
  renderProperties();
  renderBlockList();
  $("footerInfo").textContent = `Modelo: ${state.template.model_code} (${state.template.width}×${state.template.height} px) • Paleta: ${state.template.paleta}`;
}

function renderPaletaBadges() {
  const colors = activePaletteColors();
  $("paletaBadges").innerHTML = colors
    .map((hex) => `<span class="pal-dot" style="background:${hex}" title="${hex}"></span>`)
    .join("");

  const blk = selectedBlock();
  const curColor = blk ? blk.color : state.template.bg_color;
  $("tbSwatches").innerHTML = colors
    .map((hex) => `<button class="swatch-btn ${curColor === hex ? "active" : ""}" style="background:${hex}" data-swatch="${hex}" title="${hex}"></button>`)
    .join("");
  $("tbSwatches").querySelectorAll(".swatch-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      applyColorToSelection(btn.dataset.swatch);
    });
  });

  renderTonePopover(curColor);
}

function applyColorToSelection(val) {
  const blk = selectedBlock();
  if (blk) {
    blk.color = val;
  } else {
    state.template.bg_mode = "solid";
    state.template.bg_color = val;
  }
  pushHistory();
  syncAllUI();
  scheduleRender(true);
}

function renderTonePopover(curColor) {
  const pop = $("tonePopover");
  if (!pop) return;
  const tones = supportedGondolTones(false);
  const byCat = {};
  tones.forEach((t) => {
    (byCat[t.category] = byCat[t.category] || []).push(t);
  });
  const totalCount = tones.length + activePaletteColors().length;
  let html = `<div style="font-size:10px;color:var(--muted);margin-bottom:6px;">
    <strong>Jamtone (${state.template.paleta})</strong> — ${totalCount} cores compatíveis com esta etiqueta
  </div>`;
  Object.entries(byCat).forEach(([cat, items]) => {
    html += `<div class="tone-cat-title"><span>${cat}</span><span>${items.length}</span></div>`;
    html += `<div class="tone-grid">${items.map((t) => `
      <button class="tone-chip ${curColor === t.id ? "active" : ""}"
              style="background:${t.previewHex}"
              data-tone-id="${t.id}"
              title="${t.name} (${t.id})"></button>`).join("")}</div>`;
  });
  pop.innerHTML = html;
  pop.querySelectorAll("[data-tone-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      applyColorToSelection(btn.dataset.toneId);
      pop.classList.remove("open");
    });
  });
}

function resizeStageDOM() {
  const z = state.zoom;
  const w = Math.round(state.template.width * z);
  const h = Math.round(state.template.height * z);
  const stage = $("stage");
  stage.style.width = `${w}px`;
  stage.style.height = `${h}px`;
}

function renderRulers() {
  const wrapper = $("stageWrapper");
  wrapper.querySelectorAll(".stage-ruler-top, .stage-ruler-left").forEach((el) => el.remove());

  const z = state.zoom;
  const w = state.template.width;
  const h = state.template.height;

  const rTop = document.createElement("div");
  rTop.className = "stage-ruler-top";
  rTop.style.width = `${Math.round(w * z)}px`;
  const step = w >= 600 ? 100 : 50;
  for (let px = 0; px <= w; px += 10) {
    const tick = document.createElement("div");
    const major = px % step === 0;
    tick.className = `ruler-tick-x ${major ? "major" : ""}`;
    tick.style.left = `${Math.round(px * z)}px`;
    if (major) tick.textContent = px;
    rTop.appendChild(tick);
  }

  const rLeft = document.createElement("div");
  rLeft.className = "stage-ruler-left";
  rLeft.style.height = `${Math.round(h * z)}px`;
  for (let py = 0; py <= h; py += 10) {
    const tick = document.createElement("div");
    const major = py % step === 0;
    tick.className = `ruler-tick-y ${major ? "major" : ""}`;
    tick.style.top = `${Math.round(py * z)}px`;
    if (major && py > 0) tick.innerHTML = `<span>${py}</span>`;
    rLeft.appendChild(tick);
  }

  wrapper.prepend(rLeft);
  wrapper.prepend(rTop);
}

function renderOverlayBoxes() {
  const layer = $("overlayLayer");
  layer.innerHTML = "";
  const z = state.zoom;

  state.template.blocks.forEach((blk) => {
    if (blk.visible === false) return;
    const box = document.createElement("div");
    box.className = `el-box ${blk.id === state.selectedId ? "selected" : ""} ${blk.locked ? "locked" : ""}`;
    box.dataset.id = blk.id;
    box.style.left = `${blk.x * z}px`;
    box.style.top = `${blk.y * z}px`;
    box.style.width = `${Math.max(4, blk.w * z)}px`;
    box.style.height = `${Math.max(4, blk.h * z)}px`;
    const rot = Number(blk.rotation || 0) % 360;
    if (rot && rot % 90 !== 0) {
      box.style.transform = `rotate(${rot}deg)`;
    }

    const rh = document.createElement("div");
    rh.className = "rotate-handle";
    rh.dataset.handle = "rotate";
    rh.title = "Arraste para girar o elemento (Shift = passos de 15°)";
    rh.textContent = "↻";
    box.appendChild(rh);

    ["nw", "n", "ne", "e", "se", "s", "sw", "w"].forEach((dir) => {
      const h = document.createElement("div");
      h.className = `handle ${dir}`;
      h.dataset.handle = dir;
      box.appendChild(h);
    });

    box.addEventListener("mousedown", (e) => onBoxMouseDown(e, blk));
    box.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (state.selectedId !== blk.id) {
        state.selectedId = blk.id;
        syncAllUI();
      }
      openBlockCtxMenu(e.clientX, e.clientY);
    });
    layer.appendChild(box);
  });
}

function renderToolbarSelection() {
  const blk = selectedBlock();
  $("btnDeselect").style.display = blk ? "inline" : "none";
  if (!blk) {
    $("tbX").value = "";
    $("tbY").value = "";
    $("tbW").value = "";
    $("tbH").value = "";
    if ($("tbRot")) $("tbRot").value = "";
    $("footerCoords").textContent = "Clique em um bloco no canvas para editar";
    return;
  }
  $("tbX").value = Math.round(blk.x);
  $("tbY").value = Math.round(blk.y);
  $("tbW").value = Math.round(blk.w);
  $("tbH").value = Math.round(blk.h);
  if ($("tbRot")) $("tbRot").value = Math.round(blk.rotation || 0);
  $("footerCoords").textContent = `${blk.name || blk.type} — X:${Math.round(blk.x)} Y:${Math.round(blk.y)} W:${Math.round(blk.w)} H:${Math.round(blk.h)} ↻${Math.round(blk.rotation || 0)}°`;
}

/* ---------- DRAG, RESIZE & SNAP GUIDES ---------- */
function onBoxMouseDown(e, blk) {
  e.stopPropagation();
  const handle = e.target.dataset.handle || null;
  if (state.selectedId !== blk.id) {
    state.selectedId = blk.id;
    $("overlayLayer").querySelectorAll(".el-box").forEach((el) => {
      el.classList.toggle("selected", el.dataset.id === blk.id);
    });
    renderToolbarSelection();
    renderProperties();
    renderBlockList();
    renderPaletaBadges();
  }
  if (blk.locked) return;

  if (handle === "rotate") {
    const stageRect = $("stage").getBoundingClientRect();
    const z = state.zoom;
    state.dragInfo = {
      mode: "rotate",
      blk,
      centerX: stageRect.left + (blk.x + blk.w / 2) * z,
      centerY: stageRect.top + (blk.y + blk.h / 2) * z,
      moved: false,
    };
    return;
  }

  state.dragInfo = {
    mode: "block",
    blk,
    handle,
    startMouseX: e.clientX,
    startMouseY: e.clientY,
    origX: blk.x,
    origY: blk.y,
    origW: blk.w,
    origH: blk.h,
    moved: false,
  };
}

window.addEventListener("mousemove", (e) => {
  if (!state.dragInfo) return;
  const d = state.dragInfo;
  const z = state.zoom;
  const dx = Math.round((e.clientX - d.startMouseX) / z);
  const dy = Math.round((e.clientY - d.startMouseY) / z);
  if (Math.abs(dx) > 0 || Math.abs(dy) > 0) d.moved = true;

  if (d.mode === "rotate") {
    d.moved = true;
    const rad = Math.atan2(e.clientY - d.centerY, e.clientX - d.centerX);
    let deg = Math.round((rad * 180) / Math.PI + 90);
    deg = ((deg % 360) + 360) % 360;
    if (e.shiftKey) deg = Math.round(deg / 15) * 15 % 360;
    d.blk.rotation = deg;
    const box = $("overlayLayer").querySelector(`[data-id="${d.blk.id}"]`);
    if (box) box.style.transform = `rotate(${deg}deg)`;
    renderToolbarSelection();
    return;
  }

  if (d.mode === "stage") {
    let nw = d.origW;
    let nh = d.origH;
    if (d.handle.includes("e")) nw = Math.max(64, Math.min(2000, d.origW + dx));
    if (d.handle.includes("s")) nh = Math.max(64, Math.min(2000, d.origH + dy));
    state.template.width = nw;
    state.template.height = nh;

    // Escala proporcionalmente todos os blocos internos (a menos que Alt esteja pressionado)
    if (!e.altKey && d.origBlocks?.length) {
      const sx = nw / d.origW;
      const sy = nh / d.origH;
      const sFont = Math.min(sx, sy);
      state.template.blocks.forEach((b, idx) => {
        const ob = d.origBlocks[idx];
        if (!ob) return;
        b.x = Math.round((ob.x || 0) * sx);
        b.y = Math.round((ob.y || 0) * sy);
        b.w = Math.max(8, Math.round((ob.w || 20) * sx));
        b.h = Math.max(8, Math.round((ob.h || 20) * sy));
        if (ob.font_size) b.font_size = Math.max(7, Math.round(ob.font_size * sFont));
      });
    }

    resizeStageDOM();
    renderRulers();
    renderOverlayBoxes();
    $("footerInfo").textContent = `Modelo: ${state.template.model_code} (${nw}×${nh} px) • Paleta: ${state.template.paleta} ${e.altKey ? "(Sem escalar blocos)" : "(Escalando blocos)"}`;
    return;
  }

  const blk = d.blk;
  const guides = [];

  if (!d.handle) {
    let nx = d.origX + dx;
    let ny = d.origY + dy;

    const snap = computeSnap(blk.id, nx, ny, blk.w, blk.h);
    nx = snap.x;
    ny = snap.y;
    guides.push(...snap.guides);

    blk.x = nx;
    blk.y = ny;
  } else {
    const hnd = d.handle;
    let nx = d.origX, ny = d.origY, nw = d.origW, nh = d.origH;
    if (hnd.includes("e")) nw = Math.max(8, d.origW + dx);
    if (hnd.includes("s")) nh = Math.max(8, d.origH + dy);
    if (hnd.includes("w")) { nw = Math.max(8, d.origW - dx); nx = d.origX + (d.origW - nw); }
    if (hnd.includes("n")) { nh = Math.max(8, d.origH - dy); ny = d.origY + (d.origH - nh); }
    blk.x = nx; blk.y = ny; blk.w = nw; blk.h = nh;
  }

  renderGuides(guides);
  const box = $("overlayLayer").querySelector(`[data-id="${blk.id}"]`);
  if (box) {
    box.style.left = `${blk.x * z}px`;
    box.style.top = `${blk.y * z}px`;
    box.style.width = `${blk.w * z}px`;
    box.style.height = `${blk.h * z}px`;
  }
  renderToolbarSelection();
});

window.addEventListener("mouseup", () => {
  if (!state.dragInfo) return;
  const info = state.dragInfo;
  state.dragInfo = null;
  renderGuides([]);
  if (info.moved) {
    pushHistory();
    syncAllUI();
    scheduleRender(true);
  }
});

function computeSnap(selfId, x, y, w, h) {
  const tol = 4;
  const cw = state.template.width;
  const ch = state.template.height;
  const candX = [0, Math.round(cw / 2), cw];
  const candY = [0, Math.round(ch / 2), ch];

  state.template.blocks.forEach((b) => {
    if (b.id === selfId || b.visible === false) return;
    candX.push(b.x, Math.round(b.x + b.w / 2), b.x + b.w);
    candY.push(b.y, Math.round(b.y + b.h / 2), b.y + b.h);
  });

  const guides = [];
  let rx = x, ry = y;

  for (const tx of candX) {
    if (Math.abs(x - tx) <= tol) { rx = tx; guides.push({ type: "v", pos: tx }); break; }
    if (Math.abs(x + w / 2 - tx) <= tol) { rx = Math.round(tx - w / 2); guides.push({ type: "v", pos: tx }); break; }
    if (Math.abs(x + w - tx) <= tol) { rx = tx - w; guides.push({ type: "v", pos: tx }); break; }
  }
  for (const ty of candY) {
    if (Math.abs(y - ty) <= tol) { ry = ty; guides.push({ type: "h", pos: ty }); break; }
    if (Math.abs(y + h / 2 - ty) <= tol) { ry = Math.round(ty - h / 2); guides.push({ type: "h", pos: ty }); break; }
    if (Math.abs(y + h - ty) <= tol) { ry = ty - h; guides.push({ type: "h", pos: ty }); break; }
  }
  return { x: rx, y: ry, guides };
}

function renderGuides(guides) {
  const gl = $("guidesLayer");
  gl.innerHTML = "";
  const z = state.zoom;
  guides.forEach((g) => {
    const line = document.createElement("div");
    line.className = `guide-line ${g.type}`;
    if (g.type === "v") line.style.left = `${g.pos * z}px`;
    else line.style.top = `${g.pos * z}px`;
    gl.appendChild(line);
  });
}

/* ---------- PROPERTIES PANEL ---------- */
function renderProperties() {
  const body = $("propertiesBody");
  const blk = selectedBlock();
  const colors = activePaletteColors();
  const colorSelect = (val, key, allowTones = false) => {
    const pureOpts = colors.map((c) => `<option value="${c}" ${val === c ? "selected" : ""}>${colorLabel(c)} (${c})</option>`).join("");
    if (!allowTones) {
      return `<select data-prop="${key}">${pureOpts}</select>`;
    }
    const tones = supportedGondolTones(false);
    const byCat = {};
    tones.forEach((t) => { (byCat[t.category] = byCat[t.category] || []).push(t); });
    const toneGroups = Object.entries(byCat).map(([cat, list]) =>
      `<optgroup label="Jamtone — ${cat}">${list.map((t) => `<option value="${t.id}" ${val === t.id ? "selected" : ""}>${t.name}</option>`).join("")}</optgroup>`
    ).join("");
    return `<select data-prop="${key}"><optgroup label="Cores Puras">${pureOpts}</optgroup>${toneGroups}</select>`;
  };

  if (!blk) {
    $("propsTitle").textContent = "Properties (Template)";
    const t = state.template;
    body.innerHTML = `
      <div class="prop-field"><label>Temp Name</label><input type="text" data-tprop="name" value="${esc(t.name || "")}" /></div>
      <div class="prop-row">
        <div class="prop-field"><label>Largura (px)</label><input type="number" data-tprop="width" value="${t.width}" min="64" max="2000" /></div>
        <div class="prop-field"><label>Altura (px)</label><input type="number" data-tprop="height" value="${t.height}" min="64" max="2000" /></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Paleta E-Paper</label>
          <select data-tprop="paleta">
            <option value="BW" ${t.paleta === "BW" ? "selected" : ""}>BW (2 Cores)</option>
            <option value="BWR" ${t.paleta === "BWR" ? "selected" : ""}>BWR (3 Cores)</option>
            <option value="BWRY" ${t.paleta === "BWRY" ? "selected" : ""}>BWRY (4 Cores)</option>
            <option value="6C" ${t.paleta === "6C" ? "selected" : ""}>6C (Spectra 6 — 6 Cores)</option>
          </select>
        </div>
        <div class="prop-field"><label>Rotação Global</label>
          <select data-tprop="rotation">
            <option value="0" ${t.rotation == 0 ? "selected" : ""}>0°</option>
            <option value="180" ${t.rotation == 180 ? "selected" : ""}>180°</option>
          </select>
        </div>
      </div>
      <div class="prop-field"><label>Modo de Fundo</label>
        <select data-tprop="bg_mode">
          <option value="solid" ${t.bg_mode === "solid" ? "selected" : ""}>Cor Sólida</option>
          <option value="procedural" ${t.bg_mode === "procedural" ? "selected" : ""}>Fundo Procedural Python</option>
          <option value="image" ${t.bg_mode === "image" ? "selected" : ""}>Imagem / Arte Base</option>
        </select>
      </div>
      ${t.bg_mode === "solid" ? `
        <div class="prop-field"><label>Bg-Color (Puras + Jamtone)</label>
          <select data-tprop="bg_color">
            <optgroup label="Cores Puras">
              ${colors.map((c) => `<option value="${c}" ${t.bg_color === c ? "selected" : ""}>${colorLabel(c)}</option>`).join("")}
            </optgroup>
            <optgroup label="Jamtone (${t.paleta})">
              ${supportedGondolTones(false).map((gt) => `<option value="${gt.id}" ${t.bg_color === gt.id ? "selected" : ""}>${gt.name} (${gt.category})</option>`).join("")}
            </optgroup>
          </select>
          <div class="prop-tone-grid">
            ${supportedGondolTones(true).map((gt) => `<button type="button" class="tone-chip ${t.bg_color === gt.id ? "active" : ""}" style="background:${gt.previewHex}" data-quick-bg="${gt.id}" title="${gt.name}"></button>`).join("")}
          </div>
        </div>` : ""}
      ${t.bg_mode === "procedural" ? `
        <div class="prop-field"><label>Estilo Procedural</label>
          <select data-tprop="bg_style">
            <option value="normal" ${t.bg_style === "normal" ? "selected" : ""}>Clássico Normal (Filete Bayer)</option>
            <option value="oferta" ${t.bg_style === "oferta" ? "selected" : ""}>Clássico Oferta (Pincel + Degradê)</option>
            <option value="clube" ${t.bg_style === "clube" ? "selected" : ""}>Clássico Clube (Cartão + Anéis)</option>
            <option value="header_red" ${t.bg_style === "header_red" ? "selected" : ""}>Cabeçalho Destaque</option>
            <option value="split_yellow" ${t.bg_style === "split_yellow" ? "selected" : ""}>Divisão Lateral (FutureShelf)</option>
          </select>
        </div>` : ""}
      ${t.bg_mode === "image" ? `
        <div class="prop-field"><label>Imagem de Fundo</label>
          <div style="display:flex;gap:4px;">
            <input type="text" data-tprop="bg_image" value="${esc(t.bg_image || "")}" placeholder="URL da imagem" />
            <button class="btn btn-secondary" id="btnPickBgImage">Escolher</button>
          </div>
        </div>
        <div class="prop-field"><label>Dithering do Fundo</label>
          <select data-tprop="bg_dithering">
            <option value="floyd_steinberg" ${t.bg_dithering === "floyd_steinberg" ? "selected" : ""}>Floyd-Steinberg</option>
            <option value="bayer" ${t.bg_dithering === "bayer" ? "selected" : ""}>Bayer 4×4</option>
            <option value="nearest" ${t.bg_dithering === "nearest" ? "selected" : ""}>Sólido (Nearest)</option>
          </select>
        </div>` : ""}
      <div class="prop-field"><label>Temp Rule (Regra Condicional)</label>
        <textarea rows="3" data-tprop="temp_rule" style="font-family:Consolas,monospace;">${esc(t.temp_rule || "")}</textarea>
      </div>
    `;

    body.querySelectorAll("[data-tprop]").forEach((el) => {
      el.addEventListener("change", () => {
        const k = el.dataset.tprop;
        let v = el.type === "number" ? Number(el.value) : el.value;
        if (k === "rotation") v = Number(v);
        state.template[k] = v;
        pushHistory();
        syncAllUI();
        scheduleRender(true);
      });
    });
    body.querySelectorAll("[data-quick-bg]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.template.bg_mode = "solid";
        state.template.bg_color = btn.dataset.quickBg;
        pushHistory(); syncAllUI(); scheduleRender(true);
      });
    });
    const bgBtn = $("btnPickBgImage");
    if (bgBtn) {
      bgBtn.addEventListener("click", () => {
        openImageModal((url) => {
          state.template.bg_image = url;
          pushHistory();
          syncAllUI();
          scheduleRender(true);
        });
      });
    }
    return;
  }

  $("propsTitle").textContent = `Properties (${blk.type})`;
  const bindOpts = state.catalog.bind_fields.map((bf) =>
    `<option value="${bf.code}" ${(blk.bind || "") === bf.code ? "selected" : ""}>${bf.label}</option>`
  ).join("");
  const fontOpts = state.catalog.fonts.map((f) =>
    `<option value="${f.id}" ${blk.font_family === f.id ? "selected" : ""}>${f.label}</option>`
  ).join("");
  const cartazFxHtml = `
    <div style="margin-top:6px;padding-top:6px;border-top:1px dashed #cbd5e1;">
      <div style="font-size:10px;font-weight:700;color:#b91c1c;margin-bottom:4px;">ESTILO CARTAZISTA BR</div>
      <div class="prop-row">
        <label class="prop-check"><input type="checkbox" data-prop="cartaz_italic" ${blk.cartaz_italic ? "checked" : ""} /> Inclinado (~10°)</label>
        <label class="prop-check"><input type="checkbox" data-prop="cartaz_shadow" ${blk.cartaz_shadow ? "checked" : ""} /> Sombra/Borda</label>
      </div>
      <label class="prop-check"><input type="checkbox" data-prop="cartaz_drybrush" ${blk.cartaz_drybrush ? "checked" : ""} /> Pincel Cerda Seca</label>
    </div>
  `;

  let specific = "";
  if (blk.type === "text") {
    specific = `
      <div class="prop-field"><label>Text Content</label><textarea rows="2" data-prop="text">${esc(blk.text || "")}</textarea></div>
      <div class="prop-field"><label>Bind Data</label><select data-prop="bind">${bindOpts}</select></div>
      <div class="prop-row">
        <div class="prop-field"><label>Fonte</label><select data-prop="font_family">${fontOpts}</select></div>
        <div class="prop-field"><label>Tamanho</label><input type="number" data-prop="font_size" value="${blk.font_size || 14}" min="6" max="160" /></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Alinh. H</label>
          <select data-prop="text_align">
            <option value="left" ${blk.text_align === "left" ? "selected" : ""}>Esquerda</option>
            <option value="center" ${blk.text_align === "center" ? "selected" : ""}>Centro</option>
            <option value="right" ${blk.text_align === "right" ? "selected" : ""}>Direita</option>
          </select>
        </div>
        <div class="prop-field"><label>Alinh. V</label>
          <select data-prop="valign">
            <option value="top" ${blk.valign === "top" ? "selected" : ""}>Topo</option>
            <option value="middle" ${blk.valign === "middle" ? "selected" : ""}>Meio</option>
            <option value="bottom" ${blk.valign === "bottom" ? "selected" : ""}>Base</option>
          </select>
        </div>
      </div>
      <div class="prop-row">
        <label class="prop-check"><input type="checkbox" data-prop="underline" ${blk.underline ? "checked" : ""} /> Sublinhado</label>
        <label class="prop-check"><input type="checkbox" data-prop="strikethrough" ${blk.strikethrough ? "checked" : ""} /> Riscado (De)</label>
      </div>
      <label class="prop-check"><input type="checkbox" data-prop="auto_scale" ${blk.auto_scale ? "checked" : ""} /> Auto scale</label>
      ${cartazFxHtml}
    `;
  } else if (blk.type === "number") {
    specific = `
      <div class="prop-row">
        <div class="prop-field"><label>Value</label><input type="text" data-prop="value" value="${esc(blk.value || "19.99")}" /></div>
        <div class="prop-field"><label>Bind Data</label><select data-prop="bind">${bindOpts}</select></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Prefix</label><input type="text" data-prop="prefix" value="${esc(blk.prefix ?? "R$")}" /></div>
        <div class="prop-field"><label>Suffix</label><input type="text" data-prop="suffix" value="${esc(blk.suffix || "")}" /></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Modo Preço</label>
          <select data-prop="price_mode">
            <option value="split" ${blk.price_mode === "split" ? "selected" : ""}>Inteiro + Centavos</option>
            <option value="plain" ${blk.price_mode === "plain" ? "selected" : ""}>Simples</option>
          </select>
        </div>
        <div class="prop-field"><label>Tamanho Int.</label><input type="number" data-prop="font_size" value="${blk.font_size || 38}" min="10" max="180" /></div>
      </div>
      <div class="prop-field"><label>Fonte (Int Part)</label><select data-prop="font_family">${fontOpts}</select></div>
      <label class="prop-check"><input type="checkbox" data-prop="pill_prefix" ${blk.pill_prefix ? "checked" : ""} /> Pílula no Prefixo (R$)</label>
      ${blk.pill_prefix ? `<div class="prop-row">
        <div class="prop-field"><label>Fundo Pílula</label>${colorSelect(blk.pill_bg, "pill_bg")}</div>
        <div class="prop-field"><label>Texto Pílula</label>${colorSelect(blk.pill_fg, "pill_fg")}</div>
      </div>` : ""}
      ${cartazFxHtml}
    `;
  } else if (blk.type === "barcode") {
    specific = `
      <div class="prop-field"><label>Código EAN / Texto</label><input type="text" data-prop="text" value="${esc(blk.text || "")}" /></div>
      <div class="prop-field"><label>Bind Data</label><select data-prop="bind">${bindOpts}</select></div>
      <label class="prop-check"><input type="checkbox" data-prop="show_digits" ${blk.show_digits !== false ? "checked" : ""} /> Mostrar dígitos abaixo</label>
    `;
  } else if (blk.type === "qrcode") {
    specific = `
      <div class="prop-field"><label>Text Content / URL</label><input type="text" data-prop="text" value="${esc(blk.text || "")}" /></div>
      <div class="prop-field"><label>Bind Data</label><select data-prop="bind">${bindOpts}</select></div>
    `;
  } else if (blk.type === "rect" || blk.type === "circle" || blk.type === "starburst") {
    specific = `
      ${blk.type === "rect" ? `
        <div class="prop-row">
          <div class="prop-field"><label>Border Radius</label><input type="number" data-prop="border_radius" value="${blk.border_radius || 0}" min="0" max="100" /></div>
          <div class="prop-field"><label>Padrão Dither</label>
            <select data-prop="dither_pattern">
              <option value="none" ${blk.dither_pattern === "none" ? "selected" : ""}>Sólido</option>
              <option value="xadrez" ${blk.dither_pattern === "xadrez" ? "selected" : ""}>Xadrez 50%</option>
              <option value="bayer_25" ${blk.dither_pattern === "bayer_25" ? "selected" : ""}>Bayer 25%</option>
              <option value="bayer_75" ${blk.dither_pattern === "bayer_75" ? "selected" : ""}>Bayer 75%</option>
              <option value="grad_h" ${blk.dither_pattern === "grad_h" ? "selected" : ""}>Degradê Horiz.</option>
              <option value="grad_v" ${blk.dither_pattern === "grad_v" ? "selected" : ""}>Degradê Vert.</option>
            </select>
          </div>
        </div>
        ${blk.dither_pattern && blk.dither_pattern !== "none" ? `<div class="prop-field"><label>Cor Secundária (Dither)</label>${colorSelect(blk.color2 || "#FFFFFF", "color2")}</div>` : ""}
      ` : ""}
      ${blk.type === "starburst" ? `
        <div class="prop-row">
          <div class="prop-field"><label>Pontas (Spikes)</label><input type="number" data-prop="spikes" value="${blk.spikes || 12}" min="6" max="32" /></div>
          <div class="prop-field"><label>Raio Interno</label><input type="number" step="0.05" data-prop="inner_ratio" value="${blk.inner_ratio || 0.72}" min="0.3" max="0.95" /></div>
        </div>` : ""}
      <div class="prop-row">
        <div class="prop-field"><label>Borda (px)</label><input type="number" data-prop="border_width" value="${blk.border_width || 0}" min="0" max="12" /></div>
        <div class="prop-field"><label>Cor da Borda</label>${colorSelect(blk.border_color || "#000000", "border_color")}</div>
      </div>
    `;
  } else if (["diagonal", "wave", "arch", "heart", "ribbon", "triangle", "arrow_header", "brush_top", "wave_footer", "double_frame"].includes(blk.type)) {
    specific = `
      ${blk.type === "diagonal" ? `
        <div class="prop-field"><label>Inclinação Diagonal (-0.48 a 0.48)</label>
          <input type="number" step="0.04" data-prop="slant" value="${blk.slant ?? 0.28}" min="-0.48" max="0.48" />
        </div>` : ""}
      ${blk.type === "wave" ? `
        <div class="prop-row">
          <div class="prop-field"><label>Amplitude (0.05–0.3)</label><input type="number" step="0.02" data-prop="wave_amp" value="${blk.wave_amp ?? 0.14}" min="0.04" max="0.33" /></div>
          <div class="prop-field"><label>Ondas</label><input type="number" data-prop="wave_count" value="${blk.wave_count ?? 2}" min="1" max="6" /></div>
        </div>` : ""}
      <div class="prop-row">
        <div class="prop-field"><label>Borda (px)</label><input type="number" data-prop="border_width" value="${blk.border_width || 0}" min="0" max="12" /></div>
        <div class="prop-field"><label>Cor da Borda</label>${colorSelect(blk.border_color || "#000000", "border_color")}</div>
      </div>
    `;
  } else if (blk.type === "line") {
    specific = `
      <div class="prop-row">
        <div class="prop-field"><label>Orientação</label>
          <select data-prop="orientation">
            <option value="horizontal" ${blk.orientation === "horizontal" ? "selected" : ""}>Horizontal</option>
            <option value="vertical" ${blk.orientation === "vertical" ? "selected" : ""}>Vertical</option>
            <option value="diag_down" ${blk.orientation === "diag_down" ? "selected" : ""}>Diagonal ↘</option>
            <option value="diag_up" ${blk.orientation === "diag_up" ? "selected" : ""}>Diagonal ↗</option>
          </select>
        </div>
        <div class="prop-field"><label>Espessura</label><input type="number" data-prop="stroke_width" value="${blk.stroke_width || 2}" min="1" max="20" /></div>
      </div>
    `;
  } else if (blk.type === "image") {
    specific = `
      <div class="prop-field"><label>Image Source</label>
        <div style="display:flex;gap:4px;">
          <input type="text" data-prop="image_src" value="${esc(blk.image_src || "")}" />
          <button class="btn btn-secondary" id="btnChooseImgProp">Escolher</button>
        </div>
      </div>
      <div class="prop-field"><label>Image Dithering</label>
        <select data-prop="dithering">
          <option value="nearest" ${blk.dithering === "nearest" ? "selected" : ""}>Sem Dithering (Limpo p/ Logos e Ícones)</option>
          <option value="floyd_steinberg" ${blk.dithering === "floyd_steinberg" ? "selected" : ""}>Floyd-Steinberg (Fotos / Degradês)</option>
          <option value="bayer" ${blk.dithering === "bayer" ? "selected" : ""}>Bayer 4×4 (Textura Retrô)</option>
        </select>
      </div>
      <label class="prop-check"><input type="checkbox" data-prop="auto_scale" ${blk.auto_scale !== false ? "checked" : ""} /> Auto scale (Manter proporção)</label>
    `;
  } else if (blk.type === "rank") {
    specific = `
      <div class="prop-row">
        <div class="prop-field"><label>Estrelas Ativas</label><input type="number" data-prop="value" value="${blk.value ?? 5}" min="0" max="10" /></div>
        <div class="prop-field"><label>Máximo</label><input type="number" data-prop="max_stars" value="${blk.max_stars ?? 5}" min="1" max="10" /></div>
      </div>
    `;
  } else if (blk.type === "date" || blk.type === "time") {
    specific = `
      <div class="prop-field"><label>Formato (strftime)</label><input type="text" data-prop="format" value="${esc(blk.format || (blk.type === "date" ? "%d/%m/%Y" : "%H:%M"))}" /></div>
      <div class="prop-row">
        <div class="prop-field"><label>Fonte</label><select data-prop="font_family">${fontOpts}</select></div>
        <div class="prop-field"><label>Tamanho</label><input type="number" data-prop="font_size" value="${blk.font_size || 12}" min="6" max="100" /></div>
      </div>
    `;
  } else if (blk.type === "code") {
    specific = `
      <div class="prop-field"><label>Expressão Dinâmica (&lt;/&gt;)</label>
        <textarea rows="3" data-prop="code_expr" style="font-family:Consolas,monospace;">${esc(blk.code_expr || "")}</textarea>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Fonte</label><select data-prop="font_family">${fontOpts}</select></div>
        <div class="prop-field"><label>Tamanho</label><input type="number" data-prop="font_size" value="${blk.font_size || 12}" min="6" max="100" /></div>
      </div>
    `;
  } else if (blk.type === "badge") {
    specific = `
      <div class="prop-field"><label>Selo Pronto (Aplicar Rápido)</label>
        <div style="display:flex;flex-wrap:wrap;gap:4px;">
          <button type="button" class="layer-order-btn" data-badge-preset="OFERTA|#FF0000|#FFFFFF|pill">OFERTA</button>
          <button type="button" class="layer-order-btn" data-badge-preset="CLUBE|#FFFF00|#000000|pill">CLUBE</button>
          <button type="button" class="layer-order-btn" data-badge-preset="LEVE 3 PAGUE 2|#000000|#FFFF00|outline">LEVE 3 PAGUE 2</button>
          <button type="button" class="layer-order-btn" data-badge-preset="NOVO|#FF0000|#FFFFFF|tag">NOVO</button>
          <button type="button" class="layer-order-btn" data-badge-preset="-20% OFF|#000000|#FFFFFF|burst">-20% OFF</button>
        </div>
      </div>
      <div class="prop-field"><label>Texto do Selo</label><input type="text" data-prop="text" value="${esc(blk.text || "OFERTA")}" /></div>
      <div class="prop-row">
        <div class="prop-field"><label>Formato do Selo</label>
          <select data-prop="badge_style">
            <option value="pill" ${blk.badge_style === "pill" ? "selected" : ""}>Pílula Arredondada</option>
            <option value="tag" ${blk.badge_style === "tag" ? "selected" : ""}>Etiqueta Recortada</option>
            <option value="burst" ${blk.badge_style === "burst" ? "selected" : ""}>Explosão Serrilhada</option>
            <option value="outline" ${blk.badge_style === "outline" ? "selected" : ""}>Moldura Dupla</option>
          </select>
        </div>
        <div class="prop-field"><label>Cor do Texto</label>${colorSelect(blk.text_color || "#FFFFFF", "text_color", false)}</div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Fonte</label><select data-prop="font_family">${fontOpts}</select></div>
        <div class="prop-field"><label>Tam. Máx.</label><input type="number" data-prop="font_size" value="${blk.font_size || 16}" min="8" max="80" /></div>
      </div>
    `;
  } else if (blk.type === "atacarejo") {
    specific = `
      <div class="prop-row">
        <div class="prop-field"><label>Rótulo Varejo</label><input type="text" data-prop="label_varejo" value="${esc(blk.label_varejo || "Varejo (1 un.)")}" /></div>
        <div class="prop-field"><label>Preço Varejo</label><input type="text" data-prop="preco_varejo" value="${esc(blk.preco_varejo || "R$ 19,90")}" /></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Rótulo Atacado</label><input type="text" data-prop="label_atacado" value="${esc(blk.label_atacado || "A partir de 3 un.")}" /></div>
        <div class="prop-field"><label>Preço Atacado</label><input type="text" data-prop="preco_atacado" value="${esc(blk.preco_atacado || "R$ 16,90")}" /></div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Texto Atacado</label>${colorSelect(blk.text_color || "#FFFFFF", "text_color", false)}</div>
        <div class="prop-field"><label>Borda / Raio</label><input type="number" data-prop="border_radius" value="${blk.border_radius ?? 6}" min="0" max="16" /></div>
      </div>
    `;
  } else if (blk.type === "icon") {
    specific = `
      <div class="prop-field"><label>Ícone do Setor (clique para trocar)</label>
        <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:4px;">
          ${SECTOR_ICONS.map((ic) => `
            <button type="button" class="img-card ${blk.icon_name === ic.id ? "selected" : ""}" style="padding:3px;" data-pick-icon="${ic.id}" title="${ic.label}">
              <img src="/api/icon-preview/${ic.id}?frame=${blk.icon_frame || "circle"}&paleta=${state.template.paleta}" style="height:28px;" />
            </button>`).join("")}
        </div>
      </div>
      <div class="prop-row">
        <div class="prop-field"><label>Ícone</label>
          <select data-prop="icon_name">
            ${SECTOR_ICONS.map((ic) => `<option value="${ic.id}" ${blk.icon_name === ic.id ? "selected" : ""}>${ic.label}</option>`).join("")}
          </select>
        </div>
        <div class="prop-field"><label>Moldura</label>
          <select data-prop="icon_frame">
            <option value="circle" ${blk.icon_frame === "circle" ? "selected" : ""}>Círculo</option>
            <option value="rounded" ${blk.icon_frame === "rounded" ? "selected" : ""}>Quadrado Arred.</option>
            <option value="none" ${blk.icon_frame === "none" ? "selected" : ""}>Sem Fundo</option>
          </select>
        </div>
      </div>
    `;
  }

  body.innerHTML = `
    <div class="prop-field"><label>Nome na Camada</label><input type="text" data-prop="name" value="${esc(blk.name || blk.type)}" /></div>
    <div class="prop-field"><label>Ordem (Por Cima / Por Baixo)</label>
      <div class="layer-order-bar">
        <button type="button" class="layer-order-btn" data-order="bottom" title="Enviar para trás de tudo">⤓ Fundo</button>
        <button type="button" class="layer-order-btn" data-order="down" title="Descer 1 camada">↓ Baixo</button>
        <button type="button" class="layer-order-btn" data-order="up" title="Subir 1 camada">↑ Cima</button>
        <button type="button" class="layer-order-btn" data-order="top" title="Trazer para frente de tudo">⤒ Topo</button>
      </div>
    </div>
    <div class="prop-row">
      <div class="prop-field"><label>X</label><input type="number" data-prop="x" value="${Math.round(blk.x)}" /></div>
      <div class="prop-field"><label>Y</label><input type="number" data-prop="y" value="${Math.round(blk.y)}" /></div>
    </div>
    <div class="prop-row">
      <div class="prop-field"><label>W</label><input type="number" data-prop="w" value="${Math.round(blk.w)}" min="4" /></div>
      <div class="prop-field"><label>H</label><input type="number" data-prop="h" value="${Math.round(blk.h)}" min="4" /></div>
    </div>
    <div class="prop-row">
      <div class="prop-field"><label>Cor Principal</label>${colorSelect(blk.color, "color", TONE_SUPPORTED_TYPES.includes(blk.type))}</div>
      <div class="prop-field"><label>Cor Fundo</label>${colorSelect(blk.bg_color || "#FFFFFF", "bg_color", blk.type === "icon")}</div>
    </div>
    ${TONE_SUPPORTED_TYPES.includes(blk.type) ? `
      <div class="prop-field"><label>Paleta Jamtone (${state.template.paleta})</label>
        <div class="prop-tone-grid">
          ${supportedGondolTones(true).map((gt) => `<button type="button" class="tone-chip ${blk.color === gt.id ? "active" : ""}" style="background:${gt.previewHex}" data-quick-color="${gt.id}" title="${gt.name}"></button>`).join("")}
        </div>
      </div>` : ""}
    <div class="prop-row">
      <div class="prop-field"><label>Rotation (0°–359°)</label>
        <div style="display:flex;gap:4px;">
          <input type="number" data-prop="rotation" value="${Math.round(blk.rotation || 0)}" min="0" max="359" />
          <button type="button" class="icon-btn" id="btnPropRot90" title="Girar +90°">↻90°</button>
        </div>
      </div>
      <div class="prop-field" style="justify-content:flex-end;">
        <label class="prop-check"><input type="checkbox" data-prop="bg_transparent" ${blk.bg_transparent ? "checked" : ""} /> Bg Transparent</label>
        <label class="prop-check"><input type="checkbox" data-prop="show_border" ${blk.show_border ? "checked" : ""} /> Show Border</label>
      </div>
    </div>
    <hr style="border:none;border-top:1px solid var(--border);margin:2px 0;" />
    ${specific}
  `;

  body.querySelectorAll("[data-prop]").forEach((el) => {
    const evt = el.tagName === "TEXTAREA" || el.type === "text" ? "input" : "change";
    el.addEventListener(evt, () => {
      const k = el.dataset.prop;
      let v;
      if (el.type === "checkbox") v = el.checked;
      else if (el.type === "number") v = Number(el.value);
      else if (k === "rotation") v = Number(el.value);
      else v = el.value;
      blk[k] = v;
      if (evt === "change") pushHistory();
      renderOverlayBoxes();
      renderToolbarSelection();
      renderBlockList();
      if (k === "dither_pattern" || k === "pill_prefix") renderProperties();
      scheduleRender(evt === "change");
    });
  });

  body.querySelectorAll("[data-pick-icon]").forEach((btn) => {
    btn.addEventListener("click", () => {
      blk.icon_name = btn.dataset.pickIcon;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });

  body.querySelectorAll("[data-badge-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const [txt, bg, fg, st] = btn.dataset.badgePreset.split("|");
      blk.text = txt;
      blk.color = bg;
      blk.text_color = fg;
      blk.badge_style = st;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });

  body.querySelectorAll("[data-order]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const ord = btn.dataset.order;
      if (ord === "top") moveLayerToEdge("top");
      else if (ord === "bottom") moveLayerToEdge("bottom");
      else if (ord === "up") moveLayer(1);
      else if (ord === "down") moveLayer(-1);
    });
  });

  body.querySelectorAll("[data-quick-color]").forEach((btn) => {
    btn.addEventListener("click", () => {
      blk.color = btn.dataset.quickColor;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });

  const btnRot90 = $("btnPropRot90");
  if (btnRot90) {
    btnRot90.addEventListener("click", () => {
      blk.rotation = (Math.round(blk.rotation || 0) + 90) % 360;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  }

  const btnImg = $("btnChooseImgProp");
  if (btnImg) {
    btnImg.addEventListener("click", () => {
      openImageModal((url, ditherChoice) => {
        blk.image_src = url;
        if (ditherChoice) blk.dithering = ditherChoice;
        pushHistory();
        syncAllUI();
        scheduleRender(true);
      });
    });
  }
}

/* ---------- BLOCK LIST (CAMADAS) ---------- */
function renderBlockList() {
  const list = $("blockList");
  const blocks = state.template.blocks;
  $("layersCount").textContent = `${blocks.length} blocos`;
  list.innerHTML = "";

  [...blocks].reverse().forEach((blk) => {
    const row = document.createElement("div");
    const svgLock = blk.locked
      ? `<svg class="ri-icon is-locked" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>`
      : `<svg class="ri-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>`;
    row.className = `layer-item ${blk.id === state.selectedId ? "selected" : ""}`;
    row.innerHTML = `
      <span class="l-type">${blk.type}</span>
      <span class="l-name">${esc(blk.name || blk.text || blk.type)}</span>
      ${blk.bind ? `<span class="l-bind">${blk.bind}</span>` : ""}
      <div class="layer-actions">
        <button data-act="up" title="Trazer para cima">↑</button>
        <button data-act="down" title="Enviar para baixo">↓</button>
        <button data-act="vis" title="Visibilidade">${blk.visible === false ? "🙈" : "👁"}</button>
        <button data-act="lock" title="${blk.locked ? "Desbloquear" : "Bloquear"}">${svgLock}</button>
        <button data-act="dup" title="Duplicar">⧉</button>
        <button data-act="del" title="Excluir">✕</button>
      </div>
    `;
    row.addEventListener("click", (e) => {
      const act = e.target.closest("button[data-act]")?.dataset.act;
      if (act === "up") {
        state.selectedId = blk.id; moveLayer(1); return;
      }
      if (act === "down") {
        state.selectedId = blk.id; moveLayer(-1); return;
      }
      if (act === "vis") {
        blk.visible = blk.visible === false;
        pushHistory(); syncAllUI(); scheduleRender(true); return;
      }
      if (act === "lock") {
        blk.locked = !blk.locked;
        syncAllUI(); return;
      }
      if (act === "dup") {
        const copy = { ...JSON.parse(JSON.stringify(blk)), id: uid(blk.type), x: blk.x + 8, y: blk.y + 8 };
        state.template.blocks.push(copy);
        state.selectedId = copy.id;
        pushHistory(); syncAllUI(); scheduleRender(true); return;
      }
      if (act === "del") {
        state.template.blocks = state.template.blocks.filter((b) => b.id !== blk.id);
        if (state.selectedId === blk.id) state.selectedId = null;
        pushHistory(); syncAllUI(); scheduleRender(true); return;
      }
      state.selectedId = blk.id;
      syncAllUI();
    });
    list.appendChild(row);
  });
}

/* ---------- CARTAZISTA BR ---------- */
state.czOpenGroups = state.czOpenGroups || { template: false, block_group: false };

function renderCartazistaPanel() {
  const box = $("cartazistaList");
  if (!box) return;
  const q = (($("czSearch")?.value) || "").trim().toLowerCase();
  const allItems = state.cartazista || [];
  const hintEl = $("czSizeHint");
  if (hintEl) hintEl.textContent = `${allItems.length} modelos`;

  const items = allItems.filter((it) =>
    it.title.toLowerCase().includes(q) || it.subtitle.toLowerCase().includes(q) || it.tag.toLowerCase().includes(q)
  );

  const alertEl = $("czSizeAlert");
  if (alertEl && state.template) {
    const isSmall = (state.template.width || 0) < 380;
    alertEl.style.display = isSmall ? "block" : "none";
    if (isSmall) {
      alertEl.textContent = "Dica: cartazes brilham em etiquetas 4.2\"+ (400×300 ou maiores).";
    }
  }

  if (!items.length) {
    box.innerHTML = `<div class="empty-msg">Nenhum item encontrado na biblioteca Cartaz.</div>`;
    return;
  }

  const groups = [
    { key: "template", label: "Modelos de Cartaz", list: items.filter((x) => x.kind === "template") },
    { key: "block_group", label: "Blocos de Cartaz", list: items.filter((x) => x.kind === "block_group") },
  ].filter((g) => g.list.length > 0);

  box.innerHTML = groups.map((g) => {
    const isOpen = q.length > 0 || !!state.czOpenGroups[g.key];
    return `
      <div class="cz-group ${isOpen ? "is-open" : ""}" data-cz-group="${g.key}">
        <button type="button" class="cz-group-btn" data-cz-toggle="${g.key}">
          <span class="cz-group-left">
            <span>${g.label}</span>
            <span class="cz-group-count">${g.list.length}</span>
          </span>
          <span class="cz-chev">▾</span>
        </button>
        <div class="cz-group-body">
          ${g.list.map((it) => `
            <button class="cz-item" data-cz-id="${esc(it.id)}" data-cz-kind="${esc(it.kind)}">
              <div class="cz-item-top">
                <strong>${esc(it.title)}</strong>
                <span class="cz-tag ${it.kind === "block_group" ? "is-block" : ""}">${esc(it.tag)}</span>
              </div>
              <span>${esc(it.subtitle)}</span>
            </button>
          `).join("")}
        </div>
      </div>
    `;
  }).join("");

  box.querySelectorAll("[data-cz-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.czToggle;
      state.czOpenGroups[k] = !state.czOpenGroups[k];
      btn.closest(".cz-group")?.classList.toggle("is-open", state.czOpenGroups[k]);
    });
  });

  box.querySelectorAll("[data-cz-id]").forEach((btn) => {
    btn.addEventListener("click", () => applyCartazistaItem(btn.dataset.czId, btn.dataset.czKind));
  });
}

async function applyCartazistaItem(itemId, kind) {
  const t = state.template;
  if (!t) return;
  if (kind === "template" && t.blocks && t.blocks.length > 0) {
    if (!confirm("Substituir os blocos atuais do editor por este Cartaz BR?")) return;
  }
  const qs = new URLSearchParams({
    width: String(t.width || 400),
    height: String(t.height || 300),
    paleta: String(t.paleta || "BWRY"),
    model_code: String(t.model_code || "ESL-42BWRY"),
  });
  const data = await fetch(`/api/cartazista/${encodeURIComponent(itemId)}?${qs.toString()}`).then((r) => r.json());
  if (data.kind === "template" && data.template) {
    state.template = data.template;
    state.selectedId = null;
    pushHistory(); syncAllUI(); fitZoom(); scheduleRender(true);
  } else if (data.kind === "block_group" && Array.isArray(data.blocks)) {
    const stamp = Date.now().toString(36).slice(-4);
    const added = data.blocks.map((b, i) => ({ ...b, id: `${b.id}_${stamp}_${i}` }));
    state.template.blocks.push(...added);
    state.selectedId = added.length ? added[added.length - 1].id : state.selectedId;
    pushHistory(); syncAllUI(); scheduleRender(true);
  }
}

/* ---------- MODALS ---------- */
function openModal(id) { $(id).classList.add("open"); }
function closeModal(id) { $(id).classList.remove("open"); }

function openIconPickerModal(onPick) {
  const title = $("modeModalTitle");
  const body = $("modeModalBody");
  const foot = $("modeModalFoot");
  let chosenFrame = "circle";
  title.textContent = "Escolher Ícone do Setor (10 Ícones 1-Bit)";

  const renderGrid = () => {
    body.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
        <span style="color:var(--muted);">Clique no ícone desejado para inserir no template:</span>
        <label style="font-weight:600;">Moldura:
          <select id="icoModalFrame" class="select-input">
            <option value="circle" ${chosenFrame === "circle" ? "selected" : ""}>Círculo</option>
            <option value="rounded" ${chosenFrame === "rounded" ? "selected" : ""}>Quadrado Arredondado</option>
            <option value="none" ${chosenFrame === "none" ? "selected" : ""}>Sem Fundo</option>
          </select>
        </label>
      </div>
      <div class="img-grid" style="grid-template-columns:repeat(5,1fr);">
        ${SECTOR_ICONS.map((ic) => `
          <div class="img-card" data-modal-icon="${ic.id}">
            <img src="/api/icon-preview/${ic.id}?frame=${chosenFrame}&paleta=${state.template.paleta}" />
            <span>${ic.label}</span>
          </div>`).join("")}
      </div>`;
    $("icoModalFrame").addEventListener("change", (e) => {
      chosenFrame = e.target.value;
      renderGrid();
    });
    body.querySelectorAll("[data-modal-icon]").forEach((card) => {
      card.addEventListener("click", () => {
        closeModal("modeModal");
        onPick(card.dataset.modalIcon, chosenFrame);
      });
    });
  };
  foot.innerHTML = `<button class="btn btn-secondary" data-close-modal="modeModal">Cancelar</button>`;
  foot.querySelectorAll("[data-close-modal]").forEach((b) => b.addEventListener("click", () => closeModal(b.dataset.closeModal)));
  renderGrid();
  openModal("modeModal");
}

async function openImageModal(onConfirm) {
  state.imagePickerCallback = onConfirm;
  state.selectedLibraryUrl = null;
  const resp = await fetch("/api/library");
  state.libraryCache = await resp.json();
  renderImgModalTab("library");
  openModal("imageModal");
}

function renderImgModalTab(tab) {
  document.querySelectorAll("#imgModalTabs .modal-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.imgTab === tab);
  });
  const body = $("imgModalBody");
  const lib = state.libraryCache || { library: [], uploads: [], hypoink_bgs: [] };

  if (tab === "upload_new") {
    body.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:10px;">
        <p style="margin:0;color:var(--muted);">Envie um PNG/JPG para a paleta <strong>${state.template.paleta}</strong> e compare <strong>Logos (Sólido)</strong>, <strong>Bayer 4×4 (Reticulado)</strong> e <strong>Floyd-Steinberg (Fotos)</strong> lado a lado:</p>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <input type="file" id="imgUploadFile" accept="image/*" />
          <button class="btn btn-primary" id="btnDoUploadImg">Enviar &amp; Comparar</button>
          <span id="imgUploadStatus" style="font-weight:600;color:#047857;"></span>
        </div>
        <div id="imgUploadCompare" class="dither-compare-grid" style="display:none;">
          <div class="dither-card" style="cursor:default;opacity:0.9;">
            <strong>Original (Referência)</strong>
            <img id="cmpOrig" alt="Original" />
            <span>Imagem enviada</span>
          </div>
          <div class="dither-card" data-pick-dither="nearest">
            <strong>Sem Dithering (Logos)</strong>
            <img id="cmpNearest" alt="Sem dithering" />
            <span>Ideal p/ logos e vetores</span>
          </div>
          <div class="dither-card" data-pick-dither="bayer">
            <strong>Bayer 4×4 (Reticulado)</strong>
            <img id="cmpBayer" alt="Bayer 4x4" />
            <span>Sombreado uniforme p/ degradês</span>
          </div>
          <div class="dither-card selected" data-pick-dither="floyd_steinberg">
            <strong>Floyd-Steinberg (Fotos)</strong>
            <img id="cmpFloyd" alt="Floyd-Steinberg" />
            <span>Ideal p/ garrafas e fotos</span>
          </div>
        </div>
      </div>`;
    $("btnDoUploadImg").addEventListener("click", async () => {
      const f = $("imgUploadFile").files[0];
      if (!f) return alert("Selecione uma imagem primeiro.");
      const fd = new FormData();
      fd.append("file", f);
      const up = await fetch("/api/library/upload", { method: "POST", body: fd }).then((r) => r.json());

      const runD = async (method) => {
        const fd2 = new FormData();
        fd2.append("file", f);
        fd2.append("paleta", state.template.paleta);
        fd2.append("method", method);
        return fetch("/api/dither-preview", { method: "POST", body: fd2 }).then((r) => r.json());
      };
      const [dpN, dpB, dpF] = await Promise.all([runD("nearest"), runD("bayer"), runD("floyd_steinberg")]);

      state.selectedLibraryUrl = (up.serverless && up.data_url) ? up.data_url : up.url;
      state.selectedUploadDither = "floyd_steinberg";
      $("cmpOrig").src = up.data_url || up.url;
      $("cmpNearest").src = dpN.dithered;
      $("cmpBayer").src = dpB.dithered;
      $("cmpFloyd").src = dpF.dithered;
      $("imgUploadStatus").textContent = `Salva como ${up.file} (${dpF.width}×${dpF.height} em ${dpF.paleta}) — clique na opção preferida`;
      $("imgUploadCompare").style.display = "grid";

      body.querySelectorAll("[data-pick-dither]").forEach((card) => {
        card.addEventListener("click", () => {
          body.querySelectorAll("[data-pick-dither]").forEach((x) => x.classList.remove("selected"));
          card.classList.add("selected");
          state.selectedUploadDither = card.dataset.pickDither;
        });
      });
    });
    return;
  }

  const items = tab === "library" ? lib.library : tab === "uploads" ? lib.uploads : lib.hypoink_bgs;
  if (!items.length) {
    body.innerHTML = `<div class="empty-msg">Nenhum item nesta aba ainda.</div>`;
    return;
  }
  body.innerHTML = `<div class="img-grid">${items.map((it) => `
    <div class="img-card" data-url="${it.url}">
      <img src="${it.url}" alt="${esc(it.name)}" />
      <span>${esc(it.name)}</span>
    </div>`).join("")}</div>`;
  body.querySelectorAll(".img-card").forEach((c) => {
    c.addEventListener("click", () => {
      body.querySelectorAll(".img-card").forEach((x) => x.classList.remove("selected"));
      c.classList.add("selected");
      state.selectedLibraryUrl = c.dataset.url;
    });
  });
}

async function openPreviewModal() {
  await refreshPreviewModal();
  openModal("previewModal");
}

async function refreshPreviewModal() {
  const sc = Number($("previewScaleSelect")?.value || 2);
  const resp = await fetch("/api/render", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      template: state.template,
      use_bind_data: false,
      scale: sc,
      hd_edit: true,
    }),
  });
  const data = await resp.json();
  const img1 = $("previewImg1x");
  const imgZ = $("previewImgZoom");
  const imgHw = $("previewHwScreen");
  if (imgHw) imgHw.src = data.preview_hd || data.preview_1x;
  syncHardwareMockup();
  img1.src = data.preview_1x;
  img1.style.width = `${data.width}px`;
  img1.style.height = `${data.height}px`;
  imgZ.src = data.preview_zoom;
  imgZ.style.width = `${data.width * sc}px`;
  imgZ.style.height = `${data.height * sc}px`;
  $("previewStats").textContent = `${data.width}×${data.height} px • Paleta ${data.paleta} (${data.colors_count} cores usadas) • Regra: ${data.rule_result} • ${data.render_ms}ms`;
}

async function downloadExportPng() {
  const resp = await fetch("/api/export", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      template: state.template,
      use_bind_data: state.useBindData,
    }),
  });
  const blob = await resp.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${(state.template.name || "template").replace(/\s+/g, "_")}_${state.template.width}x${state.template.height}.png`;
  a.click();
}

async function downloadExportZip(vendor) {
  const resp = await fetch(`/api/export/${vendor}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      template: state.template,
      use_bind_data: state.useBindData,
    }),
  });
  if (!resp.ok) {
    alert(`Erro ao exportar para ${vendor.toUpperCase()}.`);
    return;
  }
  const disp = resp.headers.get("Content-Disposition") || "";
  const m = disp.match(/filename="([^"]+)"/);
  const fname = m ? m[1] : `${vendor}_${(state.template.name || "template").replace(/\s+/g, "_")}.zip`;
  const blob = await resp.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = fname;
  a.click();

  if (vendor === "hypoink" && !localStorage.getItem("gp_hide_hypoink_tip")) {
    const title = $("modeModalTitle");
    const body = $("modeModalBody");
    const foot = $("modeModalFoot");
    title.textContent = "Como subir o .zip na plataforma Hypoink";
    body.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;line-height:1.55;">
        <div style="background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;padding:10px 12px;">
          <strong>Arquivo baixado:</strong> <code>${esc(fname)}</code>
        </div>
        <ol style="margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px;">
          <li>No painel da Hypoink (<strong>EPD Templates</strong>), <strong>não use</strong> o botão <em>Upload</em> no topo esquerdo (ele aceita apenas planilhas <code>.xlsx</code>).</li>
          <li>Clique primeiro em <strong>+ New</strong>, escolha o <strong>Type</strong> da etiqueta (ex.: <code>ESL-21BWRY</code> ou <code>ESL-37BWRY</code>), preencha nome/código e salve.</li>
          <li>Na tabela, clique no <strong>ícone cinza de Upload</strong> na linha do template criado e selecione este arquivo <code>.zip</code>.</li>
        </ol>
        <label style="display:flex;align-items:center;gap:6px;font-size:12px;color:#64748b;margin-top:4px;cursor:pointer;">
          <input type="checkbox" id="chkHideHypoinkTip" /> Não mostrar esta dica novamente
        </label>
      </div>`;
    foot.innerHTML = `<button class="btn btn-primary" data-close-modal="modeModal">Entendi</button>`;
    foot.querySelector("[data-close-modal]").addEventListener("click", () => {
      if ($("chkHideHypoinkTip")?.checked) localStorage.setItem("gp_hide_hypoink_tip", "1");
      closeModal("modeModal");
    });
    openModal("modeModal");
  } else if (vendor === "zkong" && !localStorage.getItem("gp_hide_zkong_tip")) {
    const title = $("modeModalTitle");
    const body = $("modeModalBody");
    const foot = $("modeModalFoot");
    title.textContent = "Como subir o .zip na plataforma Zkong";
    body.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;line-height:1.55;">
        <div style="background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;padding:10px 12px;">
          <strong>Arquivo baixado:</strong> <code>${esc(fname)}</code>
        </div>
        <ol style="margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px;">
          <li>No painel da Zkong, acesse <strong>Template Management → store template</strong> (aba <em>Single Item Template</em>).</li>
          <li>Clique em <strong>Import Template File</strong> → <strong>Select File</strong>, escolha este arquivo <code>.zip</code> e clique em <strong>Confirm</strong>.</li>
          <li>Para editar na Zkong, clique em <strong>Edit</strong> no template importado, selecione a <strong>Template Category</strong> e o <strong>Template Type</strong> da sua loja e salve para abrir o editor.</li>
        </ol>
        <label style="display:flex;align-items:center;gap:6px;font-size:12px;color:#64748b;margin-top:4px;cursor:pointer;">
          <input type="checkbox" id="chkHideZkongTip" /> Não mostrar esta dica novamente
        </label>
      </div>`;
    foot.innerHTML = `<button class="btn btn-primary" data-close-modal="modeModal">Entendi</button>`;
    foot.querySelector("[data-close-modal]").addEventListener("click", () => {
      if ($("chkHideZkongTip")?.checked) localStorage.setItem("gp_hide_zkong_tip", "1");
      closeModal("modeModal");
    });
    openModal("modeModal");
  }
}

/* ---------- MODE MODALS ---------- */
async function openModeModal(mode) {
  const title = $("modeModalTitle");
  const body = $("modeModalBody");
  const foot = $("modeModalFoot");
  foot.innerHTML = `<button class="btn btn-secondary" data-close-modal="modeModal">Fechar</button>`;

  if (mode === "fundos") {
    return;
  } else if (mode === "presets") {
    title.textContent = "Meus Presets — Templates Salvos pelo Usuário";
    const data = await fetch("/api/templates").then((r) => r.json());
    if (!data.templates.length) {
      body.innerHTML = `
        <div style="text-align:center;padding:28px 12px;display:flex;flex-direction:column;align-items:center;gap:12px;">
          <div style="font-size:13px;font-weight:700;color:#334155;">Você ainda não salvou nenhum template como preset.</div>
          <div style="font-size:11px;color:var(--muted);">Crie seu layout no canvas e clique em <strong>💾 Salvar</strong> para que ele fique salvo aqui para reutilizar no futuro.</div>
          <button class="btn btn-primary" id="btnSaveAsPresetNow">💾 Salvar Template Atual Agora</button>
        </div>`;
      $("btnSaveAsPresetNow").addEventListener("click", () => {
        closeModal("modeModal");
        $("btnSaveTemplate").click();
      });
    } else {
      body.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <span style="font-size:11px;color:var(--muted);">${data.templates.length} template(s) salvo(s) disponíveis para carregar:</span>
          <button class="btn btn-primary" id="btnSaveAsPresetNow">💾 Salvar Atual</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;">
          ${data.templates.map((t) => `
            <div class="layer-item" style="padding:10px;">
              <span class="l-type">${t.paleta || "BWRY"}</span>
              <span class="l-name"><strong>${esc(t.name)}</strong> — ${t.model_code || ""} (${t.width}×${t.height} px • ${t.blocks_count} blocos${state.currentUser?.role === "admin" && t.created_by ? ` • por ${esc(t.created_by)}` : ""})</span>
              <button class="btn btn-primary" data-load-preset-file="${t.filename}">Carregar</button>
              <button class="icon-btn danger" data-del-preset-file="${t.filename}" title="Excluir preset">🗑</button>
            </div>`).join("")}
        </div>`;
      $("btnSaveAsPresetNow").addEventListener("click", () => {
        closeModal("modeModal");
        $("btnSaveTemplate").click();
      });
      body.querySelectorAll("[data-load-preset-file]").forEach((b) => {
        b.addEventListener("click", async () => {
          state.template = await fetch(`/api/templates/${encodeURIComponent(b.dataset.loadPresetFile)}`).then((r) => r.json());
          state.selectedId = null;
          pushHistory(); syncAllUI(); fitZoom(); scheduleRender(true); closeModal("modeModal");
        });
      });
      body.querySelectorAll("[data-del-preset-file]").forEach((b) => {
        b.addEventListener("click", async () => {
          await fetch(`/api/templates/${encodeURIComponent(b.dataset.delPresetFile)}`, { method: "DELETE" });
          openModeModal("presets");
        });
      });
    }
    openModal("modeModal");
  } else if (mode === "dither") {
    title.textContent = "Modo 4: Importar Arte Externa (Canva / Photoshop) + Dithering";
    body.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:12px;">
        <input type="file" id="extArtFile" accept="image/*" />
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <label>Algoritmo:
            <select id="extArtMethod" class="select-input">
              <option value="floyd_steinberg">Floyd-Steinberg (Foto / Ilustração)</option>
              <option value="bayer">Bayer 4×4 (Textura Retrô E-Ink)</option>
              <option value="nearest">Nearest (Cores Puras / Vetor)</option>
            </select>
          </label>
          <button class="btn btn-primary" id="btnTestExtDither">Gerar Preview Dither</button>
        </div>
        <div id="extArtOut" style="display:none;flex-direction:column;gap:10px;">
          <img id="extArtPreview" style="max-width:100%;max-height:260px;object-fit:contain;image-rendering:pixelated;border:1px solid #334155;" />
          <div style="display:flex;gap:8px;">
            <button class="btn btn-primary" id="btnApplyAsBg">Aplicar como Fundo do Template</button>
            <button class="btn btn-secondary" id="btnApplyAsBlock">Inserir como Bloco de Imagem</button>
          </div>
        </div>
      </div>`;
    let uploadedUrl = null;
    $("btnTestExtDither").addEventListener("click", async () => {
      const f = $("extArtFile").files[0];
      if (!f) return alert("Selecione uma arte PNG/JPG.");
      const fdUp = new FormData(); fdUp.append("file", f);
      const up = await fetch("/api/library/upload", { method: "POST", body: fdUp }).then((r) => r.json());
      uploadedUrl = (up.serverless && up.data_url) ? up.data_url : (up.url || up.data_url);

      const fdD = new FormData();
      fdD.append("file", f);
      fdD.append("paleta", state.template.paleta);
      fdD.append("method", $("extArtMethod").value);
      fdD.append("max_w", state.template.width);
      fdD.append("max_h", state.template.height);
      const dp = await fetch("/api/dither-preview", { method: "POST", body: fdD }).then((r) => r.json());
      $("extArtPreview").src = dp.dithered;
      $("extArtOut").style.display = "flex";
    });
    $("btnApplyAsBg").addEventListener("click", () => {
      if (!uploadedUrl) return;
      state.template.bg_mode = "image";
      state.template.bg_image = uploadedUrl;
      state.template.bg_dithering = $("extArtMethod").value;
      pushHistory(); syncAllUI(); scheduleRender(true); closeModal("modeModal");
    });
    $("btnApplyAsBlock").addEventListener("click", () => {
      if (!uploadedUrl) return;
      const blk = defaultBlock("image");
      blk.image_src = uploadedUrl;
      blk.dithering = $("extArtMethod").value;
      state.template.blocks.push(blk);
      state.selectedId = blk.id;
      pushHistory(); syncAllUI(); scheduleRender(true); closeModal("modeModal");
    });
    openModal("modeModal");
  } else if (mode === "json") {
    title.textContent = "Modo 5: Editor Direto de JSON do Template";
    body.innerHTML = `<textarea id="jsonEditorArea" class="code-area">${esc(JSON.stringify(state.template, null, 2))}</textarea>`;
    foot.innerHTML = `
      <button class="btn btn-secondary" data-close-modal="modeModal">Cancelar</button>
      <button class="btn btn-primary" id="btnApplyJson">Aplicar JSON no Canvas</button>`;
    $("btnApplyJson").addEventListener("click", () => {
      try {
        state.template = JSON.parse($("jsonEditorArea").value);
        state.selectedId = null;
        pushHistory(); syncAllUI(); scheduleRender(true); closeModal("modeModal");
      } catch (err) {
        alert("JSON inválido: " + err.message);
      }
    });
    openModal("modeModal");
  }
  foot.querySelectorAll("[data-close-modal]").forEach((b) => b.addEventListener("click", () => closeModal(b.dataset.closeModal)));
}

/* ---------- EVENTS ---------- */
function bindEvents() {
  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });

  document.querySelectorAll("#imgModalTabs .modal-tab").forEach((t) => {
    t.addEventListener("click", () => renderImgModalTab(t.dataset.imgTab));
  });

  $("btnConfirmImage").addEventListener("click", () => {
    if (!state.selectedLibraryUrl) return alert("Selecione ou envie uma imagem primeiro.");
    closeModal("imageModal");
    if (state.imagePickerCallback) state.imagePickerCallback(state.selectedLibraryUrl, state.selectedUploadDither);
    state.selectedUploadDither = null;
  });

  document.querySelectorAll("#modeTabs .mode-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      if (tab.disabled) return;
      document.querySelectorAll("#modeTabs .mode-tab").forEach((x) => x.classList.remove("active"));
      tab.classList.add("active");
      const m = tab.dataset.mode;
      if (m !== "visual") openModeModal(m);
    });
  });

  // Drag & Drop do painel esquerdo direto no Stage
  const stage = $("stage");
  stage.addEventListener("dragover", (e) => e.preventDefault());
  stage.addEventListener("drop", (e) => {
    e.preventDefault();
    const btype = e.dataTransfer.getData("text/block-type");
    if (!btype) return;
    const rect = stage.getBoundingClientRect();
    const cx = (e.clientX - rect.left) / state.zoom;
    const cy = (e.clientY - rect.top) / state.zoom;
    addBlock(btype, cx, cy);
  });

  // Desselecionar ao clicar fora
  $("canvasScroll").addEventListener("mousedown", (e) => {
    if (e.target === $("canvasScroll") || e.target === $("stage") || e.target === $("overlayLayer")) {
      state.selectedId = null;
      syncAllUI();
    }
  });
  $("btnDeselect").addEventListener("click", () => { state.selectedId = null; syncAllUI(); });

  // Toggle minimizar miniatura / ampliar mockup fisico
  const btnExp = $("btnExpandMockup");
  if (btnExp) btnExp.addEventListener("click", openPreviewModal);
  const btnMini = $("btnToggleMinimap");
  if (btnMini) {
    btnMini.addEventListener("click", () => {
      const card = $("minimapCard");
      const collapsed = card.classList.toggle("collapsed");
      $("canvasArea").classList.toggle("minimap-collapsed", collapsed);
      btnMini.textContent = collapsed ? "+" : "−";
    });
  }

  // Popover GondolTone na barra superior
  $("btnTonePopover").addEventListener("click", (e) => {
    e.stopPropagation();
    $("tonePopover").classList.toggle("open");
  });
  document.addEventListener("click", (e) => {
    const pop = $("tonePopover");
    if (pop && !pop.contains(e.target) && e.target !== $("btnTonePopover")) {
      pop.classList.remove("open");
    }
  });

  // Novo template em branco
  $("btnNewBlank").addEventListener("click", newBlankTemplate);

  // Alcas externas para expandir largura/altura do proprio canvas da etiqueta
  document.querySelectorAll("[data-stage-resize]").forEach((hnd) => {
    hnd.addEventListener("mousedown", (e) => {
      e.stopPropagation();
      state.dragInfo = {
        mode: "stage",
        handle: hnd.dataset.stageResize,
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        origW: state.template.width,
        origH: state.template.height,
        origBlocks: JSON.parse(JSON.stringify(state.template.blocks || [])),
        moved: false,
      };
    });
  });

  // Mudar modelo fisico: ajusta exatamente para o tamanho da etiqueta + escala blocos + ajusta zoom
  $("modelSelect").addEventListener("change", (e) => {
    const m = state.catalog.models.find((x) => x.code === e.target.value);
    if (!m) return;
    const oldW = state.template.width || m.width;
    const oldH = state.template.height || m.height;
    const sx = m.width / oldW;
    const sy = m.height / oldH;

    state.template.model_code = m.code;
    state.template.width = m.width;
    state.template.height = m.height;
    state.template.paleta = m.paleta;

    // Redimensiona proporcionalmente os blocos existentes para caberem na nova etiqueta
    if (state.template.blocks?.length && (sx !== 1 || sy !== 1)) {
      const sFont = Math.min(sx, sy);
      state.template.blocks.forEach((b) => {
        b.x = Math.round((b.x || 0) * sx);
        b.y = Math.round((b.y || 0) * sy);
        b.w = Math.max(8, Math.round((b.w || 20) * sx));
        b.h = Math.max(8, Math.round((b.h || 20) * sy));
        if (b.font_size) b.font_size = Math.max(8, Math.round(b.font_size * sFont));
      });
    }

    pushHistory();
    syncAllUI();
    fitZoom();
    scheduleRender(true);
  });

  // Zoom
  $("zoomSelect").addEventListener("change", (e) => { state.zoom = Number(e.target.value); syncAllUI(); });
  $("btnZoomIn").addEventListener("click", () => {
    const snaps = [0.25, 0.35, 0.5, 0.75, 1, 1.5, 2, 3, 4];
    const next = snaps.find((s) => s > state.zoom + 0.01) ?? 4;
    setZoom(next);
  });
  $("btnZoomOut").addEventListener("click", () => {
    const snaps = [0.25, 0.35, 0.5, 0.75, 1, 1.5, 2, 3, 4];
    const prev = [...snaps].reverse().find((s) => s < state.zoom - 0.01) ?? 0.25;
    setZoom(prev);
  });
  $("btnZoomFit").addEventListener("click", fitZoom);

  // Undo / Redo / Rotate / Copy / Paste / Layer / Dup / Del
  $("btnUndo").addEventListener("click", undo);
  $("btnRedo").addEventListener("click", redo);
  $("btnRotateCCW").addEventListener("click", (e) => rotateSelected(e.shiftKey ? -90 : -15));
  $("btnRotateCW").addEventListener("click", (e) => rotateSelected(e.shiftKey ? 90 : 15));
  $("btnCopy").addEventListener("click", copySelectedBlock);
  $("btnPaste").addEventListener("click", pasteBlock);
  $("btnDuplicate").addEventListener("click", () => {
    const blk = selectedBlock();
    if (!blk) return;
    const cp = { ...JSON.parse(JSON.stringify(blk)), id: uid(blk.type), x: blk.x + 10, y: blk.y + 10 };
    state.template.blocks.push(cp);
    state.selectedId = cp.id;
    pushHistory(); syncAllUI(); scheduleRender(true);
  });
  $("btnDelete").addEventListener("click", () => {
    if (!state.selectedId) return;
    state.template.blocks = state.template.blocks.filter((b) => b.id !== state.selectedId);
    state.selectedId = null;
    pushHistory(); syncAllUI(); scheduleRender(true);
  });
  $("btnLayerTop").addEventListener("click", () => moveLayerToEdge("top"));
  $("btnLayerUp").addEventListener("click", () => moveLayer(1));
  $("btnLayerDown").addEventListener("click", () => moveLayer(-1));
  $("btnLayerBottom").addEventListener("click", () => moveLayerToEdge("bottom"));

  // Menu de contexto (botao direito no elemento)
  const ctxMenu = $("blockCtxMenu");
  if (ctxMenu) {
    ctxMenu.querySelectorAll("[data-ctx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.dataset.ctx;
        ctxMenu.classList.remove("open");
        if (act === "top") moveLayerToEdge("top");
        else if (act === "up") moveLayer(1);
        else if (act === "down") moveLayer(-1);
        else if (act === "bottom") moveLayerToEdge("bottom");
        else if (act === "copy") copySelectedBlock();
        else if (act === "paste") pasteBlock();
        else if (act === "dup") $("btnDuplicate").click();
        else if (act === "lock") {
          const b = selectedBlock();
          if (b) { b.locked = !b.locked; syncAllUI(); }
        } else if (act === "del") $("btnDelete").click();
      });
    });
    document.addEventListener("click", () => ctxMenu.classList.remove("open"));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") ctxMenu.classList.remove("open"); });
  }

  // Alinhamento rapido no canvas
  document.querySelectorAll("[data-align]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const blk = selectedBlock();
      if (!blk) return;
      const cw = state.template.width, ch = state.template.height;
      const a = btn.dataset.align;
      if (a === "left") blk.x = 0;
      if (a === "center-h") blk.x = Math.round((cw - blk.w) / 2);
      if (a === "right") blk.x = cw - blk.w;
      if (a === "top") blk.y = 0;
      if (a === "center-v") blk.y = Math.round((ch - blk.h) / 2);
      if (a === "bottom") blk.y = ch - blk.h;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });

  // Coordenadas e rotacao na barra superior
  [["tbX", "x"], ["tbY", "y"], ["tbW", "w"], ["tbH", "h"], ["tbRot", "rotation"]].forEach(([id, prop]) => {
    const el = $(id);
    if (!el) return;
    el.addEventListener("change", () => {
      const blk = selectedBlock();
      if (!blk) return;
      let val = Number(el.value);
      if (prop === "rotation") val = ((val % 360) + 360) % 360;
      blk[prop] = val;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });
  $("btnFontInc").addEventListener("click", () => adjustFont(2));
  $("btnFontDec").addEventListener("click", () => adjustFont(-2));
  document.querySelectorAll("[data-text-align]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const blk = selectedBlock();
      if (!blk) return;
      blk.text_align = btn.dataset.textAlign;
      pushHistory(); syncAllUI(); scheduleRender(true);
    });
  });

  // Edicao nitida HD vs Pixel Real
  $("chkHdEdit").addEventListener("change", (e) => {
    state.hdEdit = e.target.checked;
    scheduleRender(true);
  });

  // Cartazista BR
  $("czSearch")?.addEventListener("input", renderCartazistaPanel);

  // Preview, Save, Export
  $("btnPreviewModal").addEventListener("click", openPreviewModal);
  $("previewScaleSelect").addEventListener("change", refreshPreviewModal);
  $("btnExportPng").addEventListener("click", downloadExportPng);
  $("btnExportHypoink")?.addEventListener("click", () => downloadExportZip("hypoink"));
  $("btnExportZkong")?.addEventListener("click", () => downloadExportZip("zkong"));
  $("btnDownloadFromPreview").addEventListener("click", downloadExportPng);
  $("btnExportJson").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(state.template, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${(state.template.name || "template").replace(/\s+/g, "_").toLowerCase()}.json`;
    a.click();
  });

  $("btnSaveTemplate").addEventListener("click", async () => {
    const name = prompt("Nome do projeto para salvar em templates_studio/:", state.template.name || "meu_template");
    if (!name) return;
    state.template.name = name;
    const res = await fetch("/api/templates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ template: state.template }),
    }).then((r) => r.json());
    $("renderStatus").textContent = `Salvo: ${res.filename}`;
    renderProperties();
  });

  $("btnSavedTemplates").addEventListener("click", async () => {
    const data = await fetch("/api/templates").then((r) => r.json());
    const body = $("savedModalBody");
    if (!data.templates.length) {
      body.innerHTML = `<div class="empty-msg">Nenhum template salvo ainda em templates_studio/.</div>`;
    } else {
      body.innerHTML = `<div style="display:flex;flex-direction:column;gap:6px;">
        ${data.templates.map((t) => `
          <div class="layer-item" style="padding:8px;">
            <span class="l-type">${t.paleta}</span>
            <span class="l-name">${esc(t.name)} (${t.width}×${t.height}) — ${t.blocks_count} blocos${state.currentUser?.role === "admin" && t.created_by ? ` • por ${esc(t.created_by)}` : ""}</span>
            <button class="btn btn-primary" data-load-tpl="${t.filename}">Abrir</button>
            <button class="icon-btn danger" data-del-tpl="${t.filename}">🗑</button>
          </div>`).join("")}
      </div>`;
      body.querySelectorAll("[data-load-tpl]").forEach((b) => {
        b.addEventListener("click", async () => {
          state.template = await fetch(`/api/templates/${encodeURIComponent(b.dataset.loadTpl)}`).then((r) => r.json());
          state.selectedId = null;
          pushHistory(); syncAllUI(); scheduleRender(true); closeModal("savedModal");
        });
      });
      body.querySelectorAll("[data-del-tpl]").forEach((b) => {
        b.addEventListener("click", async () => {
          await fetch(`/api/templates/${encodeURIComponent(b.dataset.delTpl)}`, { method: "DELETE" });
          $("btnSavedTemplates").click();
        });
      });
    }
    openModal("savedModal");
  });

  // Atalhos de teclado
  window.addEventListener("keydown", (e) => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
    if (e.ctrlKey && e.key.toLowerCase() === "z") { e.preventDefault(); undo(); }
    else if (e.ctrlKey && e.key.toLowerCase() === "y") { e.preventDefault(); redo(); }
    else if (e.ctrlKey && e.key.toLowerCase() === "c") { e.preventDefault(); copySelectedBlock(); }
    else if (e.ctrlKey && e.key.toLowerCase() === "v") { e.preventDefault(); pasteBlock(); }
    else if (e.ctrlKey && e.key.toLowerCase() === "d") { e.preventDefault(); $("btnDuplicate").click(); }
    else if (e.key === "Delete" || e.key === "Backspace") { $("btnDelete").click(); }
    else if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) {
      const blk = selectedBlock();
      if (!blk || blk.locked) return;
      e.preventDefault();
      const step = e.shiftKey ? 5 : 1;
      if (e.key === "ArrowLeft") blk.x -= step;
      if (e.key === "ArrowRight") blk.x += step;
      if (e.key === "ArrowUp") blk.y -= step;
      if (e.key === "ArrowDown") blk.y += step;
      syncAllUI(); scheduleRender(false);
    }
  });
}

function setZoom(z) {
  state.zoom = z;
  const opt = [...$("zoomSelect").options].find((o) => Number(o.value) === z);
  if (opt) $("zoomSelect").value = opt.value;
  syncAllUI();
}

function fitZoom() {
  state.stagePan = { x: 0, y: 0 };
  const sw = $("stageWrapper");
  if (sw) sw.style.transform = "translate(0px, 0px)";
  const area = $("canvasScroll");
  const aw = Math.max(400, area.clientWidth - 140);
  const ah = Math.max(300, area.clientHeight - 120);
  const ratio = Math.min(aw / state.template.width, ah / state.template.height);
  const snaps = [0.25, 0.35, 0.5, 0.75, 1, 1.5, 2, 3, 4];
  let best = 0.25;
  for (const s of snaps) {
    if (s <= ratio) best = s;
  }
  setZoom(best);
}

function initWorkspaceDragging() {
  // 1. Arrastar livremente o card flutuante da etiqueta real (#minimapCard)
  const card = $("minimapCard");
  const area = $("canvasArea");
  if (card && area) {
    card.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || e.target.closest("button")) return;
      e.preventDefault();
      const areaRect = area.getBoundingClientRect();
      const cardRect = card.getBoundingClientRect();
      let startX = e.clientX;
      let startY = e.clientY;
      let origLeft = cardRect.left - areaRect.left;
      let origTop = cardRect.top - areaRect.top;
      let moved = false;

      const onMove = (ev) => {
        const dx = ev.clientX - startX;
        const dy = ev.clientY - startY;
        if (!moved && Math.hypot(dx, dy) < 3) return;
        if (!moved) {
          moved = true;
          card.classList.add("is-dragging");
          card.style.bottom = "auto";
          card.style.right = "auto";
        }
        const maxL = Math.max(8, area.clientWidth - card.offsetWidth - 8);
        const maxT = Math.max(8, area.clientHeight - card.offsetHeight - 30);
        const nx = Math.max(8, Math.min(maxL, origLeft + dx));
        const ny = Math.max(8, Math.min(maxT, origTop + dy));
        card.style.left = `${Math.round(nx)}px`;
        card.style.top = `${Math.round(ny)}px`;
      };
      const onUp = () => {
        card.classList.remove("is-dragging");
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  }

  // 2. Arrastar livremente o canvas da etiqueta (#stageWrapper) quando clicar no fundo vazio ou nas reguas
  const wrapper = $("stageWrapper");
  if (wrapper) {
    wrapper.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      // Nao intercepta blocos, alcas de redimensionamento ou rotacao
      if (e.target.closest(".el-box") || e.target.closest(".stage-resize-handle")) return;
      const startX = e.clientX;
      const startY = e.clientY;
      const origX = state.stagePan.x;
      const origY = state.stagePan.y;
      let moved = false;

      const onMove = (ev) => {
        const dx = ev.clientX - startX;
        const dy = ev.clientY - startY;
        if (!moved && Math.hypot(dx, dy) < 4) return;
        if (!moved) {
          moved = true;
          wrapper.classList.add("is-dragging");
        }
        state.stagePan.x = Math.round(origX + dx);
        state.stagePan.y = Math.round(origY + dy);
        wrapper.style.transform = `translate(${state.stagePan.x}px, ${state.stagePan.y}px)`;
      };
      const onUp = () => {
        wrapper.classList.remove("is-dragging");
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  }
}

function rotateSelected(delta) {
  const blk = selectedBlock();
  if (!blk || blk.locked) return;
  blk.rotation = (((Math.round(blk.rotation || 0) + delta) % 360) + 360) % 360;
  pushHistory();
  syncAllUI();
  scheduleRender(true);
}

function copySelectedBlock() {
  const blk = selectedBlock();
  if (!blk) return;
  state.clipboard = JSON.parse(JSON.stringify(blk));
  state.pasteCount = 0;
  $("renderStatus").textContent = `Copiado: ${blk.name || blk.type} (Ctrl+V para colar)`;
}

function pasteBlock() {
  if (!state.clipboard) return;
  state.pasteCount += 1;
  const step = 12 * state.pasteCount;
  const cp = JSON.parse(JSON.stringify(state.clipboard));
  cp.id = uid(cp.type);
  cp.x = Math.min(state.template.width - 10, Math.max(0, (cp.x || 0) + step));
  cp.y = Math.min(state.template.height - 10, Math.max(0, (cp.y || 0) + step));
  state.template.blocks.push(cp);
  state.selectedId = cp.id;
  pushHistory();
  syncAllUI();
  scheduleRender(true);
}

function openBlockCtxMenu(clientX, clientY) {
  const menu = $("blockCtxMenu");
  if (!menu) return;
  menu.classList.add("open");
  const mw = menu.offsetWidth || 230;
  const mh = menu.offsetHeight || 260;
  menu.style.left = `${Math.min(window.innerWidth - mw - 8, clientX)}px`;
  menu.style.top = `${Math.min(window.innerHeight - mh - 8, clientY)}px`;
}

function moveLayerToEdge(edge) {
  const idx = state.template.blocks.findIndex((b) => b.id === state.selectedId);
  if (idx < 0) return;
  const [item] = state.template.blocks.splice(idx, 1);
  if (edge === "top") state.template.blocks.push(item);
  else state.template.blocks.unshift(item);
  pushHistory(); syncAllUI(); scheduleRender(true);
}

function moveLayer(delta) {
  const idx = state.template.blocks.findIndex((b) => b.id === state.selectedId);
  if (idx < 0) return;
  const target = idx + delta;
  if (target < 0 || target >= state.template.blocks.length) return;
  const [item] = state.template.blocks.splice(idx, 1);
  state.template.blocks.splice(target, 0, item);
  pushHistory(); syncAllUI(); scheduleRender(true);
}

function adjustFont(delta) {
  const blk = selectedBlock();
  if (!blk || !blk.font_size) return;
  blk.font_size = Math.max(6, Math.min(180, blk.font_size + delta));
  pushHistory(); syncAllUI(); scheduleRender(true);
}

function colorLabel(hex) {
  return {
    "#000000": "Preto",
    "#FFFFFF": "Branco",
    "#FF0000": "Vermelho",
    "#FFFF00": "Amarelo",
    "#0055FF": "Azul",
    "#00AA44": "Verde",
  }[hex] || hex;
}

function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

const btnLogoutEl = $("btnLogout");
if (btnLogoutEl) {
  btnLogoutEl.addEventListener("click", async () => {
    try {
      localStorage.removeItem("gp_active_template");
      localStorage.removeItem("gp_active_owner");
    } catch (_) {}
    try {
      await fetch("/api/auth/logout", { method: "POST" });
    } catch (_) {}
    window.location.href = "/login";
  });
}

initWorkspaceDragging();
init();
