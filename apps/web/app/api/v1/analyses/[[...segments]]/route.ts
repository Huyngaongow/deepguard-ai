const base = "/api/v1/analyses";
const id = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;
type Context = { params: Promise<{ segments?: string[] }> };
const failure = (status: number) =>
  new Response(null, { status, headers: { "Cache-Control": "no-store" } });

async function handle(request: Request, context: Context) {
  const { segments = [] } = await context.params;
  const [key, part] = segments;
  const method = request.method;
  const query = new URL(request.url).search;
  const imageUpload =
    method === "POST" && segments.length === 1 && key === "image";
  const valid =
    method === "POST"
      ? !segments.length || imageUpload
      : id.test(key ?? "") &&
        (segments.length === 1 ||
          (method === "GET" &&
            segments.length === 2 &&
            ["events", "report"].includes(part)));
  if (!valid || (query && !(part === "report" && query === "?download=true")))
    return failure(404);
  const headers = new Headers();
  for (const name of ["authorization", "idempotency-key", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const destination = new URL(
    [base, ...segments].join("/") + query,
    process.env.API_ORIGIN || "http://127.0.0.1:8000",
  );
  try {
    let body: Uint8Array<ArrayBuffer> | undefined;
    if (method === "POST") {
      if (!request.body) return failure(422);
      const reader = request.body.getReader();
      const buffer = new Uint8Array(imageUpload ? 4 * 1024 * 1024 : 65536);
      let size = 0;
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        if (size + value.length > buffer.length) {
          void reader.cancel();
          return failure(413);
        }
        buffer.set(value, size);
        size += value.length;
      }
      body = buffer.subarray(0, size);
    }
    const upstream = await fetch(destination, {
      method,
      headers,
      body,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(10000),
    });
    if (!upstream.ok) {
      await upstream.body?.cancel();
      return failure(upstream.status);
    }
    const out = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["content-type", "content-disposition"]) {
      const value = upstream.headers.get(name);
      if (value) out.set(name, value);
    }
    return new Response(upstream.body, {
      status: upstream.status,
      headers: out,
    });
  } catch {
    return failure(503);
  }
}
export { handle as POST, handle as GET, handle as DELETE };
