// 二十五史人物品评·众评投票服务（Cloudflare Worker + D1）
// 接口：
//   GET  /login?return=URL      跳转 GitHub 登录；登录后回到 URL，令牌放在 #vt=
//   GET  /callback              GitHub OAuth 回调
//   GET  /me                    （带令牌）当前用户
//   GET  /tally?id=编号         公开：各品评票数，及（带令牌时）本人所投
//   GET  /votes?id=编号         公开：逐票明细（GitHub 账号、所投、时间）
//   POST /vote {id, choice}     （带令牌）投票；choice 为空则撤票
//   GET  /export                公开：全部人物的票数汇总（每日回写仓库用）
// 环境：DB（D1）、GH_CLIENT_ID、GH_CLIENT_SECRET、SESSION_SECRET、SITE_ORIGINS、OPEN_URL、MIN_ACCOUNT_DAYS

const CHOICES = ["君子", "普通", "小人", "恶贼"];
const enc = new TextEncoder();

const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const b64uStr = (s) => b64u(enc.encode(s));
const unb64u = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0)));

async function hmac(secret, data) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(await crypto.subtle.sign("HMAC", key, enc.encode(data)));
}
async function sign(env, obj) {
  const body = b64uStr(JSON.stringify(obj));
  return body + "." + (await hmac(env.SESSION_SECRET, body));
}
async function unsign(env, tok) {
  if (!tok || !tok.includes(".")) return null;
  const [body, mac] = tok.split(".");
  if ((await hmac(env.SESSION_SECRET, body)) !== mac) return null;
  const obj = JSON.parse(unb64u(body));
  if (obj.exp && obj.exp < Date.now() / 1000) return null;
  return obj;
}

function origins(env) {
  return (env.SITE_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
}
function cors(req, env) {
  const o = req.headers.get("Origin") || "";
  return {
    "Access-Control-Allow-Origin": origins(env).includes(o) ? o : "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Authorization,Content-Type",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}
const json = (req, env, data, status = 200, extra = {}) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...cors(req, env), ...extra } });

async function user(req, env) {
  const h = req.headers.get("Authorization") || "";
  return h.startsWith("Bearer ") ? unsign(env, h.slice(7)) : null;
}

let OPEN = null, OPEN_AT = 0;
async function openIds(env) {
  if (!OPEN || Date.now() - OPEN_AT > 3600e3) {
    const r = await fetch(env.OPEN_URL, { cf: { cacheTtl: 3600 } });
    if (r.ok) { OPEN = new Set(await r.json()); OPEN_AT = Date.now(); }
  }
  return OPEN || new Set();
}

