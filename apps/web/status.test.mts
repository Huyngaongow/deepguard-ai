import { test } from "node:test";
import assert from "node:assert/strict";
import { probe } from "./app/status.ts";
test("accept only expected successful probe responses", async () => {
  assert.equal(
    await probe("/health", async () => Response.json({ status: "ok" })),
    true,
  );
  assert.equal(
    await probe("/ready", async () => Response.json({ status: "ready" })),
    true,
  );
  assert.equal(
    await probe("/ready", async () => Response.json({ status: "ok" })),
    false,
  );
  assert.equal(
    await probe("/ready", async () =>
      Response.json({ status: "ready" }, { status: 503 }),
    ),
    false,
  );
});
test("network and invalid JSON fail closed", async () => {
  assert.equal(
    await probe("/health", async () => {
      throw new Error();
    }),
    false,
  );
  assert.equal(
    await probe("/ready", async () => new Response("invalid")),
    false,
  );
});
