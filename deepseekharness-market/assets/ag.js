/* deepseekharness.market: behaviour shared by the three human pages. Every part looks for its own markup and skips quietly
   when the page has none: OS-aware downloads, copy buttons, the typing stage, scene tabs, the orbit, settle on view, the
   floating fields. No network requests, no storage. */
(function () {
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var ua = navigator.userAgent || '';
  var plat = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '';
  var touchMac = /Mac/i.test(plat) && navigator.maxTouchPoints > 1;
  var mobile = /Android|iPhone|iPad|iPod|Mobile/i.test(ua) || touchMac;
  var mac = !mobile && /Mac/i.test(plat + ' ' + ua);
  var win = !mobile && /Win/i.test(plat + ' ' + ua);
  var $ = function (id) { return document.getElementById(id); };
  var all = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); };

  /* downloads: the visitor's own system first */
  if (mac) {
    all('[data-os-pair]').forEach(function (box) {
      var w = box.querySelector('[data-os="win"]'), m = box.querySelector('[data-os="mac"]');
      if (!w || !m) return;
      var wc = w.className; w.className = m.className; m.className = wc;
      box.insertBefore(m, w);
    });
  }
  all('[data-os-title]').forEach(function (h) {
    if (mac) h.textContent = h.getAttribute('data-mac');
    else if (win) h.textContent = h.getAttribute('data-win');
  });
  var hero = $('hero-dl');
  if (hero && (mac || win)) {
    var src = document.querySelector('[data-os="' + (mac ? 'mac' : 'win') + '"]');
    if (src) {
      hero.href = src.href; hero.target = '_blank'; hero.rel = 'noopener';
      hero.firstElementChild.textContent = mac ? '下载 macOS 版' : '下载 Windows 版';
    }
  }
  if (mobile) all('[data-mobile-note]').forEach(function (n) { n.hidden = false; });

  /* copy: data-copy names an element whose text is copied, data-copy-text carries the text itself */
  var live = $('live');
  function legacyCopy(t) {
    return new Promise(function (ok, no) {
      var ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : no(); } catch (e) { no(e); } finally { document.body.removeChild(ta); }
    });
  }
  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t).catch(function () { return legacyCopy(t); });
    return legacyCopy(t);
  }
  var selectHint = mobile ? '已选中，长按复制' : (mac ? '已选中，按 ⌘C' : '已选中，按 Ctrl+C');
  all('[data-copy],[data-copy-text]').forEach(function (b) {
    var label = b.querySelector('span') || b, icon = b.querySelector('use'), first = label.textContent, t;
    b.addEventListener('click', function (ev) {
      ev.preventDefault();
      var srcEl = b.hasAttribute('data-copy') ? $(b.getAttribute('data-copy')) : null;
      var text = srcEl ? srcEl.textContent.trim() : b.getAttribute('data-copy-text');
      copyText(text).then(function () {
        b.classList.add('ok'); label.textContent = '已复制'; if (icon) icon.setAttribute('href', '#i-ok'); if (live) live.textContent = '已复制：' + text;
        clearTimeout(t); t = setTimeout(function () { b.classList.remove('ok'); label.textContent = first; if (icon) icon.setAttribute('href', '#i-copy'); }, 2200);
      }, function () {
        if (srcEl) { var r = document.createRange(); r.selectNodeContents(srcEl); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }
        label.textContent = srcEl ? selectHint : text;
      });
    });
  });

  /* the stage: type a sentence, then the replies. The scenes take turns by themselves (a thin bar in the active tab shows
     the wait) until the visitor picks a tab; then it stays where they put it. */
  function player(scene, onDone) {
    var full = scene.querySelector('.full'), typed = scene.querySelector('.typed'), reps = scene.querySelectorAll('.rep p');
    var sentence = (scene.getAttribute('data-say') || '').trim(), started = false, timers = [];
    var shown = sentence.replace(/\//g, '/​');   /* soft breaks after slashes, display only; copying reads the page text */
    if (full) full.textContent = shown;
    function clear() { timers.forEach(clearTimeout); timers = []; }
    function show() {
      Array.prototype.forEach.call(reps, function (p, i) { timers.push(setTimeout(function () { p.classList.add('on'); }, reduce ? 0 : 380 + i * 480)); });
      timers.push(setTimeout(function () { scene.classList.add('done'); onDone && onDone(); }, reduce ? 0 : 380 + reps.length * 480 + 900));
    }
    return {
      play: function () {
        if (started) return; started = true;
        if (reduce || !typed) { if (typed) typed.textContent = shown; show(); return; }
        var i = 0;
        (function tick() {
          typed.textContent = shown.slice(0, i++);
          if (i <= shown.length) timers.push(setTimeout(tick, shown.charCodeAt(i - 1) > 255 ? 68 : 26));
          else show();
        })();
      },
      reset: function () { clear(); started = false; scene.classList.remove('done'); if (typed) typed.textContent = ''; Array.prototype.forEach.call(reps, function (p) { p.classList.remove('on'); }); }
    };
  }
  all('.stage').forEach(function (stage) {
    var scenes = Array.prototype.slice.call(stage.querySelectorAll('.scene')), seen = false, user = false, onScreen = false, cur = 0, wait = 0;
    var bar = stage.querySelector('.tabs'), tabs = Array.prototype.slice.call(stage.querySelectorAll('.tabs button')), DWELL = 4200;
    var players = scenes.map(function (sc, i) { return player(sc, function () { next(i); }); });
    function next(i) {
      if (user || reduce || i !== cur || tabs.length < 2) return;
      if (bar) { bar.style.setProperty('--dwell', DWELL + 'ms'); bar.classList.remove('auto'); void bar.offsetWidth; bar.classList.add('auto'); }
      clearTimeout(wait);
      wait = setTimeout(function () { if (!user && onScreen) pick((cur + 1) % scenes.length); }, DWELL);
    }
    function pick(k) {
      cur = k; clearTimeout(wait); if (bar) bar.classList.remove('auto');
      scenes.forEach(function (s, i) { s.hidden = i !== k; if (i !== k) players[i].reset(); });
      tabs.forEach(function (b, i) { b.setAttribute('aria-selected', i === k ? 'true' : 'false'); b.tabIndex = i === k ? 0 : -1; });
      if (seen) players[k].play();
    }
    function byUser() { user = true; clearTimeout(wait); if (bar) bar.classList.remove('auto'); }
    tabs.forEach(function (b, i) {
      b.addEventListener('click', function () { byUser(); pick(i); });
      b.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { byUser(); var n = (i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length; tabs[n].focus(); pick(n); }
      });
    });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) {
      onScreen = es[0].isIntersecting;
      if (!onScreen) { clearTimeout(wait); if (bar) bar.classList.remove('auto'); }
      else if (seen && scenes[cur].classList.contains('done')) next(cur);
    }, { threshold: .35 }).observe(stage);
    stage._play = function () { seen = true; onScreen = true; players[cur].play(); };
  });

  /* the orbit: chips on an arc */
  var orbit = document.querySelector('.orbit');
  if (orbit) {
    var chips = orbit.querySelectorAll('.chip');
    /* a gentle arc across the whole width, centre highest, like antigravity's icon row */
    var place = function () {
      var shown = Array.prototype.filter.call(chips, function (el) { return el.offsetParent !== null; });
      var w = orbit.clientWidth, h = orbit.clientHeight, n = shown.length, c = shown.length ? shown[0].offsetWidth : 0;
      var span = w - c - Math.max(16, w * .03) * 2, depth = Math.max(0, h - c - 10);
      for (var k = 0; k < n; k++) {
        var u = n > 1 ? k / (n - 1) * 2 - 1 : 0;
        shown[k].style.setProperty('--x', (u * span / 2).toFixed(1) + 'px');
        shown[k].style.setProperty('--y', (8 + depth * u * u).toFixed(1) + 'px');
        shown[k].style.setProperty('--d', (-k * 0.45).toFixed(2) + 's');
      }
    };
    place(); addEventListener('resize', place);
  }

  /* the phone menu */
  var menu = document.querySelector('.menu'), nav = $('site-nav');
  if (menu && nav) {
    var setMenu = function (open) { menu.setAttribute('aria-expanded', open ? 'true' : 'false'); nav.classList.toggle('open', open); };
    menu.addEventListener('click', function () { setMenu(menu.getAttribute('aria-expanded') !== 'true'); });
    nav.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setMenu(false); });
    addEventListener('resize', function () { if (innerWidth > 960) setMenu(false); });
  }

  /* tiles that enter together arrive one after another */
  all('.grid,.plat,.cloud-h+.cloud').forEach(function (g) {
    Array.prototype.forEach.call(g.children, function (el, i) { if (el.classList.contains('rv')) el.style.setProperty('--stagger', (i % 3) * 70 + 'ms'); });
  });

  /* settle on view */
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.classList.add('in');
      if (e.target._play) e.target._play();
      io.unobserve(e.target);
    });
  }, { rootMargin: '0px 0px -10% 0px' }) : null;
  all('.rv').forEach(function (el) { io ? io.observe(el) : el.classList.add('in'); });
  if (!io) all('.stage').forEach(function (s) { s._play && s._play(); });

  /* fields: short dashes that float upward and step aside for the pointer */
  function field(cv, opts) {
    var ctx = cv.getContext('2d'), dpr = Math.min(window.devicePixelRatio || 1, 2), W = 0, H = 0, P = [], mx = -1e4, my = -1e4, run = false, raf = 0, vis = false;
    function spawn(any) {
      if (opts.ring) {
        var R = Math.min(W, H) * (.32 + Math.random() * .12), t = Math.random() * Math.PI * 2;
        return { ring: true, R: R, t: t, w: .0007 + Math.random() * .0004, x: 0, y: 0, ox: 0, oy: 0, vx: 0, vy: 0, s: 0,
                 a: t + Math.PI / 2, va: 0, l: opts.len[0] + Math.random() * (opts.len[1] - opts.len[0]),
                 c: opts.colors[(Math.random() * opts.colors.length) | 0], o: .35 + Math.random() * .65 };
      }
      return { x: Math.random() * W, y: any ? Math.random() * H : H + 10, vx: 0, vy: 0, s: opts.speed * (.35 + Math.random() * .9),
               a: Math.random() * Math.PI, va: (Math.random() - .5) * .01, l: opts.len[0] + Math.random() * (opts.len[1] - opts.len[0]),
               c: opts.colors[(Math.random() * opts.colors.length) | 0], o: .45 + Math.random() * .55 };
    }
    function draw() {
      ctx.clearRect(0, 0, W, H); ctx.lineCap = 'round'; ctx.lineWidth = opts.w;
      for (var i = 0; i < P.length; i++) {
        var p = P[i], cx = Math.cos(p.a) * p.l / 2, cy = Math.sin(p.a) * p.l / 2;
        ctx.globalAlpha = p.o; ctx.strokeStyle = p.c;
        ctx.beginPath(); ctx.moveTo(p.x - cx, p.y - cy); ctx.lineTo(p.x + cx, p.y + cy); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
    function size() {
      var r = cv.getBoundingClientRect(); W = r.width; H = r.height;
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var n = Math.round(Math.min(opts.max, W * H / opts.area));
      P = []; for (var i = 0; i < n; i++) P.push(spawn(true));
      step(); draw();
    }
    function step() {
      for (var i = 0; i < P.length; i++) {
        var p = P[i];
        if (p.ring) {
          p.t += p.w; p.a = p.t + Math.PI / 2;
          var cx0 = W * (W > 760 ? .8 : .92), cy0 = H * (W > 760 ? .5 : .9), hx = cx0 + Math.cos(p.t) * p.R, hy = cy0 + Math.sin(p.t) * p.R * .9;
          var ex = hx + p.ox - mx, ey = hy + p.oy - my, e2 = ex * ex + ey * ey;
          if (e2 < opts.reach * opts.reach) { var e = Math.sqrt(e2) || 1, g = (opts.reach - e) / opts.reach * 2.2; p.vx += ex / e * g; p.vy += ey / e * g; }
          p.vx += -p.ox * .02; p.vy += -p.oy * .02; p.vx *= .9; p.vy *= .9; p.ox += p.vx; p.oy += p.vy;
          p.x = hx + p.ox; p.y = hy + p.oy;
          continue;
        }
        var dx = p.x - mx, dy = p.y - my, d2 = dx * dx + dy * dy;
        if (d2 < opts.reach * opts.reach) { var d = Math.sqrt(d2) || 1, f = (opts.reach - d) / opts.reach * 1.6; p.vx += dx / d * f; p.vy += dy / d * f; }
        p.vx *= .92; p.vy *= .92; p.x += p.vx; p.y += p.vy - p.s; p.a += p.va;
        if (p.y < -12 || p.x < -20 || p.x > W + 20) P[i] = spawn(false);
      }
    }
    function loop() { step(); draw(); raf = requestAnimationFrame(loop); }
    function start() { if (run || reduce) return; run = true; raf = requestAnimationFrame(loop); }
    function stop() { run = false; cancelAnimationFrame(raf); }
    size();
    var lw = cv.getBoundingClientRect().width, rq = 0;
    addEventListener('resize', function () {
      cancelAnimationFrame(rq);
      rq = requestAnimationFrame(function () { var w = cv.getBoundingClientRect().width; if (Math.abs(w - lw) < 2) return; lw = w; size(); });
    });
    var host = cv.parentElement;
    host.addEventListener('pointermove', function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; });
    host.addEventListener('pointerleave', function () { mx = my = -1e4; });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; vis && !document.hidden ? start() : stop(); }).observe(cv);
    else { vis = true; start(); }
    document.addEventListener('visibilitychange', function () { document.hidden || !vis ? stop() : start(); });
  }
  /* antigravity.google's own particle colours: light #2c64ed #f84242 #ffcf03, dark #7189ff #3074f9 */
  all('canvas.field').forEach(function (cv) {
    field(cv, { max: 150, area: 8000, speed: .2, len: [5, 10], w: 2.4, reach: 130, colors: ['#2c64ed', '#2c64ed', '#f84242', '#ffcf03', '#b2bbc5'] });
  });
  all('canvas.night').forEach(function (cv) {
    var ring = cv.classList.contains('ring');
    field(cv, ring ? { ring: true, max: 260, area: 1500, speed: 0, len: [3, 7], w: 2, reach: 150, colors: ['#7189ff', '#3074f9', '#3074f9', '#ffffff'] }
                   : { max: 120, area: 6000, speed: .12, len: [1.5, 3.5], w: 1.6, reach: 140, colors: ['#7189ff', '#3074f9', '#ffffff', '#ffffff'] });
  });

  /* header: a hairline once the page has scrolled */
  var top = document.querySelector('.top');
  if (top) { var onScroll = function () { top.classList.toggle('scrolled', scrollY > 8); }; onScroll(); addEventListener('scroll', onScroll, { passive: true }); }
})();
