/* GondolPrice — Login Controller & E-Ink Boot Sequence */
(function () {
  const form = document.getElementById("loginForm");
  const authBox = document.getElementById("authBox");
  const usernameEl = document.getElementById("username");
  const passwordEl = document.getElementById("password");
  const rememberEl = document.getElementById("remember");
  const errorEl = document.getElementById("authError");
  const btnSubmit = document.getElementById("btnSubmit");
  const btnLabel = btnSubmit.querySelector(".btn-label");
  const btnTogglePwd = document.getElementById("btnTogglePwd");

  const eslScreen = document.getElementById("eslScreen");
  const eslLed = document.getElementById("eslLed");
  const syncDot = document.getElementById("syncDot");
  const syncText = document.getElementById("syncText");

  // 1. Fundo Interativo Malha de Pontos (ondulacao + repulsao radial no hover)
  (function initDotMesh() {
    const canvas = document.getElementById("dotMeshCanvas");
    const container = document.getElementById("showcasePanel");
    if (!canvas || !container) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const gap = 22;
    const color = "255,255,255";
    const radius = 140;
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const pointer = { x: -9999, y: -9999 };
    let width = 0;
    let height = 0;
    let rafId = 0;
    let isVisible = true;

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      width = rect.width;
      height = rect.height;
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw(timeMs) {
      ctx.clearRect(0, 0, width, height);
      const t = timeMs / 1000;

      for (let y = gap / 2; y < height; y += gap) {
        for (let x = gap / 2; x < width; x += gap) {
          const wave = Math.sin(0.012 * x + 0.9 * t) * Math.cos(0.014 * y - 0.7 * t);
          let px = x;
          let py = y + 4 * wave;

          const dx = px - pointer.x;
          const dy = py - pointer.y;
          const dist = Math.hypot(dx, dy);
          let boost = 0;

          if (dist < radius) {
            const force = Math.pow(1 - dist / radius, 2);
            px += (dx / (dist || 1)) * force * 18;
            py += (dy / (dist || 1)) * force * 18;
            boost = force;
          }

          const alpha = 0.16 + (wave + 1) * 0.1 + 0.6 * boost;
          ctx.fillStyle = `rgba(${color},${alpha.toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(px, py, 1.1 + 1.6 * boost, 0, 2 * Math.PI);
          ctx.fill();
        }
      }

      if (!prefersReducedMotion && isVisible) {
        rafId = requestAnimationFrame(draw);
      }
    }

    container.addEventListener("pointermove", (e) => {
      const rect = canvas.getBoundingClientRect();
      pointer.x = e.clientX - rect.left;
      pointer.y = e.clientY - rect.top;
      if (prefersReducedMotion) draw(0);
    });

    container.addEventListener("pointerleave", () => {
      pointer.x = -9999;
      pointer.y = -9999;
      if (prefersReducedMotion) draw(0);
    });

    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => {
        resize();
        if (prefersReducedMotion) draw(0);
      });
      ro.observe(canvas);
    } else {
      window.addEventListener("resize", resize);
    }

    if (typeof IntersectionObserver !== "undefined") {
      const io = new IntersectionObserver((entries) => {
        isVisible = entries[0].isIntersecting;
        cancelAnimationFrame(rafId);
        if (isVisible) rafId = requestAnimationFrame(draw);
      });
      io.observe(canvas);
    }

    resize();
    rafId = requestAnimationFrame(draw);
  })();

  // 2. Sequencia de inicializacao (revelacao + refresh E-Ink realista)
  requestAnimationFrame(() => {
    document.body.classList.remove("is-booting");
    document.body.classList.add("is-ready");
  });

  if (eslScreen && eslLed) {
    setTimeout(() => {
      eslLed.classList.add("is-syncing");
      eslScreen.classList.add("is-refreshing");
    }, 320);

    setTimeout(() => {
      eslScreen.classList.add("is-settled");
      eslLed.classList.remove("is-syncing");
      eslLed.classList.add("is-online");
      if (syncDot) syncDot.classList.add("is-online");
      if (syncText) syncText.textContent = "Display E-Paper pronto • Paleta BWRY / Spectra 6";
    }, 980);
  }

  // 2. Telemetria de modelos cadastrados
  fetch("/api/system/status")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      if (!data) return;
      const elModels = document.getElementById("telModels");
      if (elModels) elModels.textContent = `${data.models_count} cadastrados`;
    })
    .catch(() => {});

  // 3. Mostrar / ocultar senha
  btnTogglePwd.addEventListener("click", () => {
    const isPwd = passwordEl.type === "password";
    passwordEl.type = isPwd ? "text" : "password";
    passwordEl.focus();
  });

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.classList.add("is-visible");
    authBox.classList.remove("is-shaking");
    void authBox.offsetWidth;
    authBox.classList.add("is-shaking");
  }

  function clearError() {
    errorEl.textContent = "";
    errorEl.classList.remove("is-visible");
  }

  usernameEl.addEventListener("input", clearError);
  passwordEl.addEventListener("input", clearError);

  // 4. Submit de login
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    const username = usernameEl.value.trim();
    const password = passwordEl.value;
    if (!username || !password) {
      showError("Preencha usuário e senha para continuar.");
      return;
    }

    btnSubmit.disabled = true;
    btnLabel.textContent = "Verificando credenciais...";

    try {
      const resp = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username,
          password,
          remember: !!rememberEl.checked,
        }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        showError(data.detail || "Usuário ou senha inválidos.");
        btnSubmit.disabled = false;
        btnLabel.textContent = "Acessar Estúdio";
        passwordEl.select();
        return;
      }

      btnSubmit.classList.add("is-success");
      btnLabel.textContent = "Autenticado • Abrindo estúdio...";
      document.body.classList.add("is-leaving");
      setTimeout(() => {
        window.location.href = "/";
      }, 280);
    } catch (err) {
      showError("Não foi possível conectar ao servidor GondolPrice.");
      btnSubmit.disabled = false;
      btnLabel.textContent = "Acessar Estúdio";
    }
  });
})();
