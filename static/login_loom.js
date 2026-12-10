/* GondolPrice — Tear de Etiquetas Escuro (WebGL Three.js Loom + Live E-Ink Price Refresh) */
(function () {
  const VERTEX_SHADER = `
attribute float aThread;
attribute float aRim;
uniform float uTime;
uniform float uHalfWidth;
uniform float uZone;
uniform float uStrength;
uniform float uWobble;
uniform float uSeed;
varying vec2  vUv;
varying float vTear;
varying float vRim;
varying float vRandom;
float hash(float n) { return fract(sin(n * 127.1 + 311.7) * 43758.5453); }
void main() {
  vUv = uv;
  vRim = aRim;
  vec4 world = modelMatrix * vec4(position, 1.0);
  float x = world.x;
  float left  = 1.0 - smoothstep(-uHalfWidth, -uHalfWidth + uZone, x);
  float right = smoothstep(uHalfWidth - uZone, uHalfWidth, x);
  float tear  = max(left, right) * uStrength;
  float direction = x < 0.0 ? -1.0 : 1.0;
  float randomA = hash(aThread + uSeed * 57.0);
  float randomB = hash(aThread * 3.7 + uSeed * 91.0);
  vRandom = randomA;
  float t = pow(tear, 1.4);
  float run = t * (55.0 + randomA * 340.0);
  run *= 0.85 + 0.15 * sin(uTime * (1.0 + randomB * 2.0) + randomA * 6.2831);
  world.x += direction * run;
  world.y += (randomA - 0.5) * 145.0 * t * t;
  world.y += sin(world.x * 0.02 + uTime * (1.6 + randomA * 2.2) + randomA * 6.2831) * (4.0 + 11.0 * randomA) * t * uWobble;
  vTear = tear;
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

  const FRAGMENT_SHADER = `
precision highp float;
uniform sampler2D uMap;
uniform vec2  uCardSize;
uniform float uRadius;
uniform float uImageAspect;
uniform vec3  uBleach;
varying vec2  vUv;
varying float vTear;
varying float vRim;
varying float vRandom;
float sdRoundBox(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q.x, max(q.y, 0.0)) > 0.0 ? max(q, 0.0) : vec2(0.0)) + min(max(q.x, q.y), 0.0) - r;
}
void main() {
  float tear = vTear;
  float rim  = abs(vRim);
  float coreWidth = mix(0.82, 0.16 + vRandom * 0.12, smoothstep(0.0, 0.85, tear));
  float threadAlpha = 1.0 - smoothstep(coreWidth - 0.10, coreWidth + 0.06, rim);
  threadAlpha = mix(1.0, threadAlpha, smoothstep(0.03, 0.30, tear));
  vec2 p = (vUv - 0.5) * uCardSize;
  vec2 q = abs(p) - uCardSize * 0.5 + uRadius;
  float dBox = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uRadius;
  float cardAlpha = 1.0 - smoothstep(-1.5, 0.5, dBox);
  float fade  = 1.0 - smoothstep(0.72, 1.0, tear) * 0.72;
  float alpha = cardAlpha * threadAlpha * fade;
  if (alpha < 0.004) discard;
  float cardAspect = uCardSize.x / uCardSize.y;
  vec2 scale = cardAspect > uImageAspect ? vec2(1.0, uImageAspect / cardAspect) : vec2(cardAspect / uImageAspect, 1.0);
  vec4 texel = texture2D(uMap, (vUv - 0.5) * scale + 0.5);
  if (texel.a < 0.01) discard;
  vec3 color = texel.rgb;
  color *= 1.0 - tear * 0.38 * rim * rim;
  color += tear * 0.18 * (1.0 - smoothstep(0.0, 0.45, rim));
  color = mix(color, uBleach, smoothstep(0.55, 1.0, tear) * 0.78);
  gl_FragColor = vec4(color, alpha * texel.a);
}`;

  // 6 modelos reais de etiquetas com tamanhos fisicos, carcacas, paletas e artes diferentes
  const ESL_MODELS_SHOWCASE = [
    {
      code: "ESL-42BWRY",
      brand: "Hypoink 4.2\" • 400×300 • BWRY",
      chassis: "white_tablet",
      hwW: 570,
      hwH: 370,
      style: "oferta_cafe",
      states: [
        { badge: "OFERTA GÔNDOLA", badgeBg: "#C8231A", title: "CAFÉ TORRADO GOURMET 500G", old: "DE R$ 31,90", sub: "R$ 49,80 / KG", intPart: "24", centPart: ",90", sku: "EAN 7894900011" },
        { badge: "PREÇO CLUBE", badgeBg: "#121417", title: "CAFÉ TORRADO GOURMET 500G", old: "NORMAL R$ 24,90", sub: "DESC. EXCLUSIVO", intPart: "21", centPart: ",50", sku: "EAN 7894900011" },
      ],
    },
    {
      code: "ESL-133-6C",
      brand: "Cartaz 13.3\" • Oferta Clássica BR",
      chassis: "white_large",
      hwW: 600,
      hwH: 390,
      style: "cartaz_seta_amarelo",
      states: [
        { header: "OFERTA", title: "CAFÉ TORRADO E MOÍDO 500G", intPart: "19", centPart: ",99", unit: "UND" },
        { header: "DESCONTÃO", title: "ARROZ BRANCO TIPO 1 5KG", intPart: "21", centPart: ",50", unit: "PCT" },
      ],
    },
    {
      code: "ZKC29V",
      brand: "Zkong Valley 2.9\" • 296×128 • BWR",
      chassis: "zkong_dark",
      hwW: 585,
      hwH: 252,
      style: "zkong_adega",
      states: [
        { badge: "ADEGA RESERVA", badgeBg: "#C8231A", title: "VINHO CABERNET CHILENO 750ML", sub: "SAFRA 2023 • SECO", old: "DE R$ 74,90", intPart: "58", centPart: ",90" },
        { badge: "LEVE 2 UNID.", badgeBg: "#111317", title: "VINHO CABERNET CHILENO 750ML", sub: "CADA UNID. SAI POR", old: "VAREJO R$ 58,90", intPart: "49", centPart: ",90" },
      ],
    },
    {
      code: "ESL-37BWRY",
      brand: "Hypoink 3.7\" • 416×240 • Atacarejo",
      chassis: "white_mid",
      hwW: 540,
      hwH: 316,
      style: "atacarejo_duplo",
      states: [
        { title: "AZEITE EXTRA VIRGEM 500ML", atacInt: "32", atacCent: ",90", varInt: "37", varCent: ",90", rule: "A PARTIR DE 3 UN." },
        { title: "AZEITE EXTRA VIRGEM 500ML", atacInt: "29", atacCent: ",80", varInt: "34", varCent: ",90", rule: "CAIXA FECHADA 6 UN." },
      ],
    },
    {
      code: "ESL-73-6C",
      brand: "Spectra 6 Full-Color 7.3\" • 6 Cores",
      chassis: "white_large",
      hwW: 610,
      hwH: 382,
      style: "spectra_horti",
      states: [
        { badge: "ORGÂNICO FRESCO", badgeBg: "#008A3B", pillBlue: "COLHEITA DO DIA", title: "MORANGO SELECIONADO BD 250G", old: "DE R$ 14,90", intPart: "11", centPart: ",50" },
        { badge: "OFERTA VERDE", badgeBg: "#0050D8", pillBlue: "100% NATURAL", title: "MORANGO SELECIONADO BD 250G", old: "DE R$ 11,50", intPart: "9", centPart: ",90" },
      ],
    },
    {
      code: "ESL-21BW",
      brand: "Hypoink Freezer 2.13\" • IP67 -25°C",
      chassis: "freezer_ice",
      hwW: 455,
      hwH: 236,
      style: "freezer_bw",
      states: [
        { badge: "FREEZER -18°C", title: "PICANHA MATURADA KG", sub: "CORTE ESPECIAL A VÁCUO", intPart: "76", centPart: ",90" },
        { badge: "FIM DE SEMANA", title: "PICANHA MATURADA KG", sub: "OFERTA CHURRASCO", intPart: "69", centPart: ",90" },
      ],
    },
    {
      code: "ESL-75BWR",
      brand: "Cartaz 7.5\" • Super Oferta Explosão",
      chassis: "white_large",
      hwW: 580,
      hwH: 365,
      style: "cartaz_explosao_vermelho",
      states: [
        { header: "SUPER OFERTA", title: "AZEITE EXTRA VIRGEM 500ML", intPart: "34", centPart: ",90" },
        { header: "SÓ HOJE", title: "AZEITE EXTRA VIRGEM 500ML", intPart: "29", centPart: ",90" },
      ],
    },
    {
      code: "ESL-58BWRY",
      brand: "Cartaz 5.8\" • Black Friday Pincelado",
      chassis: "white_tablet",
      hwW: 565,
      hwH: 360,
      style: "cartaz_black_friday",
      states: [
        { header: "BLACK FRIDAY", title: "WHISKY ESCOCÊS 12 ANOS 1L", intPart: "89", centPart: ",90", footer: "LIMITE 3 UNIDADES POR CLIENTE" },
        { header: "ESQUENTA BLACK", title: "WHISKY ESCOCÊS 12 ANOS 1L", intPart: "79", centPart: ",90", footer: "OFERTA VÁLIDA ENQUANTO DURAR O ESTOQUE" },
      ],
    },
    {
      code: "ESL-21BWRY",
      brand: "Hypoink Compact 2.13\" • 250×128",
      chassis: "white_compact",
      hwW: 448,
      hwH: 238,
      style: "padaria_compact",
      states: [
        { badge: "PADARIA", title: "PÃO DE QUEIJO MINEIRO 400G", sub: "PACOTE CONGELADO", intPart: "14", centPart: ",99" },
        { badge: "CLUBE VIP", title: "PÃO DE QUEIJO MINEIRO 400G", sub: "PREÇO NO APP", intPart: "12", centPart: ",49" },
      ],
    },
  ];

  function roundRect(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function drawBarcode(ctx, x, y, w, h, color) {
    ctx.fillStyle = color;
    const pattern = [2, 1, 3, 1, 1, 2, 4, 1, 2, 1, 3, 2, 1, 1, 2, 3, 1, 2, 1, 3, 1, 2];
    let cx = x;
    let idx = 0;
    while (cx < x + w - 3) {
      const barW = pattern[idx % pattern.length];
      const gapW = pattern[(idx + 3) % pattern.length];
      if (cx + barW <= x + w) ctx.fillRect(cx, y, barW, h);
      cx += barW + gapW + 1;
      idx++;
    }
  }

  function drawMiniQr(ctx, x, y, sz, color) {
    ctx.fillStyle = color;
    const cell = Math.floor(sz / 7);
    const grid = [
      "1110111",
      "1010101",
      "1110111",
      "0001010",
      "1110101",
      "1010010",
      "1110101",
    ];
    for (let r = 0; r < 7; r++) {
      for (let c = 0; c < 7; c++) {
        if (grid[r][c] === "1") ctx.fillRect(x + c * cell, y + r * cell, cell - 0.5, cell - 0.5);
      }
    }
  }

  function drawScreenArtwork(ctx, model, st, sx, sy, sw, sh) {
    // Fundo papel E-Paper realista
    ctx.fillStyle = model.style === "freezer_bw" ? "#F4F6F8" : "#F6F4EC";
    ctx.fillRect(sx, sy, sw, sh);

    if (model.style === "oferta_cafe") {
      // Topo badge + SKU
      roundRect(ctx, sx + 16, sy + 14, 152, 26, 4);
      ctx.fillStyle = st.badgeBg;
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.badge, sx + 26, sy + 32);

      ctx.fillStyle = "#4B5058";
      ctx.font = "700 12px Consolas, monospace";
      ctx.textAlign = "right";
      ctx.fillText(st.sku, sx + sw - 16, sy + 31);
      ctx.textAlign = "left";

      // Titulo
      ctx.fillStyle = "#121417";
      ctx.font = "800 22px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 16, sy + 72);
      ctx.fillRect(sx + 16, sy + 84, sw - 32, 2);

      // De / Unitario
      ctx.fillStyle = "#555B65";
      ctx.font = "700 15px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.old, sx + 16, sy + 132);
      ctx.fillRect(sx + 15, sy + 126, ctx.measureText(st.old).width + 2, 2);

      roundRect(ctx, sx + 16, sy + 144, 140, 24, 3);
      ctx.fillStyle = "#EAB308";
      ctx.fill();
      ctx.fillStyle = "#121417";
      ctx.font = "800 12px Consolas, monospace";
      ctx.fillText(st.sub, sx + 24, sy + 160);

      // Preco grande direita
      roundRect(ctx, sx + sw - 196, sy + 106, 34, 24, 4);
      ctx.fillStyle = "#C8231A";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 14px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("R$", sx + sw - 188, sy + 123);

      ctx.fillStyle = "#111317";
      ctx.font = "900 76px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.intPart, sx + sw - 156, sy + 168);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 32px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.centPart, sx + sw - 154 + iw, sy + 130);

      // Rodape barcode
      ctx.strokeStyle = "#BDB8AC";
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(sx + 16, sy + sh - 46);
      ctx.lineTo(sx + sw - 16, sy + sh - 46);
      ctx.stroke();
      ctx.setLineDash([]);
      drawBarcode(ctx, sx + 16, sy + sh - 35, 165, 22, "#121417");
      ctx.fillStyle = "#4B5058";
      ctx.font = "700 12px Consolas, monospace";
      ctx.textAlign = "right";
      ctx.fillText("ESL-42BWRY • 400×300", sx + sw - 16, sy + sh - 19);
      ctx.textAlign = "left";

    } else if (model.style === "zkong_adega") {
      // Faixa lateral esquerda vermelha + topo escuro
      ctx.fillStyle = st.badgeBg;
      ctx.fillRect(sx, sy, sw, 34);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.badge, sx + 14, sy + 22);
      ctx.textAlign = "right";
      ctx.font = "700 12px Consolas, monospace";
      ctx.fillText("ZKC29V • ADEGA", sx + sw - 14, sy + 22);
      ctx.textAlign = "left";

      ctx.fillStyle = "#111317";
      ctx.font = "800 18px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 14, sy + 62);
      ctx.fillStyle = "#525864";
      ctx.font = "700 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.sub, sx + 14, sy + 84);
      ctx.fillStyle = "#C8231A";
      ctx.font = "700 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.old, sx + 14, sy + 112);

      // QR Code + Preco
      drawMiniQr(ctx, sx + 14, sy + sh - 54, 42, "#111317");
      ctx.fillStyle = "#C8231A";
      ctx.font = "900 16px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("R$", sx + sw - 178, sy + 104);
      ctx.fillStyle = "#111317";
      ctx.font = "900 66px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.intPart, sx + sw - 152, sy + 146);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 28px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.centPart, sx + sw - 150 + iw, sy + 112);

    } else if (model.style === "atacarejo_duplo") {
      ctx.fillStyle = "#111317";
      ctx.font = "800 18px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 14, sy + 30);

      const boxY = sy + 44;
      const boxW = (sw - 38) / 2;
      const boxH = sh - 92;

      // Caixa Atacado (Vermelha)
      roundRect(ctx, sx + 14, boxY, boxW, boxH, 7);
      ctx.strokeStyle = "#C8231A";
      ctx.lineWidth = 2.5;
      ctx.stroke();
      roundRect(ctx, sx + 14, boxY, boxW, 30, 6);
      ctx.fillStyle = "#C8231A";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("ATACADO", sx + 14 + boxW / 2, boxY + 20);

      ctx.fillStyle = "#C8231A";
      ctx.font = "900 50px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.atacInt + st.atacCent, sx + 14 + boxW / 2, boxY + 86);
      ctx.fillStyle = "#111317";
      ctx.font = "700 11px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.rule, sx + 14 + boxW / 2, boxY + boxH - 10);

      // Caixa Varejo (Preta)
      const vx = sx + 24 + boxW;
      roundRect(ctx, vx, boxY, boxW, boxH, 7);
      ctx.strokeStyle = "#111317";
      ctx.lineWidth = 2.5;
      ctx.stroke();
      roundRect(ctx, vx, boxY, boxW, 30, 6);
      ctx.fillStyle = "#111317";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("VAREJO", vx + boxW / 2, boxY + 20);

      ctx.fillStyle = "#111317";
      ctx.font = "900 50px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.varInt + st.varCent, vx + boxW / 2, boxY + 86);
      ctx.font = "700 11px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("PREÇO UNITÁRIO", vx + boxW / 2, boxY + boxH - 10);
      ctx.textAlign = "left";

      drawBarcode(ctx, sx + 14, sy + sh - 34, 170, 20, "#111317");
      ctx.fillStyle = "#4B5058";
      ctx.font = "700 12px Consolas, monospace";
      ctx.textAlign = "right";
      ctx.fillText("ESL-37BWRY • 416×240", sx + sw - 14, sy + sh - 18);
      ctx.textAlign = "left";

    } else if (model.style === "spectra_horti") {
      // Faixa superior Verde Spectra 6!
      ctx.fillStyle = st.badgeBg;
      ctx.fillRect(sx, sy, sw, 54);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 15px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.badge, sx + 18, sy + 33);

      roundRect(ctx, sx + sw - 162, sy + 13, 144, 28, 14);
      ctx.fillStyle = "#EAB308";
      ctx.fill();
      ctx.fillStyle = "#111317";
      ctx.font = "800 12px 'Segoe UI', Arial, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(st.pillBlue, sx + sw - 90, sy + 31);
      ctx.textAlign = "left";

      ctx.fillStyle = "#111317";
      ctx.font = "800 22px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 18, sy + 92);

      // Selo circular verde/azul Spectra 6
      ctx.beginPath();
      ctx.arc(sx + 66, sy + 168, 42, 0, Math.PI * 2);
      ctx.fillStyle = "#008A3B";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("SPECTRA", sx + 66, sy + 165);
      ctx.fillText("6 CORES", sx + 66, sy + 182);
      ctx.textAlign = "left";

      ctx.fillStyle = "#64748B";
      ctx.font = "700 16px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.old, sx + 132, sy + 148);

      roundRect(ctx, sx + sw - 210, sy + 122, 36, 26, 4);
      ctx.fillStyle = "#C8231A";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 14px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("R$", sx + sw - 201, sy + 140);

      ctx.fillStyle = "#111317";
      ctx.font = "900 80px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.intPart, sx + sw - 166, sy + 190);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 34px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.centPart, sx + sw - 164 + iw, sy + 148);

      drawBarcode(ctx, sx + 18, sy + sh - 38, 190, 22, "#111317");
      ctx.fillStyle = "#0050D8";
      ctx.font = "800 12px Consolas, monospace";
      ctx.textAlign = "right";
      ctx.fillText("ESL-73-6C • 800×480 6C", sx + sw - 18, sy + sh - 21);
      ctx.textAlign = "left";

    } else if (model.style === "freezer_bw") {
      // Puro 1-bit Preto & Branco alto contraste
      ctx.fillStyle = "#111317";
      ctx.fillRect(sx, sy, sw, 32);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 12px Consolas, monospace";
      ctx.fillText("❄ " + st.badge, sx + 12, sy + 21);

      ctx.fillStyle = "#111317";
      ctx.font = "900 18px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 12, sy + 58);
      ctx.font = "700 12px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.sub, sx + 12, sy + 77);

      drawBarcode(ctx, sx + 12, sy + sh - 36, 130, 22, "#111317");

      ctx.font = "900 15px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("R$", sx + sw - 156, sy + 98);
      ctx.font = "900 56px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.intPart, sx + sw - 132, sy + 136);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 24px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.centPart, sx + sw - 130 + iw, sy + 105);

    } else if (model.style === "padaria_compact") {
      // Padaria compacta 2.13" BWRY
      ctx.fillStyle = "#EAB308";
      ctx.fillRect(sx, sy, sw, 36);
      roundRect(ctx, sx + sw - 96, sy + 6, 84, 24, 12);
      ctx.fillStyle = "#C8231A";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 11px 'Segoe UI', Arial, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(st.badge, sx + sw - 54, sy + 22);
      ctx.textAlign = "left";

      ctx.fillStyle = "#111317";
      ctx.font = "900 14px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("OFERTA DO DIA", sx + 12, sy + 23);

      ctx.font = "800 16px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + 12, sy + 60);
      ctx.fillStyle = "#525864";
      ctx.font = "700 12px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.sub, sx + 12, sy + 80);

      drawBarcode(ctx, sx + 12, sy + sh - 34, 124, 20, "#111317");

      roundRect(ctx, sx + sw - 158, sy + 88, 28, 20, 3);
      ctx.fillStyle = "#C8231A";
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 12px 'Segoe UI', Arial, sans-serif";
      ctx.fillText("R$", sx + sw - 152, sy + 103);

      ctx.fillStyle = "#111317";
      ctx.font = "900 54px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.intPart, sx + sw - 126, sy + 136);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 24px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.centPart, sx + sw - 124 + iw, sy + 106);
    } else if (model.style === "cartaz_seta_amarelo") {
      // Cartaz Oferta Classica: fundo amarelo + borda dupla vermelha + topo seta vermelha
      ctx.fillStyle = "#FACC15";
      ctx.fillRect(sx, sy, sw, sh);
      ctx.strokeStyle = "#DC2626";
      ctx.lineWidth = 4;
      roundRect(ctx, sx + 8, sy + 8, sw - 16, sh - 16, 10);
      ctx.stroke();

      // Seta vermelha OFERTA
      ctx.fillStyle = "#DC2626";
      ctx.beginPath();
      ctx.moveTo(sx + 36, sy + 8);
      ctx.lineTo(sx + sw - 36, sy + 8);
      ctx.lineTo(sx + sw - 36, sy + 68);
      ctx.lineTo(sx + sw / 2, sy + 102);
      ctx.lineTo(sx + 36, sy + 68);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 40px Impact, 'Arial Black', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(st.header, sx + sw / 2, sy + 60);

      ctx.fillStyle = "#111317";
      ctx.font = "900 22px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + sw / 2, sy + 138);

      // Preco vermelho inclinado com sombra preta
      ctx.save();
      ctx.translate(sx + sw / 2 - 14, sy + 236);
      ctx.transform(1, 0, -0.16, 1, 0, 0);
      ctx.font = "900 84px Impact, 'Arial Black', sans-serif";
      ctx.textAlign = "center";
      ctx.fillStyle = "#111317";
      ctx.fillText(st.intPart, 4, 4);
      ctx.fillStyle = "#DC2626";
      ctx.fillText(st.intPart, 0, 0);
      const iw = ctx.measureText(st.intPart).width;
      ctx.font = "900 40px Impact, 'Arial Black', sans-serif";
      ctx.textAlign = "left";
      ctx.fillStyle = "#111317";
      ctx.fillText(st.centPart, iw / 2 + 6, -34);
      ctx.fillStyle = "#DC2626";
      ctx.fillText(st.centPart, iw / 2 + 3, -37);
      ctx.restore();

      ctx.textAlign = "right";
      ctx.fillStyle = "#111317";
      ctx.font = "900 18px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.unit, sx + sw - 26, sy + 244);
      ctx.textAlign = "left";
      drawBarcode(ctx, sx + sw / 2 - 90, sy + sh - 34, 180, 20, "#111317");
    } else if (model.style === "cartaz_explosao_vermelho") {
      // Super Oferta Explosao: fundo vermelho + estrela branca central
      ctx.fillStyle = "#DC2626";
      ctx.fillRect(sx, sy, sw, sh);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 34px Impact, 'Arial Black', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(st.header, sx + sw / 2, sy + 44);
      ctx.fillStyle = "#111317";
      ctx.fillRect(sx + 80, sy + 54, sw - 160, 4);

      // Estrela 20 pontas branca com borda preta
      const cx = sx + sw / 2;
      const cy = sy + 148;
      ctx.beginPath();
      const spikes = 20;
      for (let i = 0; i < spikes * 2; i++) {
        const ang = (i * Math.PI) / spikes;
        const rx = i % 2 === 0 ? 190 : 148;
        const ry = i % 2 === 0 ? 84 : 62;
        const px = cx + Math.cos(ang) * rx;
        const py = cy + Math.sin(ang) * ry;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fillStyle = "#FFFFFF";
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#111317";
      ctx.stroke();

      ctx.fillStyle = "#111317";
      ctx.font = "900 68px Impact, 'Arial Black', sans-serif";
      ctx.fillText("R$ " + st.intPart + st.centPart, cx, cy + 24);

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 17px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, cx, sy + sh - 22);
      ctx.textAlign = "left";
    } else if (model.style === "cartaz_black_friday") {
      // Black Friday Pincelado: topo preto rasgado + corpo amarelo
      ctx.fillStyle = "#FACC15";
      ctx.fillRect(sx, sy, sw, sh);

      ctx.fillStyle = "#111317";
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + sw, sy);
      for (let i = 30; i >= 0; i--) {
        const px = sx + (sw * i) / 30;
        const py = sy + 88 - Math.abs(Math.sin(i * 1.85) * 14 + Math.cos(i * 4.1) * 8);
        ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = "#FACC15";
      ctx.lineWidth = 3;
      ctx.strokeRect(sx + 74, sy + 12, sw - 148, 48);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 32px Impact, 'Arial Black', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(st.header, sx + sw / 2, sy + 48);

      ctx.fillStyle = "#111317";
      ctx.font = "900 20px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.title, sx + sw / 2, sy + 128);

      ctx.font = "900 76px Impact, 'Arial Black', sans-serif";
      ctx.fillText("R$ " + st.intPart + st.centPart, sx + sw / 2, sy + 218);

      ctx.fillStyle = "#111317";
      ctx.fillRect(sx, sy + sh - 34, sw, 34);
      ctx.fillStyle = "#FACC15";
      ctx.font = "800 13px 'Segoe UI', Arial, sans-serif";
      ctx.fillText(st.footer, sx + sw / 2, sy + sh - 12);
      ctx.textAlign = "left";
    }
  }

  /**
   * Renderiza a placa completa (720x480) com o modelo fisico em sua proporcao real + efeito E-Ink
   * refreshPhase: 0 = estavel, 0.01..0.99 = animacao de atualizacao E-Ink em andamento
   */
  function renderEslPlate(canvas, model, stateIdx, refreshPhase) {
    const W = canvas.width;
    const H = canvas.height;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, W, H);

    // Card vitrine escuro sutil (permite ver o desfiamento das 26 fitas com contraste elegante)
    const pad = 10;
    roundRect(ctx, pad, pad, W - pad * 2, H - pad * 2, 22);
    const bgGrad = ctx.createLinearGradient(0, 0, 0, H);
    bgGrad.addColorStop(0, "rgba(25, 29, 36, 0.92)");
    bgGrad.addColorStop(1, "rgba(15, 18, 23, 0.95)");
    ctx.fillStyle = bgGrad;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = refreshPhase > 0 ? "rgba(234, 179, 8, 0.45)" : "rgba(255, 255, 255, 0.09)";
    ctx.stroke();

    // Posiciona a carcaca fisica respeitando o tamanho real de cada modelo!
    const hwW = model.hwW;
    const hwH = model.hwH;
    const hx = Math.round((W - hwW) / 2);
    const hy = Math.round((H - 42 - hwH) / 2) + 6;

    // Sombra realista da etiqueta fisica
    ctx.save();
    ctx.shadowColor = "rgba(0, 0, 0, 0.62)";
    ctx.shadowBlur = 26;
    ctx.shadowOffsetY = 12;

    roundRect(ctx, hx, hy, hwW, hwH, 18);
    const bodyGrad = ctx.createLinearGradient(hx, hy, hx + hwW * 0.3, hy + hwH);
    if (model.chassis === "zkong_dark") {
      bodyGrad.addColorStop(0, "#343942");
      bodyGrad.addColorStop(1, "#1C1F26");
    } else if (model.chassis === "freezer_ice") {
      bodyGrad.addColorStop(0, "#E3ECF4");
      bodyGrad.addColorStop(1, "#C5D4E2");
    } else {
      bodyGrad.addColorStop(0, "#F4F2EB");
      bodyGrad.addColorStop(1, "#DFDBD0");
    }
    ctx.fillStyle = bodyGrad;
    ctx.fill();
    ctx.restore();

    // Borda chanfrada da carcaca
    roundRect(ctx, hx, hy, hwW, hwH, 18);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = model.chassis === "zkong_dark" ? "#4B5260" : "#CFCABD";
    ctx.stroke();

    // LED fisico de sincronizacao (ambar durante refresh E-Ink, verde quando online)
    const ledX = hx + 18;
    const ledY = hy + 28;
    ctx.beginPath();
    ctx.arc(ledX, ledY, 5.5, 0, Math.PI * 2);
    if (refreshPhase > 0 && refreshPhase < 0.92) {
      ctx.fillStyle = "#F59E0B";
      ctx.shadowColor = "#F59E0B";
      ctx.shadowBlur = 12;
    } else {
      ctx.fillStyle = "#22C55E";
      ctx.shadowColor = "#22C55E";
      ctx.shadowBlur = 8;
    }
    ctx.fill();
    ctx.shadowBlur = 0;

    // Janela interna da tela E-Paper
    const bezelL = 34;
    const bezelR = 18;
    const bezelTB = 16;
    const sx = hx + bezelL;
    const sy = hy + bezelTB;
    const sw = hwW - bezelL - bezelR;
    const sh = hwH - bezelTB * 2;

    ctx.save();
    roundRect(ctx, sx, sy, sw, sh, 6);
    ctx.clip();

    // Se estiver no meio da varredura E-Ink, mistura estado anterior (abaixo da linha) e novo estado (acima da linha)!
    const nextSt = model.states[stateIdx % model.states.length];
    const prevSt = model.states[(stateIdx + model.states.length - 1) % model.states.length];

    if (refreshPhase <= 0) {
      drawScreenArtwork(ctx, model, nextSt, sx, sy, sw, sh);
    } else if (refreshPhase < 0.22) {
      // Pulso inicial de inversao E-Ink
      drawScreenArtwork(ctx, model, prevSt, sx, sy, sw, sh);
      ctx.fillStyle = refreshPhase < 0.11 ? "rgba(18, 20, 23, 0.72)" : "rgba(246, 244, 236, 0.65)";
      ctx.fillRect(sx, sy, sw, sh);
    } else {
      // Varredura progressiva vertical revelando o novo preco!
      const sweepProg = Math.min(1, (refreshPhase - 0.22) / 0.68);
      const splitY = sy + Math.round(sh * sweepProg);

      // Parte superior: NOVO PRECO ja atualizado
      ctx.save();
      ctx.beginPath();
      ctx.rect(sx, sy, sw, splitY - sy);
      ctx.clip();
      drawScreenArtwork(ctx, model, nextSt, sx, sy, sw, sh);
      ctx.restore();

      // Parte inferior: PRECO ANTERIOR sendo varrido
      ctx.save();
      ctx.beginPath();
      ctx.rect(sx, splitY, sw, sy + sh - splitY);
      ctx.clip();
      drawScreenArtwork(ctx, model, prevSt, sx, sy, sw, sh);
      ctx.restore();

      // Barra de polarizacao E-Ink na fronteira
      const bandGrad = ctx.createLinearGradient(0, splitY - 12, 0, splitY + 12);
      bandGrad.addColorStop(0, "rgba(18, 20, 23, 0)");
      bandGrad.addColorStop(0.45, "rgba(18, 20, 23, 0.55)");
      bandGrad.addColorStop(0.55, "rgba(255, 255, 255, 0.8)");
      bandGrad.addColorStop(1, "rgba(18, 20, 23, 0)");
      ctx.fillStyle = bandGrad;
      ctx.fillRect(sx, splitY - 12, sw, 24);
    }
    ctx.restore();

    // Moldura escura do visor
    roundRect(ctx, sx, sy, sw, sh, 6);
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#23272F";
    ctx.stroke();

    // Rodape tecnico do card vitrine
    ctx.fillStyle = "#9CA3AF";
    ctx.font = "600 13px 'Cascadia Mono', Consolas, monospace";
    ctx.fillText(model.brand, 28, H - 22);

    ctx.textAlign = "right";
    if (refreshPhase > 0) {
      ctx.fillStyle = "#F59E0B";
      ctx.fillText("● ATUALIZANDO PREÇO RF 2.4GHz...", W - 28, H - 22);
    } else {
      ctx.fillStyle = "#22C55E";
      ctx.fillText("● E-INK 1:1 SINCRONIZADO", W - 28, H - 22);
    }
    ctx.textAlign = "left";
  }

  function createLoomGeometry(width, height, threads) {
    const cols = 21;
    const vertsPerThread = 2 * cols;
    const totalVerts = threads * vertsPerThread;
    const positions = new Float32Array(3 * totalVerts);
    const uvs = new Float32Array(2 * totalVerts);
    const rims = new Float32Array(totalVerts);
    const threadIds = new Float32Array(totalVerts);
    const indices = [];

    let ptr = 0;
    for (let t = 0; t < threads; t++) {
      for (let r = 0; r < 2; r++) {
        const v = (t + r) / threads;
        for (let i = 0; i < cols; i++) {
          const u = i / 20;
          positions[3 * ptr] = (u - 0.5) * width;
          positions[3 * ptr + 1] = (v - 0.5) * height;
          uvs[2 * ptr] = u;
          uvs[2 * ptr + 1] = v;
          rims[ptr] = r === 0 ? -1 : 1;
          threadIds[ptr] = t;
          ptr++;
        }
      }
      const base = t * vertsPerThread;
      for (let i = 0; i < 20; i++) {
        const a = base + i;
        const b = base + i + 1;
        const c = base + cols + i;
        const d = base + cols + i + 1;
        indices.push(a, b, c, b, d, c);
      }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
    geo.setAttribute("aRim", new THREE.BufferAttribute(rims, 1));
    geo.setAttribute("aThread", new THREE.BufferAttribute(threadIds, 1));
    geo.setIndex(indices);
    return geo;
  }

  const clamp01 = (v) => Math.min(1, Math.max(0, v));

  function initEslLoom() {
    const container = document.getElementById("eslLoomContainer");
    const syncText = document.getElementById("syncText");
    const syncDot = document.getElementById("syncDot");
    if (!container || typeof THREE === "undefined") return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (e) {
      return;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x000000, 0);
    renderer.domElement.style.cssText = "display:block;width:100%;height:100%;";
    container.prepend(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -100, 100);

    const fitas = 26;
    const proporcao = 1.46; // Paisagem ideal para etiquetas ESL
    const ocupacao = 0.78;
    const velocidade = 68; // Velocidade elegante para apreciar cada etiqueta e o refresh de preco

    const sharedUniforms = {
      uTime: { value: 0 },
      uHalfWidth: { value: 1 },
      uZone: { value: 1 },
      uStrength: { value: 0 },
      uWobble: { value: reducedMotion ? 0 : 1 },
      uCardSize: { value: new THREE.Vector2(1, 1) },
      uRadius: { value: 20 },
      uBleach: { value: new THREE.Color("#090a0d") },
    };

    // Cria as 6 placas dinamicas em Canvas 2D
    const plates = ESL_MODELS_SHOWCASE.map((model, idx) => {
      const c = document.createElement("canvas");
      c.width = 720;
      c.height = 486;
      renderEslPlate(c, model, 0, 0);

      const tex = new THREE.CanvasTexture(c);
      tex.minFilter = THREE.LinearFilter;
      tex.magFilter = THREE.LinearFilter;
      tex.generateMipmaps = false;
      tex.needsUpdate = true;

      const mat = new THREE.ShaderMaterial({
        vertexShader: VERTEX_SHADER,
        fragmentShader: FRAGMENT_SHADER,
        transparent: true,
        depthTest: false,
        depthWrite: false,
        uniforms: {
          uMap: { value: tex },
          uSeed: { value: (idx + 1) * 0.731 },
          uImageAspect: { value: c.width / c.height },
          uTime: sharedUniforms.uTime,
          uHalfWidth: sharedUniforms.uHalfWidth,
          uZone: sharedUniforms.uZone,
          uStrength: sharedUniforms.uStrength,
          uWobble: sharedUniforms.uWobble,
          uCardSize: sharedUniforms.uCardSize,
          uRadius: sharedUniforms.uRadius,
          uBleach: sharedUniforms.uBleach,
        },
      });

      return { model, canvas: c, tex, mat, stateIdx: 0 };
    });

    const cards = [];
    let geometry = null;
    let totalTrackWidth = 0;

    function rebuildLayout() {
      const width = Math.max(1, container.clientWidth);
      const height = Math.max(1, container.clientHeight);
      renderer.setSize(width, height);
      camera.left = -width / 2;
      camera.right = width / 2;
      camera.top = height / 2;
      camera.bottom = -height / 2;
      camera.updateProjectionMatrix();

      const cardHeight = Math.min(310, height * ocupacao);
      const cardWidth = cardHeight * proporcao;
      const step = cardWidth + Math.max(26, 0.09 * cardWidth);

      sharedUniforms.uHalfWidth.value = width / 2;
      sharedUniforms.uZone.value = Math.min(0.19 * width, 185);
      sharedUniforms.uCardSize.value.set(cardWidth, cardHeight);

      cards.forEach((c) => scene.remove(c.mesh));
      cards.length = 0;
      if (geometry) geometry.dispose();
      geometry = createLoomGeometry(cardWidth, cardHeight, fitas);

      const clones = Math.max(ESL_MODELS_SHOWCASE.length, Math.ceil((width + 3 * step) / step));
      totalTrackWidth = clones * step;
      for (let i = 0; i < clones; i++) {
        const plateIdx = i % plates.length;
        const mesh = new THREE.Mesh(geometry, plates[plateIdx].mat);
        mesh.frustumCulled = false;
        scene.add(mesh);
        cards.push({ mesh, baseX: i * step, plateIdx });
      }
    }

    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(rebuildLayout).observe(container);
    } else {
      window.addEventListener("resize", rebuildLayout);
    }
    rebuildLayout();

    // Interacao Drag & Throw (igual ao componente Tear de Imagens Escuro)
    const targetSpeed = reducedMotion ? 0 : velocidade;
    let offset = 0;
    let currentSpeed = 0;
    let isDragging = false;
    let hasInteracted = false;
    let lastX = 0;
    let lastTime = 0;
    let smoothedVel = 0;
    let throwSpeed = 0;
    let releaseTime = 0;
    const startTime = performance.now();

    container.addEventListener("pointerdown", (e) => {
      isDragging = true;
      hasInteracted = true;
      lastX = e.clientX;
      lastTime = performance.now();
      smoothedVel = 0;
      try { container.setPointerCapture(e.pointerId); } catch (_) {}
    });

    container.addEventListener("pointermove", (e) => {
      if (!isDragging) return;
      const now = performance.now();
      const dx = e.clientX - lastX;
      const dt = Math.max(1, now - lastTime) / 1000;
      offset -= dx;
      smoothedVel += (-dx / dt - smoothedVel) * 0.35;
      lastX = e.clientX;
      lastTime = now;
    });

    const endDrag = () => {
      if (!isDragging) return;
      isDragging = false;
      throwSpeed = Math.max(-3200, Math.min(3200, smoothedVel));
      releaseTime = performance.now();
    };
    container.addEventListener("pointerup", endDrag);
    container.addEventListener("pointercancel", endDrag);

    // Agendador de atualizacao de preco E-Ink ao vivo na etiqueta central!
    let activeRefresh = null; // { plateIdx, startMs, durationMs }
    let nextRefreshAt = startTime + 1100;

    function triggerCenterCardRefresh(nowMs) {
      if (!cards.length) return;
      let bestCard = cards[0];
      let bestDist = Infinity;
      for (const c of cards) {
        const d = Math.abs(c.mesh.position.x);
        if (d < bestDist) {
          bestDist = d;
          bestCard = c;
        }
      }
      const p = plates[bestCard.plateIdx];
      p.stateIdx = (p.stateIdx + 1) % p.model.states.length;
      activeRefresh = { plateIdx: bestCard.plateIdx, startMs: nowMs, durationMs: 880 };

      if (syncDot) syncDot.classList.remove("is-online");
      if (syncText) {
        syncText.textContent = `Atualizando preço via RF • ${p.model.code}...`;
      }
    }

    let prevFrame = performance.now();
    renderer.setAnimationLoop(() => {
      const now = performance.now();
      const dt = Math.min(0.05, (now - prevFrame) / 1000);
      prevFrame = now;
      const elapsed = (now - startTime) / 1000;

      const p = clamp01((elapsed - 0.15) / 1.6);
      sharedUniforms.uStrength.value = p < 0.5 ? 4 * Math.pow(p, 3) : 1 - Math.pow(-2 * p + 2, 3) / 2;

      if (hasInteracted) {
        if (!isDragging) {
          const k = clamp01((now - releaseTime) / 2200);
          currentSpeed = throwSpeed + (targetSpeed - throwSpeed) * (1 - Math.pow(1 - k, 3));
        }
      } else {
        const k = clamp01((elapsed - 0.25) / 2.1);
        currentSpeed = targetSpeed * (1 - Math.pow(1 - k, 2));
      }

      if (!isDragging) offset += currentSpeed * dt;
      sharedUniforms.uTime.value = elapsed;

      const halfTrack = totalTrackWidth / 2;
      for (const card of cards) {
        card.mesh.position.x =
          (((card.baseX - offset) % totalTrackWidth) + totalTrackWidth) % totalTrackWidth -
          halfTrack;
      }

      // Atualiza animacao E-Ink ao vivo
      if (!activeRefresh && now >= nextRefreshAt) {
        triggerCenterCardRefresh(now);
      }
      if (activeRefresh) {
        const plate = plates[activeRefresh.plateIdx];
        const prog = (now - activeRefresh.startMs) / activeRefresh.durationMs;
        if (prog >= 1) {
          renderEslPlate(plate.canvas, plate.model, plate.stateIdx, 0);
          plate.tex.needsUpdate = true;
          if (syncDot) syncDot.classList.add("is-online");
          if (syncText) {
            const st = plate.model.states[plate.stateIdx];
            const priceLabel = st.intPart ? `R$ ${st.intPart}${st.centPart}` : `R$ ${st.atacInt}${st.atacCent}`;
            syncText.textContent = `${plate.model.code} sincronizada → ${priceLabel} • Arraste o carrossel`;
          }
          activeRefresh = null;
          nextRefreshAt = now + 2600;
        } else {
          renderEslPlate(plate.canvas, plate.model, plate.stateIdx, prog);
          plate.tex.needsUpdate = true;
        }
      }

      renderer.render(scene, camera);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initEslLoom);
  } else {
    initEslLoom();
  }
})();
