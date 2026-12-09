/**
 * FitLogic Embeddable Sizing Widget (1-line drop-in for Shopify / WooCommerce / PrestaShop)
 *
 * Usage:
 *   <script src="https://your-fitlogic-host/widget.js" data-model="wallaby" data-api="https://your-fitlogic-host"></script>
 */
(function () {
  const scriptEl = document.currentScript;
  const apiBase = (scriptEl && scriptEl.getAttribute("data-api")) || window.location.origin;
  const defaultModel = (scriptEl && scriptEl.getAttribute("data-model")) || "wallaby";
  const btnText = (scriptEl && scriptEl.getAttribute("data-label")) || "¿Cuál es mi talla EU?";

  const triggerBtn = document.createElement("button");
  triggerBtn.type = "button";
  triggerBtn.textContent = btnText;
  triggerBtn.style.cssText =
    "background:#0078d4;color:#fff;border:none;border-radius:8px;padding:10px 16px;" +
    "font-family:system-ui,-apple-system,sans-serif;font-size:14px;font-weight:600;cursor:pointer;";

  const overlay = document.createElement("div");
  overlay.style.cssText =
    "position:fixed;inset:0;background:rgba(15,23,42,0.55);display:none;align-items:center;" +
    "justify-content:center;z-index:999999;padding:16px;font-family:system-ui,-apple-system,sans-serif;";

  overlay.innerHTML = `
    <div style="background:#fff;border-radius:14px;max-width:400px;width:100%;padding:20px;box-shadow:0 16px 40px rgba(0,0,0,0.2);position:relative;color:#1f2937;">
      <button id="fl-close" type="button" aria-label="Cerrar" style="position:absolute;top:12px;right:12px;border:none;background:transparent;font-size:20px;cursor:pointer;color:#6b7280;">&times;</button>
      <h3 style="margin:0 0 4px 0;color:#0078d4;font-size:18px;">FitLogic — Calcula tu talla EU</h3>
      <p style="margin:0 0 14px 0;font-size:13px;color:#6b7280;">Modelo: <strong>${defaultModel}</strong></p>

      <label style="display:block;font-size:12px;font-weight:600;margin-bottom:4px;">Marca habitual</label>
      <select id="fl-brand" style="width:100%;padding:8px;margin-bottom:10px;border:1px solid #d1d5db;border-radius:6px;">
        <option value="nike">Nike</option>
        <option value="adidas">Adidas</option>
        <option value="new_balance">New Balance</option>
        <option value="asics">ASICS</option>
        <option value="skechers">Skechers</option>
        <option value="dress_shoe">Zapatos de vestir</option>
      </select>

      <label style="display:block;font-size:12px;font-weight:600;margin-bottom:4px;">Tu talla habitual (EU)</label>
      <input id="fl-size" type="number" step="0.5" value="42" style="width:100%;padding:8px;margin-bottom:10px;border:1px solid #d1d5db;border-radius:6px;box-sizing:border-box;" />

      <label style="display:block;font-size:12px;font-weight:600;margin-bottom:4px;">Ancho del pie</label>
      <select id="fl-width" style="width:100%;padding:8px;margin-bottom:10px;border:1px solid #d1d5db;border-radius:6px;">
        <option value="normal">Normal</option>
        <option value="ancho">Un poco ancho</option>
        <option value="muy_ancho">Muy ancho / Hinchado</option>
      </select>

      <label style="display:flex;align-items:center;gap:8px;font-size:13px;margin-bottom:14px;cursor:pointer;">
        <input id="fl-insole" type="checkbox" /> Uso plantilla ortopédica propia
      </label>

      <button id="fl-submit" type="button" style="width:100%;padding:10px;background:#0078d4;color:#fff;border:none;border-radius:8px;font-weight:700;cursor:pointer;">Calcular Talla</button>
      <div id="fl-output" style="display:none;margin-top:12px;padding:12px;background:#eff6ff;border-left:4px solid #0078d4;border-radius:8px;font-size:13px;"></div>
    </div>
  `;

  if (scriptEl && scriptEl.parentNode) {
    scriptEl.parentNode.insertBefore(triggerBtn, scriptEl);
  } else {
    document.body.appendChild(triggerBtn);
  }
  document.body.appendChild(overlay);

  triggerBtn.addEventListener("click", () => {
    overlay.style.display = "flex";
  });
  overlay.querySelector("#fl-close").addEventListener("click", () => {
    overlay.style.display = "none";
  });
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) overlay.style.display = "none";
  });

  overlay.querySelector("#fl-submit").addEventListener("click", async () => {
    const out = overlay.querySelector("#fl-output");
    out.style.display = "block";
    out.textContent = "Calculando...";
    try {
      const res = await fetch(`${apiBase}/api/v1/predict-size`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reference_brand: overlay.querySelector("#fl-brand").value,
          reference_size: parseFloat(overlay.querySelector("#fl-size").value),
          size_system: "EU",
          foot_width: overlay.querySelector("#fl-width").value,
          uses_insole: overlay.querySelector("#fl-insole").checked,
          target_model_id: defaultModel,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Error en la API");
      const p = data.prediction;
      out.innerHTML =
        `<div style="font-size:16px;font-weight:800;color:#005a9e;">Talla recomendada: EU ${p.recommended_size_eu}</div>` +
        `<div style="margin-top:4px;">${p.width_fit}</div>` +
        (p.alternative_size_eu ? `<div style="margin-top:4px;color:#854d0e;">En el límite — alternativa: EU ${p.alternative_size_eu}</div>` : "");
    } catch (err) {
      out.textContent = `Error: ${err.message}`;
    }
  });
})();
