import assert from "node:assert/strict";
import { randomBytes, randomUUID } from "node:crypto";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

const endpoint = "http://127.0.0.1:8000/api/v1/analyses";

for (const [kind, content] of [
  ["text", "🔎 Hãy gửi mã OTP cho tôi. http://example.invalid/ http://example.invalid/"],
  ["url", "https://example.invalid/kiem-tra?next=https%3A%2F%2Fother.invalid"],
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
      const retry = await (await send(endpoint, submission)).json();
      assert.equal(retry.id, receipt.id);
      assert.equal(retry.expires_at, receipt.expires_at);
      assert.equal((await send(url)).status, 401);
      const combined = await send(url + "/content-signals", { headers });
      assert.equal(combined.status, 200);
      const agent = await combined.json();
      assert.equal(agent.agent, "content-link-v1");
      assert.equal(agent.links_checked, 1);
      assert.equal(agent.coverage, "complete");
      assert.equal(JSON.stringify(agent).includes("example.invalid"), false);
      const deadline = Date.now() + 20000;
      let current;
      do {
        current = await (await send(url, { headers })).json();
        assert.equal(current.id, receipt.id);
        if (current.status === "completed") break;
        assert.ok(["queued", "running"].includes(current.status));
        await sleep(500);
      } while (Date.now() < deadline);
      assert.equal(current.status, "completed", "Check the background worker");
      const events = await (await send(url + "/events", { headers })).json();
      assert.deepEqual(events.map((event) => event.status), ["queued", "running", "completed"]);
      const stored = await (await send(url + "/result", { headers })).json();
      assert.deepEqual(stored, { status: "completed", result: agent });
      const evaluation = await (await send(url + "/assessment", { headers })).json();
      assert.equal(evaluation.status, "completed");
      assert.deepEqual(evaluation.assessment, {
        version: "risk-experiment-v1",
        state: "awaiting_calibration",
        evidence_groups: kind === "text" ? 2 : 1,
        score: null,
        level: null,
      });
      const reportResponse = await send(url + "/report", { headers });
      assert.equal(reportResponse.status, 200);
      const { report: summary } = await reportResponse.json();
      assert.equal(summary.agent, "response-vi-v1");
      assert.deepEqual(summary.evidence.map((item) => item.code), agent.findings.map((item) => item.code));
      assert.ok(summary.actions.length > 0 && summary.limitations.length > 0);
      const exported = await send(url + "/report?download=true", { headers });
      assert.match(exported.headers.get("content-type"), /^text\/plain/);
      const text = await exported.text();
      assert.ok(text.includes(summary.summary));
      assert.doesNotMatch(text + JSON.stringify(summary), /example\.invalid|other\.invalid|candidate|contributions|score|level/);
      const signals = await send(url + "/text-signals", { headers });
      if (kind === "text") {
        assert.deepEqual(agent.findings.map((item) => item.code), ["credential_request", "plain_http"]);
        const spans = agent.findings[1].spans;
        assert.equal(spans.length, 2);
        assert.ok(spans[0].start < spans[1].start);
        for (const { start, end } of spans) {
          assert.equal(Array.from(content).slice(start, end).join(""), "http");
        }
        assert.equal(signals.status, 200);
        const report = await signals.json();
        assert.equal(report.outcome, "signals_found");
        const [signal] = report.signals;
        assert.equal(signal.code, "credential_request");
        assert.equal(Array.from(content).slice(signal.start, signal.end).join(""), "gửi mã OTP");
      } else {
        assert.deepEqual(agent.findings.map((item) => item.code), ["external_target"]);
        assert.equal(signals.status, 404);
        const inspection = await send(url + "/url-signals", { headers });
        assert.equal(inspection.status, 200);
        const report = await inspection.json();
        assert.equal(report.source, "url-rules-v1");
        assert.equal(report.outcome, "signals_found");
        const [signal] = report.signals;
        assert.equal(signal.code, "external_target");
        assert.equal(content.slice(signal.start, signal.end), "next");
        assert.equal(JSON.stringify(report).includes("other.invalid"), false);
      }
    } finally {
      assert.equal((await send(url, { method: "DELETE", headers })).status, 204);
    }
    assert.equal((await send(url, { headers })).status, 404);
    assert.equal((await send(url + "/" + kind + "-signals", { headers })).status, 404);
    assert.equal((await send(url + "/content-signals", { headers })).status, 404);
    assert.equal((await send(url + "/events", { headers })).status, 404);
    assert.equal((await send(url + "/result", { headers })).status, 404);
    assert.equal((await send(url + "/assessment", { headers })).status, 404);
    assert.equal((await send(url + "/report", { headers })).status, 404);
    assert.equal((await send(url + "/report?download=true", { headers })).status, 404);
  });
}
