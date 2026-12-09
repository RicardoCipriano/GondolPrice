/* GondolPrice — Login & Register Controller + Dot Mesh Background */
(function () {
  const form = document.getElementById("loginForm");
  const authBox = document.getElementById("authBox");
  const authEyebrow = document.getElementById("authEyebrow");
  const authTitle = document.getElementById("authTitle");
  const authSubtitle = document.getElementById("authSubtitle");

  const registerNameGroup = document.getElementById("registerNameGroup");
  const registerConfirmGroup = document.getElementById("registerConfirmGroup");
  const displayNameEl = document.getElementById("displayName");
  const usernameEl = document.getElementById("username");
  const passwordEl = document.getElementById("password");
  const passwordConfirmEl = document.getElementById("passwordConfirm");
  const rememberEl = document.getElementById("remember");
  const errorEl = document.getElementById("authError");

  const btnSubmit = document.getElementById("btnSubmit");
  const btnLabel = btnSubmit.querySelector(".btn-label");
  const btnTogglePwd = document.getElementById("btnTogglePwd");
  const btnToggleMode = document.getElementById("btnToggleMode");
  const togglePrimaryText = document.getElementById("togglePrimaryText");
  const toggleHoverText = document.getElementById("toggleHoverText");

  let authMode = "login"; // "login" | "register"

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

  // 2. Revelacao inicial
  requestAnimationFrame(() => {
    document.body.classList.remove("is-booting");
    document.body.classList.add("is-ready");
  });

  // 3. Telemetria de modelos cadastrados
  fetch("/api/system/status")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      if (!data) return;
      const elModels = document.getElementById("telModels");
      if (elModels) elModels.textContent = `${data.models_count} cadastrados`;
    })
    .catch(() => {});

  // 4. Mostrar / ocultar senha
  btnTogglePwd.addEventListener("click", () => {
    const isPwd = passwordEl.type === "password";
    passwordEl.type = isPwd ? "text" : "password";
    if (passwordConfirmEl) passwordConfirmEl.type = isPwd ? "text" : "password";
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

  // 5. Alternancia entre Login e Criar Conta
  function setMode(mode) {
    authMode = mode;
    clearError();
    if (mode === "register") {
      authEyebrow.textContent = "NOVO CADASTRO";
      authTitle.textContent = "Criar conta de acesso";
      authSubtitle.textContent = "Cadastre seu usuário para criar e gerenciar templates no GondolPrice.";
      registerNameGroup.classList.remove("is-hidden");
      registerConfirmGroup.classList.remove("is-hidden");
      usernameEl.placeholder = "Escolha um usuário ou e-mail";
      passwordEl.placeholder = "Crie uma senha (mín. 6 caracteres)";
      passwordEl.autocomplete = "new-password";
      btnLabel.textContent = "Criar Conta e Entrar";
      togglePrimaryText.textContent = "Já possui uma conta? Fazer login";
      toggleHoverText.textContent = "← Voltar para tela de entrada";
      displayNameEl.focus();
    } else {
      authEyebrow.textContent = "ACESSO À PLATAFORMA";
      authTitle.textContent = "Entrar no painel";
      authSubtitle.textContent = "Informe suas credenciais para gerenciar templates e modelos de etiquetas.";
      registerNameGroup.classList.add("is-hidden");
      registerConfirmGroup.classList.add("is-hidden");
      usernameEl.placeholder = "Digite seu usuário";
      passwordEl.placeholder = "Digite sua senha";
      passwordEl.autocomplete = "current-password";
      btnLabel.textContent = "Acessar Estúdio";
      togglePrimaryText.textContent = "Criar nova conta de usuário";
      toggleHoverText.textContent = "Cadastrar acesso agora →";
      usernameEl.focus();
    }
  }

  btnToggleMode.addEventListener("click", () => {
    setMode(authMode === "login" ? "register" : "login");
  });

  [displayNameEl, usernameEl, passwordEl, passwordConfirmEl].forEach((el) => {
    if (el) el.addEventListener("input", clearError);
  });

  // 6. Submit (Login ou Registro)
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    const username = usernameEl.value.trim();
    const password = passwordEl.value;

    if (authMode === "register") {
      const displayName = displayNameEl.value.trim();
      const confirmPwd = passwordConfirmEl.value;
      if (displayName.length < 2) {
        showError("Informe seu nome completo.");
        displayNameEl.focus();
        return;
      }
      if (username.length < 3) {
        showError("Escolha um usuário com pelo menos 3 caracteres.");
        usernameEl.focus();
        return;
      }
      if (password.length < 6) {
        showError("A senha precisa ter pelo menos 6 caracteres.");
        passwordEl.focus();
        return;
      }
      if (password !== confirmPwd) {
        showError("A confirmação de senha não confere.");
        passwordConfirmEl.focus();
        return;
      }

      btnSubmit.disabled = true;
      btnLabel.textContent = "Criando sua conta...";
      try {
        const resp = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            display_name: displayName,
            username,
            password,
            remember: !!rememberEl.checked,
          }),
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) {
          showError(data.detail || "Não foi possível criar a conta.");
          btnSubmit.disabled = false;
          btnLabel.textContent = "Criar Conta e Entrar";
          return;
        }
        try {
          localStorage.removeItem("gp_active_template");
          localStorage.removeItem("gp_active_owner");
        } catch (_) {}
        btnSubmit.classList.add("is-success");
        btnLabel.textContent = "Conta criada • Abrindo estúdio...";
        document.body.classList.add("is-leaving");
        setTimeout(() => { window.location.href = "/"; }, 300);
      } catch (_) {
        showError("Não foi possível conectar ao servidor GondolPrice.");
        btnSubmit.disabled = false;
        btnLabel.textContent = "Criar Conta e Entrar";
      }
      return;
    }

    // Modo Login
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

      try {
        localStorage.removeItem("gp_active_template");
        localStorage.removeItem("gp_active_owner");
      } catch (_) {}
      btnSubmit.classList.add("is-success");
      btnLabel.textContent = "Autenticado • Abrindo estúdio...";
      document.body.classList.add("is-leaving");
      setTimeout(() => { window.location.href = "/"; }, 280);
    } catch (_) {
      showError("Não foi possível conectar ao servidor GondolPrice.");
      btnSubmit.disabled = false;
      btnLabel.textContent = "Acessar Estúdio";
    }
  });
})();
