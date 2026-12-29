// Makes the Kobo's own "Sync now" button deliver the paper. It answers only for papers this project made and
// leaves everything else to Kobo: most requests are sent straight to Kobo without coming through here.
// It never logs or stores anything.
const STORE = "https://storeapi.kobo.com";
const COVERS = "https://cdn.kobo.com/book-images";
const TOKEN = "x-kobo-synctoken";
const DAY = 86400000;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const [, key, ...rest] = url.pathname.split("/");
    const path = rest.join("/");
    const local = ["localhost", "127.0.0.1"].includes(url.hostname);
    if (url.protocol !== "https:" && !local) return new Response("Use https", { status: 403 });
    if (!/^[a-z0-9-]{12,}$/.test(key)) return new Response("Not found", { status: 404 });
    const base = `${url.origin}/${key}`;
    const papers = await env.ASSETS.fetch(`${base}/papers.json`);
    if (!papers.ok) return new Response("Not found", { status: 404 }); // wrong key
    const store = (local && env.TEST_STORE) || STORE;
    const toKobo = `${store}/${path}${url.search}`;
    let list = null;
    try {
      const found = await papers.json();
      if (/^\d{4}-\d\d-\d\d$/.test(found.paper.date) && found.keep_days > 0) list = found;
    } catch {} // a broken list must not break the Kobo's normal sync
    try {
      if (path === "v1/library/sync") return await sync(request, toKobo, base, list);
      if (path === "v1/initialization") return await start(request, toKobo, base);
      const book = path.match(/^v1\/library\/([0-9a-f-]{36})(\/metadata|\/state)?$/);
      if (book && isOurs(book[1])) return await ours(request, book[1], book[2], base, list);
      const image = path.match(/^([^/]+)\/(\d+)\/(\d+)\/(?:[^/]*\/)?[^/]+\/image\.jpg$/);
      if (image) {
        if (isOurs(image[1])) return await env.ASSETS.fetch(`${base}/cover.jpg`);
        return Response.redirect(`${COVERS}/${image[1]}/${image[2]}/${image[3]}/false/image.jpg`, 307);
      }
    } catch {} // fall through: let Kobo answer
    // the Kobo turns redirected POSTs into GETs, so only GETs can be sent straight to Kobo
    if (request.method === "GET") return Response.redirect(toKobo, 307);
    return ask(request, toKobo);
  },
};

function ask(request, url, token) {
  const headers = new Headers(request.headers);
  for (const h of [...headers.keys()]) if (/^(host$|cf-|x-forwarded-|x-real-ip$)/.test(h)) headers.delete(h);
  if (token !== undefined) token ? headers.set(TOKEN, token) : headers.delete(TOKEN);
  const body = ["GET", "HEAD"].includes(request.method) ? undefined : request.body;
  return fetch(url, { method: request.method, headers, body, redirect: "manual", signal: AbortSignal.timeout(20000) });
}

// The ID says which day's paper it is, so ours can never be confused with a real book.
const idFor = (date) => `6b6f626f-6461-4000-8000-0000${date.replaceAll("-", "")}`;
const isOurs = (id) => /^6b6f626f-6461-4000-8000-0000\d{8}$/.test(id);

// The Kobo hands back whatever token the last sync gave it. Ours holds Kobo's own token plus the dates it has.
function openToken(raw) {
  if (!raw || raw.includes(".")) return { kobo: raw || "", have: [] };
  try {
    const t = JSON.parse(atob(raw));
    if (t.data) return { kobo: t.data.raw_kobo_store_token || "", have: [] }; // left by a Calibre-Web server
    return { kobo: String(t.kobo || ""), have: (t.have || []).filter((d) => /^\d{4}-\d\d-\d\d$/.test(d)) };
  } catch {
    return { kobo: "", have: [] };
  }
}

