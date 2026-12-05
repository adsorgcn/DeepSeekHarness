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

  /* the stage: type a sentence, then the replies; with tabs, each scene plays when it is shown */
  function player(scene) {
    var full = scene.querySelector('.full'), typed = scene.querySelector('.typed'), reps = scene.querySelectorAll('.rep p');
    var sentence = (scene.getAttribute('data-say') || '').trim(), started = false, timers = [];
    if (full) full.textContent = sentence;
    function clear() { timers.forEach(clearTimeout); timers = []; }
    function show() { Array.prototype.forEach.call(reps, function (p, i) { timers.push(setTimeout(function () { p.classList.add('on'); }, reduce ? 0 : 380 + i * 480)); }); }
    return {
      play: function () {
        if (started) return; started = true;
        if (reduce || !typed) { if (typed) typed.textContent = sentence; show(); return; }
        var i = 0;
        (function tick() {
          typed.textContent = sentence.slice(0, i++);
          if (i <= sentence.length) timers.push(setTimeout(tick, sentence.charCodeAt(i - 1) > 255 ? 68 : 26));
          else show();
        })();
      },
      reset: function () { clear(); started = false; if (typed) typed.textContent = ''; Array.prototype.forEach.call(reps, function (p) { p.classList.remove('on'); }); }
    };
  }
  all('.stage').forEach(function (stage) {
    var scenes = Array.prototype.slice.call(stage.querySelectorAll('.scene')), players = scenes.map(player), seen = false;
    var tabs = Array.prototype.slice.call(stage.querySelectorAll('.tabs button'));
    function pick(k) {
      scenes.forEach(function (s, i) { s.hidden = i !== k; if (i !== k) players[i].reset(); });
      tabs.forEach(function (b, i) { b.setAttribute('aria-selected', i === k ? 'true' : 'false'); b.tabIndex = i === k ? 0 : -1; });
      if (seen) players[k].play();
    }
    tabs.forEach(function (b, i) {
      b.addEventListener('click', function () { pick(i); });
      b.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { var n = (i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length; tabs[n].focus(); pick(n); }
      });
    });
    stage._play = function () { seen = true; var k = scenes.findIndex(function (s) { return !s.hidden; }); players[k < 0 ? 0 : k].play(); };
  });

  /* the orbit: chips on an arc */
  var orbit = document.querySelector('.orbit');
  if (orbit) {
    var chips = orbit.querySelectorAll('.chip');
    var place = function () {
      var w = orbit.clientWidth, h = orbit.clientHeight, n = chips.length;
      var R = Math.max(w * 0.62, 420), cy = R + h * 0.18;
      for (var k = 0; k < n; k++) {
        var a = (-90 - 38) + (76 * k / Math.max(1, n - 1)), rad = a * Math.PI / 180;
        chips[k].style.setProperty('--x', (R * Math.cos(rad)).toFixed(1) + 'px');
        chips[k].style.setProperty('--y', (cy + R * Math.sin(rad)).toFixed(1) + 'px');
        chips[k].style.setProperty('--d', (-k * 0.45).toFixed(2) + 's');
      }
    };
    place(); addEventListener('resize', place);
  }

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
      draw();
    }
    function step() {
      for (var i = 0; i < P.length; i++) {
        var p = P[i], dx = p.x - mx, dy = p.y - my, d2 = dx * dx + dy * dy;
        if (d2 < opts.reach * opts.reach) { var d = Math.sqrt(d2) || 1, f = (opts.reach - d) / opts.reach * 1.6; p.vx += dx / d * f; p.vy += dy / d * f; }
        p.vx *= .92; p.vy *= .92; p.x += p.vx; p.y += p.vy - p.s; p.a += p.va;
        if (p.y < -12 || p.x < -20 || p.x > W + 20) P[i] = spawn(false);
      }
    }
    function loop() { step(); draw(); raf = requestAnimationFrame(loop); }
    function start() { if (run || reduce) return; run = true; raf = requestAnimationFrame(loop); }
    function stop() { run = false; cancelAnimationFrame(raf); }
    size(); addEventListener('resize', size);
    var host = cv.parentElement;
    host.addEventListener('pointermove', function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; });
    host.addEventListener('pointerleave', function () { mx = my = -1e4; });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; vis && !document.hidden ? start() : stop(); }).observe(cv);
    else { vis = true; start(); }
    document.addEventListener('visibilitychange', function () { document.hidden || !vis ? stop() : start(); });
  }
  all('canvas.field').forEach(function (cv) {
    field(cv, { max: 170, area: 7000, speed: .22, len: [4, 9], w: 2, reach: 120, colors: ['#5b7cfa', '#d4a858', '#8e7cf0', '#45b5a6', '#f08a8a', '#9aa0a6'] });
  });
  all('canvas.night').forEach(function (cv) {
    field(cv, { max: 120, area: 6000, speed: .12, len: [1.5, 3], w: 1.6, reach: 140, colors: ['#8ea2ff', '#ffffff', '#e0b96a', '#6f86ff'] });
  });
})();
