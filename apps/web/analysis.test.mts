import test from "node:test";
import { DELETE } from "./app/api/v1/analyses/[[...segments]]/route.ts";
import assert from "node:assert/strict";

test("forward only analysis headers, preserve text and handle empty deletion", async (t) => {
  const session = credentials();
  const payload = JSON.stringify({ kind: "text", content: "🔎 thử" });
  const base = "http://localhost/api/v1/analyses";
  const key = crypto.randomUUID();
  const upstream = t.mock.method(
    globalThis,
    "fetch",
    async (_url: URL, init: RequestInit) => {
      if (init.method === "DELETE") return new Response(null, { status: 204 });
      return new Response(init.body, {
        status: 202,
        headers: { "Set-Cookie": "unused=1" },
      });
    },
  );
  const request = new Request(base, {
    method: "POST",
    headers: {
      ...session,
      "Content-Type": "application/json",
      Cookie: "unused=1",
    },
    body: payload,
  });
  const result = await POST(request, { params: Promise.resolve({}) });
  assert.equal(result.status, 202);
  assert.equal(await result.text(), payload);
  assert.equal(result.headers.has("set-cookie"), false);
  assert.equal(result.headers.get("cache-control"), "no-store");
  const [url, options] = upstream.mock.calls[0].arguments;
  assert.ok(url instanceof URL);
  assert.ok(options?.headers instanceof Headers);
  assert.equal(url.pathname, "/api/v1/analyses");
  assert.equal(options.redirect, "error");
  assert.equal(options.headers.has("cookie"), false);
  assert.equal(options.headers.get("authorization"), session.Authorization);
  assert.equal(
    options.headers.get("idempotency-key"),
    session["Idempotency-Key"],
  );
  const removed = await DELETE(
    new Request(base + "/" + key, { method: "DELETE", headers: session }),
    { params: Promise.resolve({ segments: [key] }) },
  );
  assert.equal(removed.status, 204);
});
import {
  highlight,
  parseReport,
  readStages,
  validate,
  credentials,
} from "./app/analysis.ts";
import { POST, GET } from "./app/api/v1/analyses/[[...segments]]/route.ts";
test("count code points and validate URLs without fetching", () => {
  assert.equal(validate("text", "🔎".repeat(10000)), "");
  assert.ok(validate("text", "🔎".repeat(10001)));
  for (const bad of [
    " ",
    "javascript:alert(1)",
    "https://u:p@example.invalid",
    "https://a b",
    "https://",
  ])
    assert.ok(validate("url", bad));
  assert.equal(validate("url", "https://example.invalid"), "");
  assert.match(credentials().Authorization, /^Bearer [a-f0-9]{64}$/);
});
test("preserve original text with Unicode and overlapping findings", () => {
  const parts = highlight("🔎abcd!", [
    { start: 2, end: 5 },
    { start: 1, end: 3 },
  ]);
  assert.equal(parts.map((p) => p.text).join(""), "🔎abcd!");
  assert.equal(
    parts
      .filter((p) => p.marked)
      .map((p) => p.text)
      .join(""),
    "abcd",
  );
});
test("reject invalid spans and unknown event states", () => {
  const report = {
    summary: "test",
    actions: ["a"],
    limitations: ["b"],
    links_checked: 0,
    offset_unit: "unicode_code_point",
    evidence: [
      {
        source: "s",
        code: "c",
        explanation: "e",
        spans: [{ start: 1, end: 3 }],
      },
    ],
  };
  assert.throws(() => parseReport(report, 2));
  assert.equal(parseReport(report, 3), report);
  assert.throws(() => readStages([{ status: "unknown" }]));
  assert.deepEqual(readStages([{ status: "running" }, { status: "queued" }]), [
    "running",
    "queued",
  ]);
});
test("reject unsupported routes and oversized requests before forwarding", async () => {
  const url = "http://localhost/api/v1/analyses";
  const key = crypto.randomUUID();
  for (const segments of [
    [key, "result"],
    [key, "report", "other"],
    ["..", "events"],
  ]) {
    assert.equal(
      (await GET(new Request(url), { params: Promise.resolve({ segments }) }))
        .status,
      404,
    );
  }
  assert.equal(
    (
      await GET(new Request(url + "?download=false"), {
        params: Promise.resolve({ segments: [key, "report"] }),
      })
    ).status,
    404,
  );
  assert.equal(
    (
      await POST(
        new Request(url, { method: "POST", body: "a".repeat(65537) }),
        { params: Promise.resolve({}) },
      )
    ).status,
    413,
  );
});

test("reject screenshot bytes beyond the image limit in the same-origin proxy", async () => {
  const request = new Request("http://localhost/api/v1/analyses/image", {
    method: "POST",
    headers: { "Content-Type": "image/png" },
    body: new Uint8Array(4 * 1024 * 1024 + 1),
  });
  const result = await POST(request, {
    params: Promise.resolve({ segments: ["image"] }),
  });
  assert.equal(result.status, 413);
});
