// Seitenleiste von Home Assistant: nennt „Einstellungen“ beim vollen Namen („Allgemeine HA-Einstellungen“), damit
// der Eintrag nicht mit der Seite für dieses Handy verwechselt wird. Home Assistant bietet dafür keine Einstellung.
// Nur per CSS: Der Text der Seitenleiste gehört Lit und darf nicht ausgetauscht werden. Fehlt etwas, bleibt alles, wie es war.
const NAMES = { de: "Allgemeine HA-Einstellungen", en: "General HA settings", pt: "Configurações gerais HA", es: "Configuración general de HA", fr: "Paramètres généraux HA", it: "Impostazioni generali HA", nl: "Algemene HA-instellingen" };
const ID = "hapocket-config-name";

function apply(el) {
  const root = el.renderRoot, hass = el.hass;
  if (!root || !hass) return;
  const name = NAMES[(hass.language || "en").split("-")[0]] || `${hass.localize("panel.config")} (HA)`;
  let style = root.getElementById(ID);
  if (style?.dataset.name === name) return;
  if (!style) { style = document.createElement("style"); style.id = ID; root.appendChild(style); }
  style.dataset.name = name;
  style.textContent = `#sidebar-config .item-text { font-size:0; white-space:normal; line-height:1.2; }   /* mit Zähler daneben: zwei Zeilen statt abgeschnitten */
    #sidebar-config .item-text::after { content:${JSON.stringify(name)}; font-size:var(--ha-font-size-m, 14px); }`;
}

// Die Datei kann mehrfach geladen werden (Home Assistant, Seite „Android-Einstellungen“, App)
if (!window.__hapSidebar) customElements.whenDefined("ha-sidebar").then(() => {
  window.__hapSidebar = true;
  const proto = customElements.get("ha-sidebar").prototype;
  const updated = proto.updated;
  proto.updated = function (...args) {
    updated?.apply(this, args);
    try { apply(this); } catch (e) { /* dann steht dort weiter „Einstellungen“ */ }
  };
});
