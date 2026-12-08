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

  // 1. Sequencia de inicializacao (revelacao + refresh E-Ink realista)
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
