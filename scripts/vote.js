// 众评投票（人物页）。服务地址见 #vote[data-api]；令牌存 localStorage["vt"]。
(function () {
  var box = document.getElementById("vote");
  if (!box) return;
  var API = box.dataset.api, ID = box.dataset.id, C = ["君子", "普通", "小人", "恶贼"];
  var m = location.hash.match(/vt=([^&]+)/);
  if (m) {
    try { localStorage.setItem("vt", m[1]); } catch (e) {}
    history.replaceState(null, "", location.pathname + location.search);
  }
  var tok = null;
  try { tok = localStorage.getItem("vt"); } catch (e) {}
  if (!API) { box.innerHTML = '<p class="sub">投票服务尚未开通。</p>'; return; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function hdr() { return tok ? { Authorization: "Bearer " + tok } : {}; }
  function render(d, msg) {
    var max = Math.max(1, d.total), h = '<div class="vbars">';
    C.forEach(function (k) {
      var n = d.counts[k] || 0, pct = Math.round(n * 100 / max);
      h += '<button class="vbtn tag ' + k + (d.mine === k ? " on" : "") + '" data-c="' + k + '">' + k +
        '</button><span class="vbar"><i style="width:' + pct + '%"></i></span><span class="vn">' + n + "</span>";
    });
    h += "</div><p class=sub>共 " + d.total + " 票。定评门槛：至少 20 票且一项过半，达到后以众评为品评（每日更新）。";
    if (!tok) h += ' <a href="' + API + "/login?return=" + encodeURIComponent(location.href.split("#")[0]) + '">用 GitHub 登录后投票</a>（账号须注册满 30 天，所投公开）。';
    else h += d.mine ? " 你投了“" + esc(d.mine) + "”，可改投或<a href=# id=vundo>撤票</a>。" : " 点上面的品评即可投票，所投公开。";
    h += ' <a href=# id=vlist>投票明细</a></p><div id=vdetail></div>';
    if (msg) h += '<p class="note">' + esc(msg) + "</p>";
    box.innerHTML = h;
    box.querySelectorAll(".vbtn").forEach(function (b) {
      b.onclick = function () { tok ? vote(b.dataset.c) : (location.href = API + "/login?return=" + encodeURIComponent(location.href.split("#")[0])); };
    });
    var u = document.getElementById("vundo");
    if (u) u.onclick = function (e) { e.preventDefault(); vote(""); };
    document.getElementById("vlist").onclick = function (e) {
      e.preventDefault();
      fetch(API + "/votes?id=" + encodeURIComponent(ID)).then(function (r) { return r.json(); }).then(function (rows) {
        document.getElementById("vdetail").innerHTML = rows.length ? "<table class=list><tr><th>GitHub 账号</th><th>所投</th><th>时间</th></tr>" +
          rows.map(function (r) { return "<tr><td>" + esc(r.login) + "</td><td>" + esc(r.choice) + "</td><td>" + esc(r.ts.slice(0, 10)) + "</td></tr>"; }).join("") + "</table>" : "<p class=sub>尚无投票。</p>";
      });
    };
  }
  function load(msg) {
    fetch(API + "/tally?id=" + encodeURIComponent(ID), { headers: hdr() }).then(function (r) { return r.json(); })
      .then(function (d) { render(d, msg); }).catch(function () { box.innerHTML = '<p class="sub">投票服务暂时无法连接。</p>'; });
  }
  function vote(c) {
    fetch(API + "/vote", { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, hdr()), body: JSON.stringify({ id: ID, choice: c }) })
      .then(function (r) { return r.json().then(function (d) { return [r.status, d]; }); })
      .then(function (x) {
        if (x[0] === 401) { try { localStorage.removeItem("vt"); } catch (e) {} tok = null; }
        x[1].error ? load(x[1].error) : render(x[1]);
      });
  }
  load();
})();
