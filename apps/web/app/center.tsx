"use client";
import { useState, useEffect, useRef } from "react";
import {
  credentials,
  highlight,
  imageLimit,
  parseImageReport,
  type ImageReport,
  limits,
  parseReport,
  readStages,
  RequestFailure,
  send,
  stages,
  validate,
  type Kind,
  type Report,
  type Session,
  type Stage,
} from "./analysis";
import { Icon } from "./icons";

type Job = { session: Session; path: string; expires: number };
export function Theme() {
  const [dark, setDark] = useState<boolean>();
  useEffect(() => {
    const initial = matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = initial ? "dark" : "light";
    setDark(initial);
  }, []);
  return (
    <button
      className="theme"
      aria-label="Chế độ tối"
      aria-pressed={dark}
      onClick={() => {
        document.documentElement.dataset.theme = dark ? "light" : "dark";
        setDark(!dark);
      }}
    >
      <Icon name={dark ? "sun" : "moon"} />
    </button>
  );
}

function Results({ report, content }: { report: Report; content?: string }) {
  const [selected, setSelected] = useState<number | null>(null);
  const evidence = report.evidence;
  const spans =
    selected === null
      ? evidence.flatMap((item) => item.spans)
      : evidence[selected].spans;
  return (
    <>
      <p className="summary">{report.summary}</p>
      <h3>Việc nên làm</h3>
      <ol>
        {report.actions.map((action) => (
          <li key={action}>{action}</li>
        ))}
      </ol>
      {evidence.length > 0 && (
        <>
          <h3>Bằng chứng ({evidence.length})</h3>
          {content !== undefined && (
            <div className="excerpt">
              {highlight(content, spans).map(({ text, marked }, i) =>
                marked ? <mark key={i}>{text}</mark> : text,
              )}
            </div>
          )}
          {content !== undefined && (
            <p>Chọn một dấu hiệu để xem vị trí. Chọn lại để xem tất cả.</p>
          )}
          {evidence.map((item, i) =>
            content === undefined ? (
              <p className="evidence" key={i}>
                {item.explanation}
                <small>
                  {item.source} · {item.code} · Vị trí{" "}
                  {item.spans.map((s) => s.start + 1 + "–" + s.end).join(", ")}{" "}
                  trong nội dung trích xuất
                </small>
              </p>
            ) : (
              <button
                className="evidence"
                key={i}
                aria-pressed={selected === i}
                onClick={() => setSelected(i === selected ? null : i)}
              >
                {item.explanation}
                <small>
                  {item.source} · {item.code} · Vị trí{" "}
                  {item.spans.map((s) => s.start + 1 + "–" + s.end).join(", ")}
                </small>
              </button>
            ),
          )}
        </>
      )}
      <h3>Giới hạn của báo cáo</h3>
      <ul>
        <li>Số liên kết khác nhau đã kiểm tra: {report.links_checked}</li>
        {report.limitations.map((limit) => (
          <li key={limit}>{limit}</li>
        ))}
      </ul>
    </>
  );
}