async function sync(request, toKobo, base, list) {
  const token = openToken(request.headers.get(TOKEN));
  const send = [];
  let have = token.have;
  if (list) {
    const { paper, keep_days } = list;
    if (!have.includes(paper.date)) {
      send.push({ NewEntitlement: entitlement(paper, base, false) });
      have = [...have, paper.date];
    }
    const oldest = new Date(Date.parse(paper.date) - keep_days * DAY).toISOString().slice(0, 10);
    for (const date of have.filter((d) => d < oldest))
      send.push({ ChangedEntitlement: entitlement({ ...paper, date, title: `${list.name}: ${date}` }, base, true) });
    have = have.filter((d) => d >= oldest);
  }
  const headers = new Headers({ "content-type": "application/json; charset=utf-8" });
  let theirs = "[]";
  let kobo = token.kobo;
  try {
    const r = await ask(request, toKobo, token.kobo);
    if (r.status === 401) return r; // signed out: the Kobo must see this so it can sign in again
    const text = (await r.text()).trim();
    if (r.ok && text.startsWith("[") && text.endsWith("]")) {
      theirs = text;
      kobo = r.headers.get(TOKEN) || kobo;
      for (const h of ["x-kobo-sync", "x-kobo-sync-mode", "x-kobo-recent-reads"])
        if (r.headers.get(h)) headers.set(h, r.headers.get(h));
    }
  } catch {} // Kobo can't be reached: still deliver the paper, and keep Kobo's token for next time
  headers.set(TOKEN, btoa(JSON.stringify({ kobo, have })));
  const mine = JSON.stringify(send).slice(1, -1);
  const rest = theirs.slice(1, -1).trim(); // joined as text: big libraries stay cheap to pass on
  return new Response(`[${mine}${mine && rest ? "," : ""}${rest}]`, { headers });
}

// Kobo's start-up answer lists its addresses. Only the cover addresses change.
async function start(request, toKobo, base) {
  const r = await ask(request, toKobo);
  if (r.status === 401) return r;
  const text = await r.text();
  const data = r.ok ? JSON.parse(text) : null;
  if (!data?.Resources) {
    const headers = new Headers(r.headers);
    for (const h of ["content-encoding", "content-length", "transfer-encoding"]) headers.delete(h);
    return new Response(text, { status: r.status, headers });
  }
  data.Resources.image_host = new URL(base).origin;
  data.Resources.image_url_template = `${base}/{ImageId}/{width}/{height}/false/image.jpg`;
  data.Resources.image_url_quality_template = `${base}/{ImageId}/{width}/{height}/{Quality}/isGreyscale/image.jpg`;
  const headers = { "content-type": "application/json; charset=utf-8" };
  const api = r.headers.get("x-kobo-apitoken");
  if (api) headers["x-kobo-apitoken"] = api;
  return new Response(JSON.stringify(data), { headers });
}

async function ours(request, id, what, base, list) {
  if (what === "/metadata" && list) {
    const d = id.slice(-8);
    const date = `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}`;
    if (date !== list.paper.date) return new Response("Not found", { status: 404 });
    return Response.json([details(list.paper, base)]);
  }
  if (what === "/state" && request.method === "PUT") {
    const done = { Result: "Success" };
    return Response.json({
      RequestResult: "Success",
      UpdateResults: [{ EntitlementId: id, CurrentBookmarkResult: done, StatisticsResult: done, StatusInfoResult: done }],
    });
  }
  if (what === "/state") return Response.json([]);
  if (request.method === "DELETE") return new Response(null, { status: 204 });
  return new Response("Not found", { status: 404 });
}

function entitlement(paper, base, removed) {
  const id = idFor(paper.date);
  const now = new Date().toISOString().slice(0, 19) + "Z";
  return {
    BookEntitlement: {
      Accessibility: "Full", ActivePeriod: { From: now }, Created: `${paper.date}T00:00:00Z`, CrossRevisionId: id, Id: id,
      IsRemoved: removed, IsHiddenFromArchive: false, IsLocked: false, LastModified: now, OriginCategory: "Imported",
      RevisionId: id, Status: "Active",
    },
    BookMetadata: details(paper, base),
  };
}

function details(paper, base) {
  const id = idFor(paper.date);
  const none = "00000000-0000-0000-0000-000000000001";
  return {
    Categories: [none], Genre: none, CoverImageId: id, CrossRevisionId: id, EntitlementId: id, RevisionId: id, WorkId: id,
    CurrentDisplayPrice: { CurrencyCode: "USD", TotalAmount: 0 }, CurrentLoveDisplayPrice: { TotalAmount: 0 },
    Title: paper.title, Description: paper.description, Language: "en", PublicationDate: `${paper.date}T00:00:00Z`,
    Publisher: { Imprint: "", Name: paper.author }, Contributors: [paper.author], ContributorRoles: [{ Name: paper.author }],
    DownloadUrls: [{ Format: "KEPUB", Size: paper.size, Url: `${base}/${paper.file}`, Platform: "Generic", DrmType: "None" }],
    ExternalIds: [], IsEligibleForKoboLove: false, IsInternetArchive: false, IsPreOrder: false, IsSocialEnabled: true,
    PhoneticPronunciations: {},
  };
}
