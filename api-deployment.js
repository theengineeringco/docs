(() => {
  const defaultBaseUrl = "https://backend.branch.flowengineering.com";
  const storageKey = "flow-api-base-url";
  const readOnlyKey = "flow-api-read-only";
  const readOnlyBaseUrl = "https://your-flow-api-url.invalid";
  const slug = "[a-z0-9](?:[a-z0-9-]*[a-z0-9])?";
  const backendHost = new RegExp(
    `^(?:backend\\.${slug}|${slug}\\.backend)\\.branch\\.flowengineering\\.com$`,
  );

  function validateBaseUrl(value) {
    try {
      const url = new URL(value);
      if (
        url.protocol === "https:" &&
        !url.username && !url.password && !url.port &&
        url.pathname === "/" && !url.search && !url.hash &&
        (url.hostname === "backend.branch.flowengineering.com" ||
          url.hostname === "backend.eu1.flowengineering.com" ||
          backendHost.test(url.hostname))
      ) {
        return url.origin;
      }
    } catch {
      // Invalid links must never redirect playground requests to another host.
    }
    return null;
  }

  const params = new URLSearchParams(window.location.search);
  let readOnly = false;
  let baseUrl;
  if (params.has("apiPlayground") || params.has("apiBaseUrl")) {
    // Any apiPlayground value means read-only, so a malformed link fails closed.
    readOnly = params.has("apiPlayground");
    baseUrl = readOnly ? null : validateBaseUrl(params.get("apiBaseUrl"));
    try {
      // Read-only mode uses localStorage so new tabs, which start with empty
      // session storage, cannot fall back to the public default.
      if (readOnly) window.localStorage.setItem(readOnlyKey, "off");
      else window.localStorage.removeItem(readOnlyKey);
      if (baseUrl) window.sessionStorage.setItem(storageKey, baseUrl);
      else window.sessionStorage.removeItem(storageKey);
    } catch {
      // The link still works when browser storage is disabled.
    }
  } else {
    try {
      readOnly = window.localStorage.getItem(readOnlyKey) === "off";
      baseUrl = validateBaseUrl(window.sessionStorage.getItem(storageKey));
    } catch {
      // Direct visitors use the public default when storage is unavailable.
    }
  }

  // Mintlify applies these values to current and future playgrounds. Session
  // storage also preserves the selection across full-page navigation and reloads.
  // Read-only mode is applied first: its unresolvable host is the guarantee,
  // and hiding the playground below is best-effort.
  window.mintlify.api.playground.setServerVariables({
    baseUrl: readOnly ? readOnlyBaseUrl : baseUrl || defaultBaseUrl,
  });
  if (!readOnly) return;

  document.documentElement.dataset.apiPlayground = "off";
  // An open modal (e.g. ?playground=open) locks scrolling until it closes.
  let closing;
  const closePlayground = () => {
    const dialog = document.getElementById("api-playground-input")?.closest('[role="dialog"]');
    if (!dialog || dialog === closing) return;
    closing = dialog;
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  };
  new MutationObserver(closePlayground).observe(document.body, {
    childList: true,
    subtree: true,
  });
  closePlayground();
})();
