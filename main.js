(function () {
  "use strict";
  var S = window.SITE || {};
  var fx = S.effects || {};
  var root = document.documentElement;
  var params = new URLSearchParams(location.search);
  // preview switches: ?intro=0 (bouquet shown at once), ?yarn=1, ?lang=ru|en|it, ?theme=day|night
  if (params.has("intro")) fx.intro = params.get("intro") !== "0";
  if (params.has("yarn")) fx.crochetNames = params.get("yarn") !== "0";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  root.classList.add("js");
  var phone = window.matchMedia("(max-width: 720px)").matches;   // phones get the smaller embroidery copies

  /* ---------- fill in the text from content.js ---------- */
  function set(field, html) {
    document.querySelectorAll('[data-field="' + field + '"]').forEach(function (el) { el.innerHTML = html || ""; });
  }
  var n = S.names || {};
  set("first", n.first); set("joiner", n.joiner); set("second", n.second);
  // the venue name opens the venue's website, but looks like the rest of the words (Ana)
  set("venue", S.venueLink ? '<a class="venue-link" href="' + S.venueLink + '" target="_blank" rel="noopener">' + S.venue + "</a>" : S.venue);
  set("welcome", S.welcome);
  document.title = [n.first, n.joiner, n.second].filter(Boolean).join(" ");
  if (fx.crochetNames) document.querySelector(".names").classList.add("yarn");
  // first page: two designs to choose from (content.js → page1Layout, or ?p1=a / ?p1=b / ?p1=c to preview)
  var p1 = (params.get("p1") || S.page1Layout || "a").toLowerCase(); if (!/^[abc]$/.test(p1)) p1 = "a";
  document.querySelector(".stage--home").classList.add("p1-" + p1);
  if (p1 === "c") document.querySelector(".stage--home").classList.add("p1-a");   // design c = design a without the bridge photo
  // design A text alignment: content.js → page1Align "center" | "right", or ?align=right to preview
  if ((params.get("align") || S.page1Align || "center").toLowerCase() === "right") document.querySelector(".stage--home").classList.add("p1-right");

  /* ---------- countdown (page 3): only the days left, counted by the calendar in Italy ---------- */
  var lang = S.defaultLanguage || "en";
  function tick() {
    var cEl = document.getElementById("count"), m = /^(\d{4})-(\d{2})-(\d{2})/.exec(S.countdownTo || "");
    if (!cEl) return;
    if (!m) { cEl.style.display = "none"; return; }
    var today;   // today's date in Italy, whatever the visitor's own time zone
    try { today = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date()); }
    catch (e) { today = new Date(Date.now() + 3600e3).toISOString().slice(0, 10); }
    var t = today.split("-").map(Number);
    var days = Math.max(0, Math.round((Date.UTC(+m[1], m[2] - 1, +m[3]) - Date.UTC(t[0], t[1] - 1, t[2])) / 864e5));
    var words = ((S.text || {})[lang] || {}).days || {}, form = "other";
    try { form = new Intl.PluralRules(lang).select(days); } catch (e) { form = days === 1 ? "one" : "other"; }
    cEl.querySelector('[data-c="d"]').textContent = days;
    cEl.querySelector('[data-u="d"]').textContent = words[form] || words.other || "";
  }

  /* ---------- languages: one set of words per language (content.js → text) ---------- */
  var langs = S.languages || [], texts = S.text || {};
  function setLang(code, remember) {
    if (!texts[code]) code = texts[S.defaultLanguage] ? S.defaultLanguage : Object.keys(texts)[0];
    var T = texts[code] || {};
    root.setAttribute("lang", code);
    set("date", T.date); set("place", T.place); set("street", S.mapsLink && T.street ? '<a class="venue-link" href="' + S.mapsLink + '" target="_blank" rel="noopener">' + T.street + "</a>" : T.street); set("tagline", T.tagline); set("weekday", T.weekday);
    set("paragraphs", (T.paragraphs || []).map(function (t) { return "<p>" + t + "</p>"; }).join(""));
    set("soon", T.countdownTitle);
    lang = code; tick();
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-lang") === code); });
    if (remember) { try { localStorage.setItem("lang", code); } catch (e) {} }
    alignInfo(); fitLetter(); if (document.fonts && document.fonts.load) document.fonts.ready.then(function () { alignInfo(); fitLetter(); });
  }
  // first page: the venue starts under the first letter of the city line, the address under the first letter of the date line
  function alignInfo() {
    var info = document.querySelector(".stage--home .info"); if (!info) return;
    var stage = info.closest(".stage"), photo = stage.querySelector(".p-cityhall");
    var left = function (el) { var r = document.createRange(); r.selectNodeContents(el); return r.getBoundingClientRect(); };
    var lines = [".when", ".city", ".venue", ".where"].map(function (s) { return info.querySelector(s); });
    var indent = function () {
      var base = info.getBoundingClientRect().left;
      [[1, 2], [0, 3]].forEach(function (p) { lines[p[1]].style.paddingLeft = "0px"; });
      [[1, 2], [0, 3]].forEach(function (p) { lines[p[1]].style.paddingLeft = Math.max(0, left(lines[p[0]]).left - base) + "px"; });
    };
    var extent = function () {
      var l = 1e9, r = -1e9;
      lines.forEach(function (el) { var q = left(el); if (q.width) { l = Math.min(l, q.left); r = Math.max(r, q.right); } });
      return [l, r];
    };
    stage.style.removeProperty("--t1"); info.style.left = ""; info.style.width = "";
    indent();
    if (!window.matchMedia("(min-width: 721px)").matches || !photo) return;
    // Laptop: the words keep clear of the photo and of the page edge in every language.
    // The four lines are fitted into the free space right of the photo (smaller letters if a language needs it) and centred in it.
    var sr = stage.getBoundingClientRect(), W = sr.width;
    var L = photo.getBoundingClientRect().right + W * 0.045, R = Math.min(document.documentElement.clientWidth - 44, sr.right + W * 0.03);
    for (var n = 0; n < 4; n++) {
      var ex = extent(), need = ex[1] - ex[0], room = R - L;
      if (need <= room) break;
      var cur = parseFloat(getComputedStyle(lines[0]).fontSize);
      stage.style.setProperty("--t1", (cur * room / need * 0.985) + "px");
      indent();
    }
    var e2 = extent(), ir = info.getBoundingClientRect();
    info.style.left = (ir.left - sr.left + (L + R) / 2 - (e2[0] + e2[1]) / 2) + "px";
    info.style.width = ir.width + "px";
    indent();
  }
  // page 2: the letter never runs into the mountains; a longer language, or a wider / shorter screen, gets smaller letters.
  // RANGE = how far down from the top of emb-range.webp the stitches begin, in 40 vertical strips (measured from the picture),
  // so every line of the letter is checked against the real outline of the peaks below it.
  var RANGE = [.412,.232,.228,.217,.344,.319,.316,.389,.484,.469,.407,.404,.367,.201,.065,.004,0,.039,.114,.192,.254,.401,.492,.529,.467,.399,.338,.261,.261,.321,.486,.559,.565,.623,.526,.495,.515,.421,.432,.545];
  function fitLetter() {
    var panel = document.querySelector(".text-panel"), mtn = document.querySelector(".p2-mtn img"); if (!panel || !mtn) return;
    if (!panel.querySelector("p")) return;
    for (var f = 1; f >= 0.6; f -= 0.02) {
      panel.style.setProperty("--fit", f.toFixed(2));
      var m = mtn.getBoundingClientRect(), pr = panel.getBoundingClientRect(), ok = true;
      // on a phone the photo and the cornflower sit under the letter: it must end above them too
      var limit = 1e9;
      [".p-dancing", ".p2-flower"].forEach(function (sel) {
        var el = document.querySelector(sel); if (!el || !el.offsetParent) return;
        var st = el.offsetParent.getBoundingClientRect(), left = st.left + el.offsetLeft;
        if (left < pr.right && left + el.offsetWidth > pr.left) limit = Math.min(limit, st.top + el.offsetTop - 10);
      });
      panel.querySelectorAll("p").forEach(function (p) {
        var r = document.createRange(); r.selectNodeContents(p);
        [].forEach.call(r.getClientRects(), function (q) {
          if (q.bottom > limit) ok = false;
          for (var i = 0; i < RANGE.length && ok; i++) {
            var x0 = m.left + m.width * i / RANGE.length, x1 = m.left + m.width * (i + 1) / RANGE.length;
            if (x1 > q.left && x0 < q.right && q.bottom > m.top + RANGE[i] * m.height - 18) ok = false;
          }
        });
      });
      if (ok) break;
    }
  }
  window.addEventListener("resize", fitLetter);
  if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener("loadingdone", function () { alignInfo(); fitLetter(); });   // a language may bring its own font later
  window.addEventListener("load", fitLetter);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitLetter);
  window.addEventListener("resize", alignInfo);
  window.addEventListener("load", alignInfo);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(alignInfo);
  var bigNav = document.querySelector(".w-langs"), smallNav = document.querySelector(".lang-switch");
  langs.forEach(function (l) {
    var big = document.createElement("button"); big.type = "button"; big.textContent = l.label; big.setAttribute("data-lang", l.code); big.setAttribute("lang", l.code);
    big.addEventListener("click", function () { setLang(l.code, true); enter(); });
    if (bigNav) bigNav.appendChild(big);
    var sm = document.createElement("button"); sm.type = "button"; sm.textContent = l.code.toUpperCase(); sm.title = l.label; sm.setAttribute("aria-label", l.label); sm.setAttribute("data-lang", l.code);
    sm.addEventListener("click", function () { setLang(l.code, true); });
    if (smallNav) smallNav.appendChild(sm);
  });
  var savedLang = null;
  try { savedLang = localStorage.getItem("lang"); } catch (e) {}
  var browserLang = (navigator.language || "").slice(0, 2).toLowerCase();
  // first visit: ?lang= in the link, else the language chosen on an earlier visit, else the browser's language, else English
  // (the same on laptops and phones; a choice is remembered for later visits)
  setLang(params.get("lang") || (texts[savedLang] ? savedLang : null) || (texts[browserLang] ? browserLang : S.defaultLanguage));
  setInterval(tick, 60000);   // the number of days changes at midnight in Italy
  /* ---------- reveal pieces when a page comes into view ---------- */
  var pages = [].slice.call(document.querySelectorAll(".page"));
  var dots = [].slice.call(document.querySelectorAll(".dots a"));
  // all four sheets, the welcome page included (it is hidden with ?enter=1)
  function sheets() { return [].slice.call(document.querySelectorAll("#welcome, .page")).filter(function (p) { return p.offsetHeight; }); }
  // the dot of the page that fills most of the screen
  function syncDots() {
    var best = null, most = -1;
    sheets().forEach(function (p) { var r = p.getBoundingClientRect(), v = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0); if (v > most) { most = v; best = p; } });
    dots.forEach(function (d) { d.classList.toggle("active", !!best && d.getAttribute("href") === "#" + best.id); });
  }
  addEventListener("scroll", syncDots, { passive: true }); addEventListener("resize", syncDots);
  var started = false;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var st = e.target.querySelector(".stage");
      if (e.isIntersecting && started && st) st.classList.add("in");
    });
  }, { threshold: [0.25, 0.5] });
  pages.forEach(function (p) { io.observe(p); });

  function start() {
    if (started) return;
    started = true;
    pages.forEach(function (p) {
      var r = p.getBoundingClientRect();
      var st = p.querySelector(".stage");
      if (st && r.top < innerHeight * 0.75 && r.bottom > 0) st.classList.add("in");
    });
  }

  /* ---------- one canvas ----------
     The pages are one long embroidered cloth; links and arrow keys glide along it slowly. */
  var gliding = 0;
  function topOf(el) { return el.getBoundingClientRect().top + scrollY; }   // page 0 sits above <main>, so offsetTop is not enough
  function glideTo(y) {
    var from = scrollY, dist = y - from, t0 = null, id = ++gliding;
    root.style.scrollSnapType = "none";   // the magnet rests while a link or key glides the sheet
    var dur = reduced ? 1 : Math.min(2200, 900 + Math.abs(dist) * 1.1);   // unhurried, but not slow (Ana)
    function step(ts) {
      if (id !== gliding) return;
      if (t0 === null) t0 = ts;
      var k = Math.min(1, (ts - t0) / dur);
      var e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      scrollTo(0, from + dist * e);
      if (k < 1) requestAnimationFrame(step); else root.style.scrollSnapType = "";
    }
    requestAnimationFrame(step);
  }
  ["wheel", "touchstart", "mousedown"].forEach(function (ev) { addEventListener(ev, function () { gliding++; root.style.scrollSnapType = ""; }, { passive: true }); });
  function current() {
    var best = 0, d = 1e9;
    sheets().forEach(function (p, i) { var q = Math.abs(p.getBoundingClientRect().top); if (q < d) { d = q; best = i; } });
    return best;
  }
  function restOf(p) { return Math.max(0, Math.min(topOf(p), document.documentElement.scrollHeight - innerHeight)); }
  function goPage(i) { var all = sheets(); i = Math.max(0, Math.min(all.length - 1, i)); glideTo(restOf(all[i])); }
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (e) {
      var t = document.getElementById(a.getAttribute("href").slice(1));
      if (t) { e.preventDefault(); glideTo(restOf(t)); }
    });
  });

  /* ---------- day (cream) / night (navy) ----------
     Navy for everyone, unless the visitor chose cream with the sun/moon button before (remembered). */
  var themeBtn = document.querySelector(".theme-toggle");
  function setTheme(t) {
    root.setAttribute("data-theme", t);
    // embroideries exist twice: sewn into navy paper (assets/img/) and into cream paper (assets/img/day/)
    // the HTML names each one in data-art, so a visitor downloads only the copy they see
    document.querySelectorAll("[data-art]").forEach(function (im) {
      var attr = im.tagName.toLowerCase() === "image" ? "href" : "src";
      var want = "assets/img/" + (t === "day" ? "day/" : "") + (phone ? "m/" : "") + im.getAttribute("data-art");   // phones get the smaller copies (tools/make_phone_art.py)
      if (im.getAttribute(attr) !== want) im.setAttribute(attr, want);
    });
    if (themeBtn) themeBtn.setAttribute("aria-label", t === "day" ? "Switch to the night version" : "Switch to the day version");
  }
  var saved = null;
  try { saved = localStorage.getItem("theme"); } catch (e) {}
  setTheme(params.get("theme") || (saved === "day" ? "day" : "night"));
  if (themeBtn) themeBtn.addEventListener("click", function () {
    var t = root.getAttribute("data-theme") === "day" ? "night" : "day";
    setTheme(t);
    try { localStorage.setItem("theme", t); } catch (e) {}
  });

  /* keyboard: arrows / page keys unroll to the next or previous page */
  addEventListener("keydown", function (e) {
    if (["ArrowDown", "PageDown", "ArrowRight"].indexOf(e.key) > -1) { e.preventDefault(); goPage(current() + 1); }
    if (["ArrowUp", "PageUp", "ArrowLeft"].indexOf(e.key) > -1) { e.preventDefault(); goPage(current() - 1); }
  });

  /* ---------- page 0: the opening screen ----------
     It is the top of the sheet; one may scroll on without choosing. The words are there
     from the start; the stems of the bouquet are sewn first, then its leaves and flowers appear. Choosing a language glides
     down to page 1; page 0 stays above it, so scrolling up shows it again. (?enter=1 skips it, for previews.) */
  function enter() {
    var home = document.getElementById("home");
    root.classList.remove("gate"); root.classList.add("entered");
    start();
    if (home) glideTo(restOf(home));
  }
  if (params.get("enter") === "1" || !document.getElementById("welcome")) { root.classList.add("entered", "skip0"); start(); }
  else {
    try { history.scrollRestoration = "manual"; } catch (e) {}
    scrollTo(0, 0);
    // no need to choose a language: scrolling down simply enters the site (laptop and phone alike)
    var homeEl = document.getElementById("home");
    var checkIn = function () {
      if (root.classList.contains("entered")) return removeEventListener("scroll", checkIn);
      if (homeEl.getBoundingClientRect().top < innerHeight * 0.6) { root.classList.add("entered"); start(); }
    };
    addEventListener("scroll", checkIn, { passive: true });
  }
  syncDots();

  var rp = document.getElementById("reveal-path"), full = document.getElementById("w-img-full"), needle = document.getElementById("needle");
  if (!rp || !full) return;
  if (!fx.intro || reduced) { if (needle) needle.style.display = "none"; full.style.opacity = 1; return; }   // bouquet simply shown
  // First only the stems are sewn (the picture emb-stems has no leaves and no flowers), all at one steady speed
  // from the foot upwards, each side twig setting off when its stem reaches it. When the stems are done, the
  // leaves and the flowers appear together, in one moment (Ana). The lines trace the picture in a 1000 x 1000 frame.
  var strokes = [];
  function add(d, w) { strokes.push([d, w]); }
  // STEMS-BEGIN (written by tools/bouquet_stems.py, do not edit by hand)
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L400.0 723.3 L397.9 717.8 L396.7 712.2 L395.9 706.7 L394.7 701.1 L393.1 695.6 L391.6 690.0 L390.1 684.4 L388.5 678.9 L387.1 673.3 L385.8 667.8 L384.6 662.2 L383.4 656.7 L382.4 651.1 L381.6 645.6 L380.9 640.0 L380.3 634.4 L379.6 628.9 L378.9 623.3 L378.2 617.8 L377.8 612.2 L377.9 606.7 L378.4 601.1 L379.0 595.6 L379.5 590.0 L380.2 584.4 L380.8 578.9 L381.9 573.3 L383.3 567.8 L385.1 562.2 L386.2 556.7 L386.7 551.1 L386.9 545.6 L387.6 540.0 L388.9 534.4 L390.3 528.9 L391.9 523.3 L393.5 517.8 L395.2 512.2 L397.0 506.7 L398.9 501.1 L400.8 495.6 L402.8 490.0 L405.0 484.4 L407.6 478.9 L410.3 473.3 L412.9 467.8 L415.1 462.2 L416.3 456.7 L417.2 451.1 L418.6 445.6 L420.5 440.0 L422.1 434.4 L423.6 428.9 L425.0 423.3 L426.6 417.8 L428.3 412.2 L429.8 406.7 L431.1 401.1 L431.9 395.6 L432.7 390.0 L433.5 384.4 L434.4 378.9 L435.2 373.3 L435.6 367.8 L435.6 362.2 L435.6 356.7 L435.4 351.1 L435.0 345.6 L434.1 340.0 L433.2 334.4 L432.1 328.9 L430.7 323.3 L428.9 317.8 L426.9 312.2 L424.7 306.7 L422.1 301.1 L419.3 295.6 L416.0 290.0 L412.1 284.4 L407.5 278.9 L402.9 273.3 L399.5 268.6 L398.6 267.4", 20);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.4 790.0 L436.0 784.4 L435.6 778.9 L435.4 773.3 L434.2 767.8 L432.1 762.2 L429.6 756.7 L427.6 751.1 L426.2 745.6 L425.6 740.0 L425.6 734.4 L425.6 728.9 L425.6 723.3 L425.6 717.8 L425.6 712.2 L425.7 706.7 L426.3 701.1 L427.4 695.6 L428.6 690.0 L430.0 684.4 L431.5 678.9 L433.3 673.3 L435.6 667.8 L438.0 662.2 L440.9 656.7 L443.8 651.1 L447.3 645.6 L450.9 640.0 L454.8 634.4 L458.7 628.9 L462.9 623.3 L467.3 617.8 L471.7 612.2 L476.2 606.7 L481.3 601.1 L486.7 595.6 L492.2 590.0 L497.6 584.4 L502.3 578.9 L507.0 573.3 L512.2 567.8 L517.8 562.2 L523.3 556.7 L528.9 551.1 L534.4 545.6 L540.0 540.0 L545.6 534.4 L551.1 528.9 L556.2 523.3 L560.9 517.8 L565.7 512.2 L570.3 506.7 L574.6 501.1 L578.5 495.6 L582.7 490.0 L586.6 484.4 L590.6 478.9 L594.4 473.3 L596.8 467.8 L596.1 462.2 L594.6 456.7 L595.6 451.1 L599.7 445.6 L604.4 440.0 L608.2 434.4 L611.4 428.9 L614.4 423.3 L617.9 417.8 L621.2 412.2 L624.2 406.7 L626.8 401.1 L629.2 395.6 L631.4 390.0 L633.3 384.4 L635.3 378.9 L637.1 373.3 L638.9 367.8 L640.8 362.2 L642.5 356.7 L644.2 351.1 L645.8 345.6 L647.3 340.0 L648.5 334.4 L649.7 328.9 L651.0 323.3 L652.6 317.8 L653.9 312.2 L655.0 306.7 L655.9 301.1 L656.8 295.6 L657.6 290.0 L658.4 284.4 L658.8 278.9 L659.3 273.4 L660.2 269.6 L660.2 269.6", 20);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.4 790.0 L436.0 784.4 L435.6 778.9 L435.4 773.3 L434.2 767.8 L432.1 762.2 L429.6 756.7 L427.6 751.1 L426.2 745.6 L425.6 740.0 L425.6 734.4 L425.6 728.9 L425.6 723.3 L425.6 717.8 L425.6 712.2 L425.7 706.7 L426.3 701.1 L427.4 695.6 L428.6 690.0 L430.0 684.4 L431.5 678.9 L433.3 673.3 L435.6 667.8 L438.0 662.2 L440.9 656.7 L443.8 651.1 L447.3 645.6 L450.9 640.0 L454.8 634.4 L458.7 628.9 L462.9 623.3 L467.3 617.8 L471.7 612.2 L476.2 606.7 L481.3 601.1 L486.7 595.6 L492.2 590.0 L497.6 584.4 L502.3 578.9 L507.0 573.3 L512.2 567.8 L517.8 562.2 L523.3 556.7 L528.9 551.1 L534.4 545.6 L540.0 540.0 L545.6 534.4 L551.1 528.9 L556.2 523.3 L560.9 517.8 L565.7 512.2 L570.3 506.7 L574.6 501.1 L578.5 495.6 L582.7 490.0 L586.6 484.4 L590.6 478.9 L595.0 473.3 L600.1 467.8 L605.6 462.4 L611.1 458.0 L616.7 454.4 L622.2 451.2 L627.8 447.1 L632.8 442.2 L637.3 436.7 L641.4 431.1 L645.4 425.6 L649.5 420.0 L653.3 414.4 L656.8 408.9 L660.3 403.3 L663.8 397.8 L667.2 392.2 L670.6 386.7 L674.2 381.1 L678.3 375.6 L682.6 370.0 L686.9 364.4 L691.5 358.9 L696.7 353.3 L702.2 347.8 L707.8 342.2 L713.3 336.7 L718.9 331.1 L724.4 325.6 L729.9 320.0 L735.0 314.4 L740.1 308.9 L745.0 303.3 L749.4 297.8 L753.5 292.2 L757.4 286.7 L761.3 281.1 L765.8 275.6 L771.1 270.0 L775.4 265.7 L776.0 265.1", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.4 790.0 L436.0 784.4 L435.6 778.9 L435.6 773.3 L435.7 767.8 L436.4 762.2 L437.6 756.7 L438.8 751.1 L440.2 745.6 L442.0 740.0 L444.2 734.4 L447.0 728.9 L450.3 723.3 L454.0 717.8 L458.4 712.2 L463.2 706.7 L468.2 701.1 L473.3 696.3 L478.9 692.8 L484.4 690.4 L490.0 687.4 L495.6 683.2 L501.1 677.8 L506.7 673.5 L512.2 671.3 L517.8 669.9 L523.3 667.7 L528.9 664.4 L534.4 661.8 L540.0 660.3 L545.6 659.7 L551.1 659.2 L556.7 658.1 L562.1 655.6 L566.0 652.9 L566.0 652.9", 20);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.4 701.1 L374.3 695.6 L368.9 690.7 L363.3 686.3 L357.8 682.5 L352.2 678.5 L346.7 674.8 L341.1 671.4 L335.6 668.5 L330.0 665.7 L324.4 662.3 L318.9 657.7 L313.3 652.2 L307.8 646.7 L302.4 641.1 L297.5 635.6 L293.2 630.0 L288.5 624.4 L283.3 618.9 L277.8 613.3 L272.2 607.8 L266.8 602.2 L262.0 596.7 L257.9 591.1 L254.1 585.6 L250.4 580.0 L246.8 574.4 L243.2 568.9 L239.2 563.3 L235.7 557.8 L233.7 552.2 L231.6 546.7 L228.5 541.1 L224.7 535.6 L221.8 530.0 L219.6 524.4 L217.6 518.9 L215.6 513.3 L213.8 507.8 L212.1 502.2 L210.2 496.7 L208.2 491.1 L206.1 485.6 L203.6 480.0 L201.1 474.4 L199.1 468.9 L197.6 463.3 L196.2 457.8 L194.4 452.2 L192.6 446.7 L190.9 441.1 L189.2 435.6 L188.0 430.0 L187.2 424.4 L186.8 418.9 L186.3 413.8 L186.1 411.8", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.4 701.1 L374.3 695.6 L368.9 690.7 L363.3 686.3 L357.8 682.5 L352.2 678.5 L346.7 674.8 L341.1 671.4 L335.6 668.5 L330.0 665.7 L324.4 662.3 L318.9 657.7 L313.3 652.2 L307.8 646.7 L302.4 641.1 L297.5 635.6 L293.2 630.0 L288.5 624.4 L283.3 618.9 L277.8 613.3 L272.2 607.8 L266.8 602.2 L262.0 596.7 L257.9 591.1 L254.1 585.6 L250.4 580.0 L246.8 574.4 L243.2 568.9 L239.2 563.3 L235.7 557.8 L233.7 552.2 L232.7 546.7 L232.3 541.1 L232.1 535.6 L231.7 530.0 L231.3 524.4 L231.1 518.9 L231.1 513.3 L231.1 507.8 L231.1 502.2 L231.4 496.7 L232.1 491.1 L233.3 485.6 L234.7 480.0 L236.3 474.4 L239.1 468.9 L243.4 463.3 L248.9 457.8 L253.2 453.5 L253.8 452.9", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.4 701.1 L374.3 695.6 L368.9 690.7 L363.3 686.3 L357.8 682.5 L352.2 678.5 L346.7 674.8 L341.1 671.4 L335.6 668.5 L330.0 665.7 L324.4 662.3 L318.9 657.7 L313.3 652.2 L307.8 646.7 L302.4 641.1 L297.5 635.6 L293.2 630.0 L288.6 624.4 L283.9 618.9 L280.2 613.3 L277.8 607.8 L276.3 602.2 L275.2 596.7 L274.0 591.1 L273.0 585.6 L272.1 580.0 L271.4 574.4 L270.4 568.9 L269.6 563.3 L269.1 557.8 L270.6 552.2 L273.1 546.7 L275.9 541.1 L278.3 535.6 L280.4 530.0 L283.5 524.4 L287.8 518.9 L292.5 514.2 L293.8 512.9", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.4 701.1 L374.3 695.6 L368.9 690.7 L363.3 686.3 L357.8 682.5 L352.2 678.5 L346.7 674.8 L341.1 671.4 L335.6 668.5 L330.0 665.7 L324.4 663.6 L318.9 662.4 L313.3 661.8 L307.8 660.5 L302.2 658.7 L296.7 657.1 L291.1 655.6 L285.6 654.1 L280.0 651.5 L274.4 649.0 L268.9 647.1 L263.3 645.2 L257.8 642.3 L252.2 639.4 L246.7 637.0 L241.1 633.8 L235.6 629.6 L230.0 625.1 L224.4 621.2 L218.9 617.9 L213.3 615.2 L207.8 613.3 L202.2 612.1 L196.7 611.5 L191.2 611.1 L187.4 611.1 L187.4 611.1", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.4 701.1 L374.3 695.6 L368.9 690.7 L363.3 686.3 L357.8 682.5 L352.2 678.5 L346.7 674.8 L341.1 671.4 L335.6 668.5 L330.0 665.7 L324.4 662.3 L318.9 657.7 L313.3 652.2 L307.8 646.7 L302.4 641.1 L297.5 635.6 L293.2 630.0 L288.5 624.4 L283.3 618.9 L277.8 613.3 L272.2 607.8 L266.8 602.2 L262.0 596.7 L257.9 591.1 L254.1 585.6 L250.4 580.0 L246.8 574.4 L243.2 568.9 L238.6 563.3 L233.3 558.3 L227.8 555.0 L222.2 552.5 L216.7 549.8 L211.1 546.9 L205.6 544.3 L200.0 541.9 L194.4 539.9 L188.9 537.9 L183.3 535.7 L177.8 533.6 L172.2 531.6 L166.7 529.5 L161.1 527.2 L155.6 524.2 L150.0 521.1 L144.4 518.1 L138.9 515.0 L133.3 511.7 L127.8 507.8 L122.2 503.2 L116.8 497.8 L112.1 492.2 L108.0 486.7 L104.6 481.1 L101.6 475.6 L99.1 470.0 L97.3 464.4 L96.1 460.2 L95.9 459.6", 18);
  add("M538.2 902.6 L534.4 899.1 L528.9 894.4 L523.3 889.9 L517.8 885.5 L512.2 881.3 L506.7 876.9 L501.1 872.5 L495.6 867.5 L490.0 862.2 L484.4 856.7 L478.9 851.1 L473.7 845.6 L468.9 840.0 L464.5 834.4 L460.3 828.9 L456.2 823.3 L452.5 817.8 L449.2 812.2 L446.2 806.7 L443.2 801.1 L440.1 795.6 L437.2 790.0 L433.6 784.4 L429.1 778.9 L424.7 773.3 L421.3 767.8 L418.5 762.2 L415.5 756.7 L412.3 751.1 L409.2 745.6 L406.9 740.0 L405.0 734.4 L402.7 728.9 L399.7 723.3 L395.4 717.8 L390.0 712.2 L384.5 706.7 L379.6 701.1 L375.4 695.6 L372.6 690.0 L370.9 684.4 L369.1 678.9 L366.7 673.3 L363.7 667.8 L361.3 662.2 L360.1 656.7 L359.1 651.1 L357.6 645.6 L356.2 640.0 L355.0 634.4 L353.8 628.9 L352.3 623.3 L351.0 618.0 L350.4 615.1", 18);
  // STEMS-END

  var NS = "http://www.w3.org/2000/svg", SPEED = 340, end = 0, segs = [];   // SPEED: frame units sewn per second
  strokes.forEach(function (s) {
    var p = document.createElementNS(NS, "path"); p.setAttribute("d", s[0]); p.setAttribute("stroke-width", s[1]); rp.appendChild(p);
    var len = p.getTotalLength(), o = p.getPointAtLength(0), a = 0, best = 60;
    // it starts when the stem it grows from gets there
    segs.forEach(function (g) {
      for (var l = 0; l <= g.len; l += 5) {
        var q = g.p.getPointAtLength(l), d = Math.abs(q.x - o.x) + Math.abs(q.y - o.y);
        if (d < best) { best = d; a = g.a + l; }
      }
    });
    p.style.strokeDasharray = len + " " + (len + 10); p.style.strokeDashoffset = len + 1;
    segs.push({ p: p, len: len, a: a });
    end = Math.max(end, a + len);
  });
  if (needle) needle.style.display = "none";   // several stems grow at once, so no single needle
  full.style.opacity = 0; full.style.transition = "opacity .8s ease-in-out";
  var t0 = null;
  function frame(ts) {
    if (t0 === null) t0 = ts;
    var d = (ts - t0) / 1000 * SPEED;            // how far the thread has run, the same for every stem
    segs.forEach(function (g) { g.p.style.strokeDashoffset = d <= g.a ? g.len + 1 : Math.max(0, g.len - (d - g.a)); });
    if (d < end) requestAnimationFrame(frame);
    else full.style.opacity = 1;                 // leaves and flowers, all together
  }
  requestAnimationFrame(frame);
})();
