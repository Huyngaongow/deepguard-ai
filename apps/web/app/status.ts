export async function probe(path: "/health" | "/ready", request = fetch) {
  try {
    const response = await request(
      new URL(path, process.env.API_ORIGIN || "http://127.0.0.1:8000"),
      {
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(5000),
      },
    );
    return (
      response.status === 200 &&
      (await response.json()).status === (path === "/health" ? "ok" : "ready")
    );
  } catch {
    return false;
  }
}
