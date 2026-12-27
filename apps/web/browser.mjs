import { chromium } from "playwright-core";
import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const origin = "http://127.0.0.1:3000";
const launchOptions = process.env.DEEPGUARD_BROWSER_EXECUTABLE
  ? { executablePath: process.env.DEEPGUARD_BROWSER_EXECUTABLE }
  : { channel: "msedge" };

for (const mobile of [false, true]) {
  test(
    mobile ? "mobile URL and dark mode" : "desktop text, keyboard and download",
    async (t) => {
      const browser = await chromium.launch({
        ...launchOptions,
        headless: true,
      });
      t.after(() => browser.close());
      const page = await browser.newPage({
        viewport: mobile
          ? { width: 360, height: 800 }
          : { width: 1366, height: 900 },
        isMobile: mobile,
        hasTouch: mobile,
        colorScheme: mobile ? "dark" : "light",
      });
      page.setDefaultTimeout(15000);
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.route("**/*", (route) => {
        if (new URL(route.request().url()).origin === origin)
          return route.continue();
        errors.push("external request");
        return route.abort();
      });
      await page.goto(origin, { waitUntil: "networkidle" });
      const button = (name) => page.getByRole("button", { name, exact: true });
      const fits = async () =>
        assert.ok(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
      await fits();
      const theme = button("Chế độ tối");
      const background = () =>
        page
          .locator("body")
          .evaluate((el) => getComputedStyle(el).backgroundColor);
      assert.equal(await theme.getAttribute("aria-pressed"), String(mobile));
      const initial = await background();
      await theme.click();
      assert.notEqual(await background(), initial);
      await theme.click();
      assert.equal(await background(), initial);
      if (mobile) {
        assert.equal(
          await page.locator("html").getAttribute("data-theme"),
          "dark",
        );
        await button("URL").tap();
        await page.locator("textarea").fill("invalid");
        await button("Phân tích ngay").tap();
        const warning = page.getByRole("main").getByRole("alert");
        await warning.waitFor();
        assert.match(await warning.innerText(), /https:\/\//);
      }
      if (process.env.UI_CAPTURE)
        await page.screenshot({
          path: ".next/" + (mobile ? "mobile" : "desktop") + ".png",
          fullPage: true,
        });
      const input = mobile
        ? "https://example.invalid/"
        : "🔎 Hãy gửi mã OTP cho tôi. http://example.invalid/ <b>thử</b>";
      await page.locator("textarea").fill(input);
      const created = page.waitForResponse(
        (r) => r.request().method() === "POST" && r.status() === 202,
      );
      await page.keyboard.press("Tab");
      await page.keyboard.press("Tab");
      assert.ok(
        await button("Phân tích ngay").evaluate(
          (el) => el === document.activeElement,
        ),
      );
      await page.keyboard.press("Enter");
      const response = await created;
      const { id } = await response.json();
      const headers = {
        Authorization: await response.request().headerValue("authorization"),
      };
      const path = origin + "/api/v1/analyses/" + id;
      try {
        await page
          .getByRole("heading", { name: "Báo cáo phân tích" })
          .waitFor();
        await fits();
        assert.deepEqual(await page.locator(".steps li").allTextContents(), [
          "Đang chờ xử lý",
          "Đang phân tích",
          "Đã phân tích",
        ]);
        if (process.env.UI_CAPTURE)
          await page.screenshot({
            path: ".next/report-" + (mobile ? "mobile" : "desktop") + ".png",
            fullPage: true,
          });
        if (!mobile) {
          assert.ok(
            (await page.locator("mark").allTextContents()).includes(
              "gửi mã OTP",
            ),
          );
          assert.equal(await page.locator(".excerpt").textContent(), input);
          assert.equal(await page.locator(".excerpt b").count(), 0);
          await page.locator(".evidence").first().click();
          assert.equal(
            await page
              .locator(".evidence")
              .first()
              .getAttribute("aria-pressed"),
            "true",
          );
        } else assert.equal(await page.locator("mark").count(), 0);
        const downloading = page.waitForEvent("download");
        await button("Tải báo cáo TXT").click();
        const file = await downloading;
        const txt = await readFile(await file.path(), "utf8");
        assert.ok(txt.includes(await page.locator(".summary").innerText()));
        assert.ok(!txt.includes("example.invalid"));
        await button("Xóa dữ liệu").click();
        await page.locator("textarea").waitFor();
        assert.equal(await page.locator("textarea").inputValue(), "");
        assert.equal(
          (await page.request.get(path + "/report", { headers })).status(),
          404,
        );
        assert.deepEqual(errors, []);
      } finally {
        await page.request.delete(path, { headers });
      }
    },
  );
}

for (const mobile of [false, true]) {
  test(
    mobile
      ? "mobile screenshot file picker"
      : "desktop screenshot drag and drop",
    async (t) => {
      const browser = await chromium.launch(launchOptions);
      t.after(() => browser.close());
      const page = await browser.newPage({
        viewport: mobile
          ? { width: 360, height: 800 }
          : { width: 1366, height: 900 },
        hasTouch: mobile,
        isMobile: mobile,
      });
      const external = [];
      await page.route("**/*", (route) => {
        if (new URL(route.request().url()).origin === origin)
          return route.continue();
        external.push(route.request().resourceType());
        return route.abort();
      });
      await page.goto(origin);
      const button = (name) => page.getByRole("button", { name, exact: true });
      await button("Ảnh").click();
      const data = await readFile(
        new URL("../api/tests/fixtures/ocr-qr.png", import.meta.url),
      );
      if (mobile) {
        await page
          .locator("#screenshot")
          .setInputFiles({
            name: "demo.png",
            mimeType: "image/png",
            buffer: data,
          });
      } else {
        const transfer = await page.evaluateHandle(
          (bytes) => {
            const dt = new DataTransfer();
            dt.items.add(
              new File([new Uint8Array(bytes)], "demo.png", {
                type: "image/png",
              }),
            );
            return dt;
          },
          [...data],
        );
        await page
          .locator(".image-input")
          .dispatchEvent("drop", { dataTransfer: transfer });
      }
      const receipt = page.waitForResponse(
        (r) => r.request().method() === "POST" && r.status() === 202,
      );
      await button("Phân tích ngay").click();
      const response = await receipt;
      const { id } = await response.json();
      const headers = {
        Authorization: await response.request().headerValue("authorization"),
      };
      const path = origin + "/api/v1/analyses/" + id;
      try {
        await page
          .getByRole("heading", { name: "Chữ đọc từ ảnh (OCR)" })
          .waitFor();
        await page.getByRole("heading", { name: "Nội dung mã QR" }).waitFor();
        assert.ok(
          (await page.locator(".evidence").allInnerTexts()).some((x) =>
            x.includes("credential_request"),
          ),
        );
        assert.equal(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          true,
        );
        const download = page.waitForEvent("download");
        await button("Tải báo cáo TXT").click();
        const txt = await readFile(await (await download).path(), "utf8");
        assert.ok(txt.includes("Nguồn OCR") && txt.includes("Nguồn QR"));
        await button("Xóa dữ liệu").click();
        await page.locator("#screenshot").waitFor();
        assert.equal(
          (await page.request.get(path + "/report", { headers })).status(),
          404,
        );
        assert.deepEqual(external, []);
      } finally {
        await page.request.delete(path, { headers });
      }
    },
  );
}
