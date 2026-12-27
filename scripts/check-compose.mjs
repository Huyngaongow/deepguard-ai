import assert from "node:assert/strict";
import { test } from "node:test";

const web = "http://127.0.0.1:3000";
const api = "http://127.0.0.1:8000";

async function get(url) {
  const response = await fetch(url, {
    redirect: "error",
    signal: AbortSignal.timeout(10000),
  });
  assert.equal(response.status, 200, url);
  return response;
}

test("API is live and the migrated database is ready", async () => {
  for (const [path, status] of [["health", "ok"], ["ready", "ready"]]) {
    const response = await get(`${api}/${path}`);
    assert.deepEqual(await response.json(), { status });
    assert.ok(response.headers.get("x-request-id"));
  }
});

test("SSR connects to the API and serves standalone CSS", async () => {
  const html = await (await get(web)).text();
  assert.match(html, /Đã kết nối/);
  assert.match(html, /Sẵn sàng/);
  const href = html.match(/href="(\/_next\/static\/[^"]+\.css)"/);
  assert.ok(href, "Missing stylesheet");
  const css = await get(web + href[1]);
  assert.match(css.headers.get("content-type"), /^text\/css/);
});
