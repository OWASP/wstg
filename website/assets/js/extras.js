/* Optional site extras (client-side, no dependencies).
   Search hook: window.wstgExtras.match(q) returns an entry {title, run} (see search.js).
   Honors prefers-reduced-motion; Esc or click dismisses. */
(function () {
  "use strict";

  var self = document.currentScript || document.querySelector('script[src*="/assets/js/extras.js"]');
  var BASE = (self && self.src || "").replace(/\/assets\/js\/[^/]*$/, "");
  var INFO_URL = BASE + "/latest/05-Information_Gathering/";
  var DEBUG_URL = BASE + "/debug/";
  var RAIN_MS = 5000;
  var MESSAGES = [
    "The application you see is not the whole application. Test what the interface does not show.",
    "Information gathering finds the doors nobody meant to leave open: comments, debug endpoints, forgotten files.",
    "Residual secrets hide in plain sight. Read the source, then read it again.",
    "Look past the surface. The real attack surface is everything the UI never links to."
  ];
  var CHARS = "\u30A2\u30A4\u30A6\u30A8\u30AA\u30AB\u30AD\u30AF\u30B1\u30B3\u30B5\u30B7\u30B9\u30BB\u30BD0123456789";
  var running = false;

  function reduced() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  // Non-modal note card: Esc or the close button dismisses, and it times out.
  var card = null;
  function showCard(title, body, linkText, linkHref, credit) {
    if (card) card.remove();
    var c = document.createElement("div");
    c.setAttribute("role", "status");
    c.style.cssText = "position:fixed;left:50%;bottom:1.5rem;transform:translateX(-50%);z-index:2147483000;" +
      "width:min(32rem,calc(100vw - 2rem));padding:1rem 1.25rem;background:#000;color:#00ff41;" +
      "border:1px solid #00ff41;font:1rem/1.5 monospace;box-shadow:0 4px 24px rgba(0,0,0,.5);";
    var h = document.createElement("strong");
    h.textContent = title;
    h.style.display = "block";
    var p = document.createElement("p");
    p.textContent = body;
    p.style.margin = ".5rem 0 0";
    c.appendChild(h);
    c.appendChild(p);
    if (linkHref) {
      var a = document.createElement("a");
      a.href = linkHref;
      a.textContent = linkText;
      a.style.cssText = "display:inline-block;margin-top:.5rem;color:inherit;text-decoration:underline;";
      c.appendChild(a);
    }
    if (credit) {
      p.appendChild(document.createTextNode(" - "));
      var ca = document.createElement("a");
      ca.href = credit.href;
      ca.textContent = credit.text;
      ca.target = "_blank";
      ca.rel = "noopener noreferrer";
      ca.style.color = "inherit";
      p.appendChild(ca);
    }
    var x = document.createElement("button");
    x.type = "button";
    x.textContent = "\u00D7";
    x.setAttribute("aria-label", "Dismiss");
    x.style.cssText = "position:absolute;top:.25rem;right:.5rem;background:none;border:0;color:inherit;font:1.5rem monospace;cursor:pointer;";
    function done() { c.remove(); document.removeEventListener("keydown", onEsc); clearTimeout(t); if (card === c) card = null; }
    function onEsc(e) { if (e.key === "Escape") done(); }
    x.addEventListener("click", done);
    document.addEventListener("keydown", onEsc);
    var t = setTimeout(done, 20000);
    c.appendChild(x);
    document.body.appendChild(c);
    card = c;
  }

  var ENTRIES = [
    { terms: ["white rabbit", "rabbit", "follow the white rabbit"],
      title: "Follow the white rabbit\u2026", run: function () { start(); } },
    { terms: ["setec astronomy", "too many secrets"],
      title: "Setec Astronomy\u2026",
      run: function () {
        showCard("Setec Astronomy",
          "An anagram of \u201Ctoo many secrets.\u201D Information control is still the real game: " +
          "comments, metadata, backups, and debug endpoints leak what the interface never shows.",
          "Start with Information Gathering \u2192", INFO_URL,
          { text: "Sneakers, 1992", href: "https://en.wikipedia.org/wiki/Sneakers_(1992_film)" });
      } }
  ];

  function match(q) {
    q = String(q).trim().toLowerCase().replace(/\s+/g, " ");
    for (var i = 0; i < ENTRIES.length; i++) if (ENTRIES[i].terms.indexOf(q) !== -1) return ENTRIES[i];
    return null;
  }

  // Konami code -> "debug mode" note. Never swallows keys, ignores form fields.
  var KONAMI = ["arrowup", "arrowup", "arrowdown", "arrowdown", "arrowleft", "arrowright", "arrowleft", "arrowright", "b", "a"];
  var kpos = 0;
  document.addEventListener("keydown", function (e) {
    var t = e.target;
    if (e.ctrlKey || e.metaKey || e.altKey || (t && (/^(input|textarea|select)$/i.test(t.tagName) || t.isContentEditable))) { kpos = 0; return; }
    var k = e.key.toLowerCase();
    if (k === KONAMI[kpos]) {
      if (++kpos === KONAMI.length) {
        kpos = 0;
        showCard("Debug mode enabled.",
          "This is why testers look for residual debug features and debug modes left on in production.",
          "Read about debug endpoints and debug modes \u2192", DEBUG_URL);
      }
    } else {
      kpos = k === KONAMI[0] ? 1 : 0;
    }
  });

  try {
    console.log("%cFound the console? Good habit.", "color:#00ff41;font-weight:bold;");
    console.log("Reviewing page source, comments, and metadata is part of information gathering (WSTG-INFO-05). Try /robots.txt.");
  } catch (e) { /* console unavailable */ }

  function start() {
    if (running) return;
    running = true;
    var returnFocus = document.activeElement;
    var still = reduced();
    // Rain = the page's own visible text (read before the overlay exists).
    var pageText = (document.body.innerText || "").replace(/\s+/g, " ").slice(0, 50000);
    if (pageText.length < 50) pageText = CHARS;

    var overlay = document.createElement("div");
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Follow the white rabbit");
    overlay.tabIndex = -1;
    overlay.style.cssText = "position:fixed;inset:0;z-index:2147483000;background:#000;color:#00ff41;" +
      "display:flex;align-items:center;justify-content:center;cursor:pointer;font:1.25rem/1.5 monospace;";

    var canvas = document.createElement("canvas");
    canvas.setAttribute("aria-hidden", "true");
    canvas.style.cssText = "position:absolute;inset:0;width:100%;height:100%;";
    overlay.appendChild(canvas);

    var msg = document.createElement("p");
    msg.textContent = MESSAGES[Math.floor(Math.random() * MESSAGES.length)];
    msg.style.cssText = "position:relative;max-width:34em;margin:0 1.5rem;padding:1rem 1.25rem;text-align:center;" +
      "background:rgba(0,0,0,.85);border:1px solid #00ff41;opacity:0;transition:opacity .6s;";
    var hint = document.createElement("span");
    hint.textContent = "Click or press Esc to close.";
    hint.style.cssText = "display:block;margin-top:.75rem;font-size:.85rem;opacity:.7;";
    msg.appendChild(hint);
    overlay.appendChild(msg);
    document.body.appendChild(overlay);
    overlay.focus();

    var raf = 0;
    var timers = [];
    function showMessage() { msg.style.opacity = "1"; msg.setAttribute("role", "status"); }

    function close() {
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
      document.removeEventListener("keydown", onKey, true);
      window.removeEventListener("resize", size);
      overlay.remove();
      running = false;
      if (returnFocus && returnFocus.focus && document.contains(returnFocus)) returnFocus.focus();
    }
    function onKey(e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
      else if (e.key === "Tab") { e.preventDefault(); }
    }
    document.addEventListener("keydown", onKey, true);
    overlay.addEventListener("click", close);

    var ctx = canvas.getContext("2d");
    var fontSize = 16, cols = 0, drops = [], ptr = [];
    function size() {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      cols = Math.ceil(canvas.width / fontSize);
      while (drops.length < cols) {
        drops.push(Math.random() * -40);
        ptr.push(Math.floor(Math.random() * pageText.length));
      }
      ctx.fillStyle = "#000";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
    window.addEventListener("resize", size);
    size();

    if (still || !ctx) {
      showMessage();
      return;
    }

    var last = 0;
    function frame(t) {
      raf = requestAnimationFrame(frame);
      if (t - last < 50) return; // ~20 fps is plenty and cheap
      last = t;
      ctx.fillStyle = "rgba(0,0,0,0.08)";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#00ff41";
      ctx.font = fontSize + "px monospace";
      for (var i = 0; i < cols; i++) {
        // Each column reads the page text in order, so words fall top to bottom.
        ctx.fillText(pageText.charAt(ptr[i]++ % pageText.length), i * fontSize, drops[i] * fontSize);
        if (drops[i] * fontSize > canvas.height && Math.random() > 0.975) drops[i] = 0;
        drops[i]++;
      }
    }
    raf = requestAnimationFrame(frame);
    timers.push(setTimeout(showMessage, RAIN_MS));
    timers.push(setTimeout(function () { cancelAnimationFrame(raf); }, RAIN_MS + 4000));
  }

  // Rare rabbit: ~1 in 50 page loads, appears after 2 minutes on the page.
  function rabbit() {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "\uD83D\uDC07";
    btn.setAttribute("aria-label", "A white rabbit");
    btn.style.cssText = "position:fixed;left:.5rem;bottom:.5rem;z-index:9999;padding:.1rem .3rem;font-size:1.25rem;" +
      "line-height:1;background:transparent;border:0;cursor:pointer;opacity:.6;";
    btn.addEventListener("click", function () {
      btn.remove();
      var toast = document.createElement("div");
      toast.setAttribute("role", "status");
      toast.style.cssText = "position:fixed;left:.5rem;bottom:.5rem;z-index:9999;padding:.5rem .75rem;" +
        "background:#000;color:#00ff41;border:1px solid #00ff41;font:1rem monospace;";
      var go = document.createElement("button");
      go.type = "button";
      go.textContent = "Follow the white rabbit\u2026";
      go.style.cssText = "background:none;border:0;color:inherit;font:inherit;cursor:pointer;text-decoration:underline;";
      go.addEventListener("click", function () { toast.remove(); start(); });
      toast.appendChild(go);
      document.body.appendChild(toast);
      go.focus();
      setTimeout(function () { toast.remove(); }, 15000);
    });
    document.body.appendChild(btn);
    setTimeout(function () { btn.remove(); }, 20000);
  }

  window.wstgExtras = { match: match };
  if (Math.random() < 1 / 50) setTimeout(rabbit, 120000);
})();
