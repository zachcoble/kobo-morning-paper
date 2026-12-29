// Runs the sync Worker against a stand-in Kobo store. Run with: node --test tests/
import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "../sync/worker.js";

const BASE = "https://paper.example/word-word-word-0000";
const T = "x-kobo-synctoken";
const paper = (date) => ({ name: "Paper", keep_days: 30, paper: { date, title: "Paper", author: "Paper", description: "d", file: "p.kepub.epub", size: 9 } });
let list, store, asked;
const env = { ASSETS: { fetch: async (u) => String(u).startsWith(BASE) && list !== undefined ? new Response(typeof list === "string" ? list : JSON.stringify(list)) : new Response("", { status: 404 }) } };
globalThis.fetch = async (url, init) => { asked.push({ url, ...init }); return store(url, init); };
const call = (path, init = {}, base = BASE) => { asked = []; return worker.fetch(new Request(`${base}/${path}`, init), env); };
const sync = (token) => call("v1/library/sync?Filter=ALL", { headers: { authorization: "Bearer secret", "cf-connecting-ip": "1.2.3.4", ...(token ? { [T]: token } : {}) } });
const kobo = (books = [{ NewEntitlement: { mine: false } }], headers = {}) => () => new Response(JSON.stringify(books), { headers: { [T]: "kobo.next", ...headers } });

test("a new paper arrives once, next to Kobo's own books", async () => {
  list = paper("2026-12-29"); store = kobo(undefined, { "x-kobo-sync": "continue" });
  let r = await sync("kobo.first"), books = await r.json();
  assert.equal(books.length, 2);
  assert.equal(books[0].NewEntitlement.BookEntitlement.Id, "6b6f626f-6461-4000-8000-000020261229");
  assert.equal(r.headers.get("x-kobo-sync"), "continue");
  assert.equal(asked[0].headers.get(T), "kobo.first");
  assert.equal(asked[0].headers.get("authorization"), "Bearer secret");
  assert.equal(asked[0].headers.get("cf-connecting-ip"), null);
  r = await sync(r.headers.get(T)); books = await r.json();
  assert.equal(books.length, 1);
  assert.equal(asked[0].headers.get(T), "kobo.next");
});

test("only our own papers past keep_days are removed", async () => {
  store = kobo([]); let token;
  for (const d of ["2026-11-01", "2026-12-01", "2026-12-29"]) { list = paper(d); const r = await sync(token); token = r.headers.get(T); var books = await r.json(); }
  const gone = books.filter((b) => b.ChangedEntitlement);
  assert.deepEqual(gone.map((b) => [b.ChangedEntitlement.BookEntitlement.Id, b.ChangedEntitlement.BookEntitlement.IsRemoved]), [["6b6f626f-6461-4000-8000-000020261101", true]]);
  assert.deepEqual(JSON.parse(atob(token)).have, ["2026-12-01", "2026-12-29"]);
});

test("if Kobo is down or refuses, the paper still comes and Kobo's place is kept", async () => {
  list = paper("2026-12-29");
  for (const bad of [() => { throw new Error("down"); }, () => new Response("blocked", { status: 403 }), () => new Response("<html>")]) {
    store = bad;
    const r = await sync("kobo.first");
    assert.equal((await r.json()).length, 1);
    assert.equal(JSON.parse(atob(r.headers.get(T))).kobo, "kobo.first");
  }
});

test("an expired sign-in reaches the Kobo so it can sign in again", async () => {
  list = paper("2026-12-29"); store = () => new Response("{}", { status: 401 });
  assert.equal((await sync("kobo.first")).status, 401);
  assert.equal((await call("v1/initialization")).status, 401);
});

test("if our paper list is broken, Kobo's sync still works", async () => {
  store = kobo();
  for (const broken of ["not json", "{}", "null"]) { list = broken; const r = await sync("kobo.first"); assert.equal(r.status, 200); assert.equal((await r.json()).length, 1); }
});

test("a token left by the home server is understood", async () => {
  list = paper("2026-12-29"); store = kobo();
  await sync(btoa(JSON.stringify({ version: "1-1-0", data: { raw_kobo_store_token: "kobo.old" } })));
  assert.equal(asked[0].headers.get(T), "kobo.old");
});

test("start-up only changes the cover addresses", async () => {
  list = paper("2026-12-29"); store = () => new Response(JSON.stringify({ Resources: { library_sync: "https://storeapi.kobo.com/x", image_host: "a" } }), { headers: { "x-kobo-apitoken": "e30=" } });
  const r = await call("v1/initialization"), d = (await r.json()).Resources;
  assert.equal(d.library_sync, "https://storeapi.kobo.com/x");
  assert.ok(d.image_url_template.startsWith(BASE));
  assert.equal(r.headers.get("x-kobo-apitoken"), "e30=");
  store = () => { throw new Error("down"); };
  assert.equal((await call("v1/initialization")).headers.get("location"), "https://storeapi.kobo.com/v1/initialization");
});

test("everything else goes to Kobo, and only to Kobo", async () => {
  list = paper("2026-12-29"); store = () => new Response("{}");
  const g = await call("v1/user/profile?a=1");
  assert.deepEqual([g.status, g.headers.get("location"), asked.length], [307, "https://storeapi.kobo.com/v1/user/profile?a=1", 0]);
  await call("v1/auth/refresh", { method: "POST", body: "x" });
  assert.equal(asked[0].url, "https://storeapi.kobo.com/v1/auth/refresh");
  await call("//evil.example/v1", { method: "POST", body: "x" });
  assert.equal(new URL(asked[0].url).host, "storeapi.kobo.com");
  const c = await call("11111111-1111-1111-1111-111111111111/300/400/false/image.jpg");
  assert.ok(c.headers.get("location").startsWith("https://cdn.kobo.com/"));
  await call("v1/library/11111111-1111-1111-1111-111111111111", { method: "DELETE" });
  assert.equal(asked.length, 1);
});

test("our papers never reach Kobo's servers", async () => {
  list = paper("2026-12-29"); const id = "6b6f626f-6461-4000-8000-000020261229";
  assert.equal((await (await call(`v1/library/${id}/metadata`)).json())[0].DownloadUrls[0].Url, `${BASE}/p.kepub.epub`);
  assert.equal(asked.length, 0);
  assert.equal((await (await call(`v1/library/${id}/state`, { method: "PUT", body: "{}" })).json()).RequestResult, "Success");
  assert.equal((await call(`v1/library/${id}`, { method: "DELETE" })).status, 204);
  assert.equal(asked.length, 0);
});

test("a wrong key or plain http gets nothing", async () => {
  list = undefined; store = kobo();
  assert.equal((await sync()).status, 404);
  assert.equal(asked.length, 0);
  list = paper("2026-12-29");
  assert.equal((await call("v1/library/sync", {}, BASE.replace("https", "http"))).status, 403);
});
