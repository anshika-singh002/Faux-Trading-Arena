import assert from "node:assert/strict";
import test from "node:test";
import { apiGetPortfolio } from "../src/lib/api.ts";

test("portfolio API uses the authenticated client without a redirecting slash", async () => {
  const accessToken = `unit-test-${crypto.randomUUID()}`;
  const originalFetch = globalThis.fetch;
  const originalWindow = Object.getOwnPropertyDescriptor(globalThis, "window");
  const originalStorage = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
  let request;

  Object.defineProperty(globalThis, "window", { configurable: true, value: {} });
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: { getItem: (key) => key === "faux_token" ? accessToken : null },
  });
  globalThis.fetch = async (url, options) => {
    request = { url: String(url), headers: new Headers(options.headers) };
    return new Response(JSON.stringify({
      total_value: 10_000_000,
      cash: 10_000_000,
      invested: 0,
      total_return: 0,
      total_return_percent: 0,
      unrealized_pnl: 0,
      realized_pnl: 0,
      positions: [],
    }), { status: 200, headers: { "Content-Type": "application/json" } });
  };

  try {
    const portfolio = await apiGetPortfolio();
    assert.equal(request.url, "/api/v1/portfolio");
    assert.equal(request.headers.get("Authorization"), `Bearer ${accessToken}`);
    assert.deepEqual(portfolio.positions, []);
  } finally {
    globalThis.fetch = originalFetch;
    if (originalWindow) Object.defineProperty(globalThis, "window", originalWindow);
    else delete globalThis.window;
    if (originalStorage) Object.defineProperty(globalThis, "localStorage", originalStorage);
    else delete globalThis.localStorage;
  }
});
