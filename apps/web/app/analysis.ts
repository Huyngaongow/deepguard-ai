export type Kind = "text" | "url";
export const imageLimit = 4 * 1024 * 1024;
export const limits = { text: 10000, url: 2083 };
export function validate(kind: Kind, value: string) {
  if (
    !value.trim() ||
    value.includes("\0") ||
    Array.from(value).length > limits[kind]
  )
    return "Hãy nhập nội dung hợp lệ trong giới hạn ký tự.";
  if (kind === "url") {
    const error =
      "Nhập một địa chỉ bắt đầu bằng http:// hoặc https://, không chứa khoảng trắng hay thông tin đăng nhập.";
    if (!/^https?:\/\/[^\s/\\?#]+/i.test(value) || /\s|\\/.test(value))
      return error;
    try {
      const url = new URL(value);
      if (url.username || url.password) return error;
    } catch {
      return error;
    }
  }
  return "";
}
type Span = { start: number; end: number };
export type Report = {
  summary: string;
  actions: string[];
  limitations: string[];
  links_checked: number;
  evidence: {
    source: string;
    code: string;
    explanation: string;
    spans: Span[];
  }[];
};
export function parseReport(value: unknown, length: number): Report {
  const strings = (items: unknown) =>
    Array.isArray(items) &&
    items.length > 0 &&
    items.every((x) => typeof x === "string");
  const data = value as Report & { offset_unit: string };
  if (
    !data ||
    data.offset_unit !== "unicode_code_point" ||
    typeof data.summary !== "string" ||
    !strings(data.actions) ||
    !strings(data.limitations) ||
    !Number.isInteger(data.links_checked) ||
    data.links_checked < 0 ||
    !Array.isArray(data.evidence) ||
    !data.evidence.every(
      (e) =>
        e &&
        [e.source, e.code, e.explanation].every((x) => typeof x === "string") &&
        Array.isArray(e.spans) &&
        e.spans.length &&
        e.spans.every(
          (s: Span) =>
            s &&
            Number.isInteger(s.start) &&
            Number.isInteger(s.end) &&
            s.start >= 0 &&
            s.start < s.end &&
            s.end <= length,
        ),
    )
  )
    throw new Error();
  return data;
}
export type ImageReport = {
  kind: "image";
  sections: { source: "OCR" | "QR"; length: number; report: Report }[];
  notices: string[];
};
export function parseImageReport(raw: unknown): ImageReport {
  const value = raw as ImageReport;
  if (
    value?.kind !== "image" ||
    !Array.isArray(value.sections) ||
    value.sections.length > 9 ||
    !Array.isArray(value.notices) ||
    !value.notices.every((n) => typeof n === "string")
  )
    throw new Error();
  for (const section of value.sections) {
    if (
      !section ||
      !["OCR", "QR"].includes(section.source) ||
      !Number.isInteger(section.length) ||
      section.length < 1 ||
      section.length > 10000
    )
      throw new Error();
    parseReport(section.report, section.length);
  }
  return value;
}
export function highlight(content: string, spans: Span[]) {
  const chars = Array.from(content);
  const parts: { text: string; marked: boolean }[] = [];
  let cursor = 0;
  function append(end: number, marked: boolean) {
    if (end > cursor) {
      parts.push({ text: chars.slice(cursor, end).join(""), marked });
      cursor = end;
    }
  }
  for (const span of [...spans].sort((a, b) => a.start - b.start)) {
    append(span.start, false);
    append(span.end, true);
  }
  append(chars.length, false);
  return parts;
}
export const stages = {
  queued: "Đang chờ xử lý",
  running: "Đang phân tích",
  completed: "Đã phân tích",
  failed: "Phân tích thất bại",
  cancelled: "Đã hủy",
};
export type Stage = keyof typeof stages;
export function readStages(events: unknown): Stage[] {
  if (
    !Array.isArray(events) ||
    !events.length ||
    !events.every(
      (e) => typeof e?.status === "string" && Object.hasOwn(stages, e.status),
    )
  )
    throw new Error();
  return events.map((e) => e.status);
}
export function credentials() {
  const token = Array.from(crypto.getRandomValues(new Uint8Array(32)), (x) =>
    x.toString(16).padStart(2, "0"),
  ).join("");
  return {
    Authorization: "Bearer " + token,
    "Idempotency-Key": crypto.randomUUID(),
  };
}
export type Session = ReturnType<typeof credentials>;
export class RequestFailure extends Error {
  status: number;
  constructor(status: number) {
    const errors: Record<number, string> = {
      401: "Phiên không hợp lệ.",
      404: "Yêu cầu đã hết hạn hoặc đã bị xóa.",
      409: "Nội dung đã thay đổi. Hãy tạo lượt mới.",
      413: "Nội dung vượt quá giới hạn gửi.",
      415: "Hãy chọn ảnh PNG hoặc JPEG.",
      422: "Dữ liệu không hợp lệ. Hãy kiểm tra nội dung, định dạng và kích thước ảnh.",
      429: "Quá nhiều yêu cầu. Vui lòng chờ một phút rồi thử lại.",
    };
    super(errors[status] ?? "Chưa thể kết nối dịch vụ. Hãy thử lại.");
    this.status = status;
  }
}
export async function send(
  session: Session,
  path: string,
  signal: AbortSignal,
  method = "GET",
  input?: { kind: Kind; content: string } | File,
) {
  const response = await fetch("/api/v1/analyses" + path, {
    method,
    headers: input
      ? {
          ...session,
          "Content-Type":
            input instanceof File ? input.type : "application/json",
        }
      : { Authorization: session.Authorization },
    body: input instanceof File ? input : JSON.stringify(input),
    signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
    cache: "no-store",
    redirect: "error",
    credentials: "omit",
  });
  if (!response.ok) throw new RequestFailure(response.status);
  return response;
}
