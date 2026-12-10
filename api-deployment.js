(() => {
  const defaultBaseUrl = "https://backend.branch.flowengineering.com";
  const storageKey = "flow-api-base-url";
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
  let baseUrl;
  if (params.has("apiPlayground") || params.has("apiBaseUrl")) {
    baseUrl = params.get("apiPlayground") === "off"
      ? readOnlyBaseUrl
      : validateBaseUrl(params.get("apiBaseUrl"));
    try {
      if (baseUrl) window.sessionStorage.setItem(storageKey, baseUrl);
      else window.sessionStorage.removeItem(storageKey);
    } catch {
      // The link still works when browser storage is disabled.
    }
  } else {
    try {
      const stored = window.sessionStorage.getItem(storageKey);
      baseUrl = stored === readOnlyBaseUrl ? stored : validateBaseUrl(stored);
    } catch {
      // Direct visitors use the public default when storage is unavailable.
    }
  }

  if (baseUrl === readOnlyBaseUrl) {
    // style.css hides the playground; the unresolvable host is the guarantee.
    document.documentElement.dataset.apiPlayground = "off";
    // An open modal (e.g. ?playground=open) locks scrolling until it closes.
    const closePlayground = () => {
      document.getElementById("api-playground-input")?.closest('[role="dialog"]')
        ?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    };
    new MutationObserver(closePlayground).observe(document.body, {
      childList: true,
      subtree: true,
    });
    closePlayground();
  }

  // Mintlify applies these values to current and future playgrounds. Session
  // storage also preserves the selection across full-page navigation and reloads.
  window.mintlify.api.playground.setServerVariables({
    baseUrl: baseUrl || defaultBaseUrl,
  });
})();