async function tally(env, pid) {
  const { results } = await env.DB.prepare("SELECT choice, COUNT(*) AS n FROM votes WHERE pid = ? GROUP BY choice").bind(pid).all();
  const c = Object.fromEntries(CHOICES.map((k) => [k, 0]));
  for (const r of results) if (r.choice in c) c[r.choice] = r.n;
  return c;
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const p = url.pathname;
    if (req.method === "OPTIONS") return new Response(null, { headers: cors(req, env) });
    try {
      if (p === "/login") {
        const ret = url.searchParams.get("return") || "";
        if (!origins(env).some((o) => ret.startsWith(o + "/"))) return new Response("非本站地址", { status: 400 });
        const state = await sign(env, { r: ret, exp: Math.floor(Date.now() / 1000) + 600 });
        const gh = new URL("https://github.com/login/oauth/authorize");
        gh.searchParams.set("client_id", env.GH_CLIENT_ID);
        gh.searchParams.set("redirect_uri", url.origin + "/callback");
        gh.searchParams.set("state", state);
        gh.searchParams.set("allow_signup", "true");
        return Response.redirect(gh.toString(), 302);
      }
      if (p === "/callback") {
        const st = await unsign(env, url.searchParams.get("state"));
        if (!st) return new Response("登录已过期，请重试", { status: 400 });
        const tr = await fetch("https://github.com/login/oauth/access_token", {
          method: "POST",
          headers: { Accept: "application/json", "Content-Type": "application/json" },
          body: JSON.stringify({ client_id: env.GH_CLIENT_ID, client_secret: env.GH_CLIENT_SECRET, code: url.searchParams.get("code") }),
        });
        const t = await tr.json();
        if (!t.access_token) return new Response("GitHub 登录失败", { status: 400 });
        const ur = await fetch("https://api.github.com/user", { headers: { Authorization: "Bearer " + t.access_token, "User-Agent": "25history-vote" } });
        const u = await ur.json();
        if (!u.id) return new Response("无法读取 GitHub 账号", { status: 400 });
        const age = (Date.now() - Date.parse(u.created_at)) / 86400e3;
        const ok = age >= Number(env.MIN_ACCOUNT_DAYS || 30);
        const tok = await sign(env, { u: u.id, l: u.login, ok, exp: Math.floor(Date.now() / 1000) + 180 * 86400 });
        return Response.redirect(st.r.split("#")[0] + "#vt=" + tok, 302);
      }
      if (p === "/me") {
        const u = await user(req, env);
        return json(req, env, u ? { login: u.l, ok: u.ok } : null);
      }
      if (p === "/tally") {
        const pid = url.searchParams.get("id") || "";
        const c = await tally(env, pid);
        const u = await user(req, env);
        let mine = null;
        if (u) {
          const r = await env.DB.prepare("SELECT choice FROM votes WHERE pid = ? AND uid = ?").bind(pid, u.u).first();
          mine = r ? r.choice : null;
        }
        return json(req, env, { id: pid, counts: c, total: Object.values(c).reduce((a, b) => a + b, 0), mine, open: (await openIds(env)).has(pid) });
      }
      if (p === "/votes") {
        const pid = url.searchParams.get("id") || "";
        const { results } = await env.DB.prepare("SELECT login, choice, ts FROM votes WHERE pid = ? ORDER BY ts").bind(pid).all();
        return json(req, env, results);
      }
      if (p === "/vote" && req.method === "POST") {
        const u = await user(req, env);
        if (!u) return json(req, env, { error: "请先用 GitHub 登录" }, 401);
        if (!u.ok) return json(req, env, { error: `GitHub 账号注册不足 ${env.MIN_ACCOUNT_DAYS || 30} 天，暂不能投票` }, 403);
        const { id, choice } = await req.json();
        if (!(await openIds(env)).has(id)) return json(req, env, { error: "此人品评已锁定（史有明文），不开放投票" }, 403);
        if (choice) {
          if (!CHOICES.includes(choice)) return json(req, env, { error: "选项不合法" }, 400);
          await env.DB.prepare("INSERT INTO votes (pid, uid, login, choice, ts) VALUES (?, ?, ?, ?, ?) ON CONFLICT(pid, uid) DO UPDATE SET choice = excluded.choice, login = excluded.login, ts = excluded.ts")
            .bind(id, u.u, u.l, choice, new Date().toISOString()).run();
        } else {
          await env.DB.prepare("DELETE FROM votes WHERE pid = ? AND uid = ?").bind(id, u.u).run();
        }
        const c = await tally(env, id);
        return json(req, env, { id, counts: c, total: Object.values(c).reduce((a, b) => a + b, 0), mine: choice || null, open: true });
      }
      if (p === "/export") {
        const { results } = await env.DB.prepare("SELECT pid, choice, COUNT(*) AS n FROM votes GROUP BY pid, choice").all();
        const out = {};
        for (const r of results) (out[r.pid] ||= Object.fromEntries(CHOICES.map((k) => [k, 0])))[r.choice] = r.n;
        return json(req, env, out);
      }
      if (p === "/") return new Response("二十五史人物品评·众评投票服务", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
      return json(req, env, { error: "无此接口" }, 404);
    } catch (e) {
      return json(req, env, { error: String(e) }, 500);
    }
  },
};