export default function Center() {
  const [kind, setKind] = useState<Kind | "image">("text");
  const [file, setFile] = useState<File>();
  const [imageReport, setImageReport] = useState<ImageReport>();
  const [content, setContent] = useState("");
  const [job, setJob] = useState<Job>();
  const [history, setHistory] = useState<Stage[]>([]);
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState("");
  const active = useRef<AbortController | null>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const panel = useRef<HTMLElement>(null);
  const count = Array.from(content).length;
  const last = history.at(-1);

  function chooseImage(next?: File) {
    const valid =
      next &&
      ["image/png", "image/jpeg"].includes(next.type) &&
      next.size > 0 &&
      next.size <= imageLimit;
    setFile(valid ? next : undefined);
    setError(next && !valid ? "Chọn ảnh PNG hoặc JPEG tối đa 4 MiB." : "");
    setNotice("");
  }

  function clear(message: string) {
    active.current?.abort();
    setContent("");
    setFile(undefined);
    setImageReport(undefined);
    setJob(undefined);
    setReport(undefined);
    setHistory([]);
    setBusy("");
    setError("");
    setNotice(message);
    requestAnimationFrame(() => field.current?.focus());
  }
  useEffect(() => () => active.current?.abort(), []);
  useEffect(() => {
    if (!job?.expires) return;
    const timer = setTimeout(
      () => clear("Đã hết thời hạn truy cập. Nội dung trên trang đã được xóa."),
      Math.max(0, job.expires - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [job]);

  async function run(action: "track" | "delete" | "download") {
    setNotice("");
    setError("");
    if (!job) {
      const warning =
        kind === "image"
          ? file
            ? ""
            : "Hãy chọn ảnh để phân tích."
          : validate(kind, content);
      if (warning) {
        setError(warning);
        field.current?.focus();
        return;
      }
    }
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    const signal = controller.signal;
    setBusy(action);
    try {
      let current = job ?? { session: credentials(), path: "", expires: 0 };
      const { session } = current;
      if (action === "delete") {
        await send(session, current.path, signal, "DELETE");
        clear("Đã xóa yêu cầu và kết quả phân tích.");
        return;
      }
      if (action === "download") {
        const result = await send(
          session,
          current.path + "/report?download=true",
          signal,
        );
        if (!result.headers.get("Content-Type")?.startsWith("text/plain"))
          throw new Error();
        const blob = await result.blob();
        signal.throwIfAborted();
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "deepguard-report.txt";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 30000);
        return;
      }
      if (!current.path) {
        setJob(current);
        const receipt = await (
          await send(
            session,
            kind === "image" ? "/image" : "",
            signal,
            "POST",
            kind === "image" ? file : { kind, content },
          )
        ).json();
        signal.throwIfAborted();
        const expires = Date.parse(receipt.expires_at);
        if (!/^[0-9a-f-]{36}$/.test(receipt.id) || !Number.isFinite(expires))
          throw new Error();
        setFile(undefined);
        current = { session, path: "/" + receipt.id, expires };
        setJob(current);
      }
      panel.current?.focus();
      for (let i = 0; i < 60; i++) {
        const events = readStages(
          await (await send(session, current.path + "/events", signal)).json(),
        );
        signal.throwIfAborted();
        setHistory(events);
        if (events.at(-1) === "completed") {
          const data = await (
            await send(session, current.path + "/report", signal)
          ).json();
          signal.throwIfAborted();
          if (kind === "image") setImageReport(parseImageReport(data.report));
          else setReport(parseReport(data.report, count));
          return;
        }
        if (["failed", "cancelled"].includes(events.at(-1)!)) return;
        await new Promise((resolve) => setTimeout(resolve, 1500));
        signal.throwIfAborted();
      }
      setError("Yêu cầu vẫn đang chờ. Hãy kiểm tra lại tiến độ.");
    } catch (e) {
      if (signal.aborted) return;
      if (e instanceof RequestFailure && e.status === 404) {
        clear(e.message);
        return;
      }
      if (
        e instanceof RequestFailure &&
        [413, 415, 422].includes(e.status) &&
        !job?.path
      )
        setJob(undefined);
      setError(
        e instanceof RequestFailure
          ? e.message
          : "Không thể hoàn tất thao tác. Hãy thử lại.",
      );
    } finally {
      if (!signal.aborted) setBusy("");
    }
  }

  return (
    <section
      className="panel"
      tabIndex={-1}
      ref={panel}
      aria-label="Trung tâm phân tích"
    >
      {!job ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void run("track");
          }}
        >
          <div className="row">
            <h2>Trung tâm phân tích</h2>
            <div className="tabs">
              {(["text", "url", "image"] as const).map((type) => (
                <button
                  type="button"
                  key={type}
                  aria-pressed={kind === type}
                  onClick={() => {
                    setKind(type);
                    setError("");
                    field.current?.focus();
                  }}
                >
                  <Icon name={type} />
                  {type === "text" ? "Văn bản" : type === "url" ? "URL" : "Ảnh"}
                </button>
              ))}
            </div>
          </div>
          {kind === "image" ? (
            <div
              className="image-input"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                chooseImage(e.dataTransfer.files[0]);
              }}
            >
              <label htmlFor="screenshot">
                Chọn hoặc kéo thả ảnh chụp màn hình
              </label>
              <input
                type="file"
                id="screenshot"
                accept="image/png,image/jpeg"
                aria-describedby="image-hint"
                onChange={(e) => chooseImage(e.target.files?.[0])}
              />
              <small id="image-hint">
                PNG hoặc JPEG · tối đa 4 MiB, 4 triệu điểm ảnh và 4096 px mỗi
                chiều.
              </small>
              {file && <p>Ảnh đã chọn: {file.name}</p>}
            </div>
          ) : (
            <>
              <label htmlFor="content">
                {kind === "text"
                  ? "Nội dung cần kiểm tra"
                  : "Địa chỉ cần kiểm tra"}
              </label>
              <div className="input">
                <textarea
                  id="content"
                  ref={field}
                  spellCheck={false}
                  autoComplete="off"
                  autoCapitalize="off"
                  inputMode={kind === "url" ? "url" : "text"}
                  aria-describedby="hint limit"
                  rows={kind === "text" ? 4 : 2}
                  placeholder={
                    kind === "text"
                      ? "Dán tin nhắn, email hoặc nội dung đáng ngờ vào đây…"
                      : "https://example.invalid/…"
                  }
                  value={content}
                  onChange={(e) => {
                    setContent(e.target.value);
                    setError("");
                    setNotice("");
                  }}
                />
                <div className="row">
                  {content && (
                    <button
                      className="reset"
                      type="button"
                      onClick={() => clear("")}
                    >
                      Xóa nội dung
                    </button>
                  )}
                  <span
                    id="limit"
                    className={count > limits[kind] ? "error" : ""}
                  >
                    {count.toLocaleString("vi-VN")} /{" "}
                    {limits[kind].toLocaleString("vi-VN")}
                  </span>
                </div>
              </div>
            </>
          )}
          <div className="row submit">
            <div id="hint">
              <Icon name="lock" />
              <div>
                Chỉ dùng dữ liệu thử nghiệm.
                <small>Phiên có hiệu lực 15 phút. Không mở liên kết.</small>
              </div>
            </div>
            <button className="primary">
              <Icon name="scan" />
              Phân tích ngay
            </button>
          </div>
        </form>
      ) : (
        <>
          <h2>
            {report || imageReport
              ? "Báo cáo phân tích"
              : "Tiến trình phân tích"}
          </h2>
          <div role="status">
            {history.length ? (
              <ol className="steps">
                {history.map((s, i) => (
                  <li key={i}>{stages[s]}</li>
                ))}
              </ol>
            ) : busy ? (
              "Đang gửi…"
            ) : (
              "Chưa xác nhận được yêu cầu."
            )}
            {last === "completed" &&
              !report &&
              !imageReport &&
              busy &&
              "Đang lấy báo cáo…"}
            {(report || imageReport) && "Đã có báo cáo."}
          </div>
          {report && <Results content={content} report={report} />}
          {imageReport && (
            <>
              <ul>
                {imageReport.notices.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
              {imageReport.sections.map((s, i) => (
                <section key={i}>
                  <h3>
                    {s.source === "OCR"
                      ? "Chữ đọc từ ảnh (OCR)"
                      : "Nội dung mã QR"}
                  </h3>
                  <Results report={s.report} />
                </section>
              ))}
            </>
          )}
          <p>
            Tải lại trang sẽ mất quyền truy cập.{" "}
            {job.expires > 0 &&
              "Phiên hết hạn lúc " +
                new Date(job.expires).toLocaleTimeString("vi-VN") +
                "."}
          </p>
          <div className="actions">
            {(report || imageReport) && (
              <button
                className="primary"
                disabled={!!busy}
                onClick={() => run("download")}
              >
                <Icon name="download" />
                Tải báo cáo TXT
              </button>
            )}
            {!report &&
              !imageReport &&
              !busy &&
              last !== "failed" &&
              last !== "cancelled" && (
                <button className="primary" onClick={() => run("track")}>
                  Thử lại
                </button>
              )}
            {job.path ? (
              <button
                disabled={busy === "delete" || busy === "download"}
                onClick={() => run("delete")}
              >
                {busy === "delete" ? "Đang xóa…" : "Xóa dữ liệu"}
              </button>
            ) : null}
            {!busy && (
              <button
                onClick={() =>
                  clear(
                    "Đã làm trống trang. Dữ liệu đã gửi vẫn có thể còn trên máy chủ đến hết hạn.",
                  )
                }
              >
                Lượt mới
              </button>
            )}
          </div>
        </>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div role="status">{notice}</div>
    </section>
  );
}
