import assert from "node:assert/strict";
import { randomBytes, randomUUID } from "node:crypto";
import { test } from "node:test";

const endpoint = "http://127.0.0.1:8000/api/v1/analyses";

for (const [kind, content] of [
  ["text", "Kiểm tra tiếp nhận dữ liệu tổng hợp"],
  ["url", "https://example.invalid/kiem-tra"],
]) {
  test(`submit, retry, read and delete ${kind}`, async () => {
    const authorization = "Bearer " + randomBytes(32).toString("hex");
    const headers = { authorization };
    const send = (url, options) =>
      fetch(url, { redirect: "error", signal: AbortSignal.timeout(8000), ...options });
    const submission = {
      method: "POST",
      headers: {
        authorization,
        "Content-Type": "application/json",
        "Idempotency-Key": randomUUID(),
      },
      body: JSON.stringify({ kind, content }),
    };
    const result = await send(endpoint, submission);
    assert.equal(result.status, 202);
    const receipt = await result.json();
    assert.match(receipt.id, /^[a-f0-9-]{36}$/);
    const url = endpoint + "/" + receipt.id;
    try {
      assert.equal(receipt.kind, kind);
      assert.equal(receipt.status, "queued");
      assert.equal("content" in receipt, false);
      assert.deepEqual(await (await send(endpoint, submission)).json(), receipt);
      assert.deepEqual(await (await send(url, { headers })).json(), receipt);
      assert.equal((await send(url)).status, 401);
    } finally {
      assert.equal((await send(url, { method: "DELETE", headers })).status, 204);
    }
    assert.equal((await send(url, { headers })).status, 404);
  });
}
