(() => {
  const defaultBaseUrl = "https://backend.branch.flowengineering.com";
  const storageKey = "flow-api-base-url";
  const readOnlyKey = "flow-api-playground";
  const readOnlyBaseUrl = "https://your-flow-api-url.invalid";
  const playgroundSelector = '[role="dialog"]:has(#api-playground-input)';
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
  if (params.has("apiPlayground") || params.has("apiBaseUrl")) {
    readOnly = params.get("apiPlayground") === "off";
    try {
      if (readOnly) window.sessionStorage.setItem(readOnlyKey, "off");
      else window.sessionStorage.removeItem(readOnlyKey);
    } catch {
      // The link still works when browser storage is disabled.
    }
  } else {
    try {
      readOnly = window.sessionStorage.getItem(readOnlyKey) === "off";
    } catch {
      // Direct visitors keep the playground when storage is unavailable.
    }
  }

  if (readOnly) {
    // Apps whose data must stay inside their own deployment link here for
    // reading only. The .invalid host never resolves, so requests fail in the
    // browser instead of reaching the public default if the playground shows.
    document.documentElement.dataset.apiPlayground = "off";
    window.mintlify.api.playground.setServerVariables({ baseUrl: readOnlyBaseUrl });
    // style.css hides the playground, but an open modal (e.g. a ?playground=open
    // link) still locks scrolling and makes the page inert until it closes.
    const closePlayground = () => {
      document.querySelector(playgroundSelector)?.dispatchEvent(
        new KeyboardEvent("keydown", { key: "Escape", bubbles: true }),
      );
    };
    new MutationObserver(closePlayground).observe(document.documentElement, {
      childList: true,
      subtree: true,
    });
    closePlayground();
    return;
  }

  let baseUrl;
  if (params.has("apiBaseUrl")) {
    baseUrl = validateBaseUrl(params.get("apiBaseUrl"));
    try {
      if (baseUrl) window.sessionStorage.setItem(storageKey, baseUrl);
      else window.sessionStorage.removeItem(storageKey);
    } catch {
      // The link still works when browser storage is disabled.
    }
  } else {
    try {
      baseUrl = validateBaseUrl(window.sessionStorage.getItem(storageKey));
    } catch {
      // Direct visitors use the public default when storage is unavailable.
    }
  }

  // Mintlify applies these values to current and future playgrounds. Session
  // storage also preserves the selection across full-page navigation and reloads.
  window.mintlify.api.playground.setServerVariables({
    baseUrl: baseUrl || defaultBaseUrl,
  });
})();
