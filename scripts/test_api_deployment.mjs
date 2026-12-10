import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const script = readFileSync(new URL("../api-deployment.js", import.meta.url), "utf8");
const defaultBaseUrl = "https://backend.branch.flowengineering.com";
const storageKey = "flow-api-base-url";

const readOnlyKey = "flow-api-read-only";
const readOnlyBaseUrl = "https://your-flow-api-url.invalid";

function fakeStorage(map, unavailable) {
  if (unavailable) throw new Error("Storage disabled");
  return {
    getItem: key => map.get(key) ?? null,
    setItem: (key, value) => map.set(key, value),
    removeItem: key => map.delete(key),
  };
}

function load(search, { session = new Map(), local = new Map(), storageUnavailable = false, body = {} } = {}) {
  let variables;
  const dataset = {};
  try {
    runInNewContext(script, {
      URL, URLSearchParams,
      document: { documentElement: { dataset }, body, getElementById: () => null },
      MutationObserver: class {
        observe(target) { if (!target) throw new TypeError("observe target is not a Node"); }
      },
      KeyboardEvent: class {},
      window: {
        location: { search },
        get sessionStorage() { return fakeStorage(session, storageUnavailable); },
        get localStorage() { return fakeStorage(local, storageUnavailable); },
        mintlify: { api: { playground: {
          setServerVariables: value => { variables = value; },
        } } },
      },
    });
  } catch (error) {
    if (!variables) throw error;
  }
  return { baseUrl: variables.baseUrl, playground: dataset.apiPlayground };
}

function visit(value, session, storageUnavailable) {
  const search = value === undefined ? "" : `?apiBaseUrl=${encodeURIComponent(value)}`;
  return load(search, { session, storageUnavailable }).baseUrl;
}

test("app links select only supported hosted backend roots", () => {
  for (const value of [
    defaultBaseUrl,
    "https://backend.eu1.flowengineering.com",
    "https://backend.eu1.flowengineering.com/",
    "https://backend.acme.branch.flowengineering.com",
    "https://acme.backend.branch.flowengineering.com",
    "https://backend.acme-west.branch.flowengineering.com/",
  ]) {
    assert.equal(visit(value), new URL(value).origin);
  }
});

test("reject untrusted hosts, protocols, credentials, paths, and malformed links", () => {
  for (const value of [
    "", "not a URL", "javascript:alert(1)", "http://backend.branch.flowengineering.com",
    "https://backend.branch.flowengineering.com.attacker.example",
    "https://backend.eu1.flowengineering.com.attacker.example",
    "https://other.eu1.flowengineering.com",
    "https://attacker.example/backend.branch.flowengineering.com",
    "https://backend.deployment-test-branch.flowengineering.com",
    "https://backend.govcloud.example", "https://localhost", "http://localhost:3000",
    "https://backend.-acme.branch.flowengineering.com",
    "https://backend.acme-.branch.flowengineering.com",
    "https://app.acme.branch.flowengineering.com",
    "https://backend.acme.extra.branch.flowengineering.com",
    `${defaultBaseUrl}:8443`, `${defaultBaseUrl}/customer-api`,
    `${defaultBaseUrl}?redirect=bad`, `${defaultBaseUrl}#bad`,
    "https://user:password@backend.branch.flowengineering.com",
  ]) {
    const storage = new Map([[storageKey, "https://backend.acme.branch.flowengineering.com"]]);
    assert.equal(visit(value, storage), defaultBaseUrl, value);
    assert.equal(storage.has(storageKey), false, value);
  }
});

test("selection survives reloads and updates when opened from another app", () => {
  const storage = new Map();
  const first = "https://backend.acme.branch.flowengineering.com";
  const second = "https://backend.eu1.flowengineering.com";
  assert.equal(visit(first, storage), first);
  assert.equal(visit(undefined, storage), first);
  assert.equal(visit(second, storage), second);
  assert.equal(visit(undefined, storage), second);
  assert.equal(visit(defaultBaseUrl, storage), defaultBaseUrl);
  assert.equal(visit(undefined, storage), defaultBaseUrl);
});

test("direct visits and invalid stored URLs use the public default", () => {
  assert.equal(visit(), defaultBaseUrl);
  assert.equal(visit(undefined, new Map([[storageKey, "https://attacker.example"]])), defaultBaseUrl);
});

test("links and direct visits work with browser storage disabled", () => {
  const baseUrl = "https://backend.acme.branch.flowengineering.com";
  assert.equal(visit(baseUrl, new Map(), true), baseUrl);
  assert.equal(visit(undefined, new Map(), true), defaultBaseUrl);
});

test("read-only links hide the playground and never target a real backend", () => {
  const readOnly = { baseUrl: readOnlyBaseUrl, playground: "off" };
  for (const search of [
    "?apiPlayground=off", "?apiPlayground=OFF", "?apiPlayground=",
    "?apiPlayground=off&apiBaseUrl=https%3A%2F%2Fbackend.branch.flowengineering.com",
  ]) {
    assert.deepEqual(load(search), readOnly, search);
  }
  assert.deepEqual(load("?apiPlayground=off", { storageUnavailable: true }), readOnly);
});

test("read-only mode carries into reloads and new tabs", () => {
  const local = new Map();
  const session = new Map([[storageKey, "https://backend.acme.branch.flowengineering.com"]]);
  load("?apiPlayground=off", { session, local });
  assert.equal(session.has(storageKey), false);
  assert.equal(load("", { session, local }).baseUrl, readOnlyBaseUrl);
  assert.equal(load("", { local }).baseUrl, readOnlyBaseUrl);
});

test("the read-only base URL is applied even if hiding the playground fails", () => {
  assert.equal(load("?apiPlayground=off", { body: null }).baseUrl, readOnlyBaseUrl);
});

test("an app link without the read-only flag restores the playground", () => {
  const local = new Map([[readOnlyKey, "off"]]);
  const baseUrl = "https://backend.acme.branch.flowengineering.com";
  assert.deepEqual(load(`?apiBaseUrl=${encodeURIComponent(baseUrl)}`, { local }), { baseUrl, playground: undefined });
  assert.equal(local.has(readOnlyKey), false);
});

test("playground requests go directly from the browser, never through a proxy", () => {
  const docs = JSON.parse(readFileSync(new URL("../docs.json", import.meta.url)));
  assert.equal(docs.api.playground.proxy, false);
});

test("checked-in spec defines the runtime server variable and public default", () => {
  const spec = JSON.parse(readFileSync(new URL("../openapi/customer-api.json", import.meta.url)));
  assert.deepEqual(spec.servers, [{
    description: "Flow API", url: "{baseUrl}",
    variables: { baseUrl: { default: defaultBaseUrl } },
  }]);
});
