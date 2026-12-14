export default {
  async fetch(request, env) {
    const publicUrl = new URL(request.url);
    if (publicUrl.hostname !== env.XUONG_PUBLIC_HOST) {
      return new Response("Not found", { status: 404 });
    }
    if (publicUrl.protocol !== "https:") {
      publicUrl.protocol = "https:";
      return Response.redirect(publicUrl, 308);
    }

    const target = new URL("http://localhost:8010");
    target.pathname = publicUrl.pathname;
    target.search = publicUrl.search;
    const headers = new Headers(request.headers);
    headers.delete("host");
    headers.delete("forwarded");
    headers.delete("x-forwarded-host");
    headers.delete("x-forwarded-proto");
    headers.set("x-xuong-external-host", publicUrl.hostname);
    headers.set("x-xuong-external-proto", "https");

    const upstreamRequest = new Request(target, {
      method: request.method,
      headers,
      body: request.body,
      duplex: "half",
      redirect: "manual",
    });
    return env.XUONG_ORIGIN.fetch(upstreamRequest);
  },
};
