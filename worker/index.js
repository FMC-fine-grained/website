// Cloudflare Worker for the website (site/ is served as static assets through the ASSETS binding).
// Why a script at all: static assets were answered with a full 200 even when the browser asked for a byte range,
// and Safari / iOS will not play a <video> without 206 range responses. This adds Range support; everything else
// is passed through unchanged.
export default {
  async fetch(request, env) {
    const res = await env.ASSETS.fetch(request);
    const range = request.headers.get("Range");
    if (res.status !== 200 || !/^(video|audio)\//.test(res.headers.get("Content-Type") || "")) return res;
    const headers = new Headers(res.headers);
    headers.set("Accept-Ranges", "bytes");
    const m = range && /^bytes=(\d*)-(\d*)$/.exec(range.trim());
    if (!m || (m[1] === "" && m[2] === "")) return new Response(res.body, { status: 200, headers });
    const buf = await res.arrayBuffer();
    const size = buf.byteLength;
    let start, end;
    if (m[1] === "") { start = Math.max(0, size - Number(m[2])); end = size - 1; }
    else { start = Number(m[1]); end = m[2] === "" ? size - 1 : Math.min(Number(m[2]), size - 1); }
    if (start >= size || start > end) {
      headers.set("Content-Range", `bytes */${size}`);
      return new Response(null, { status: 416, headers });
    }
    headers.set("Content-Range", `bytes ${start}-${end}/${size}`);
    headers.set("Content-Length", String(end - start + 1));
    return new Response(buf.slice(start, end + 1), { status: 206, headers });
  },
};
