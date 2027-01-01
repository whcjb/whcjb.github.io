/* 翻页阅读器（用户 2027-01-01：「任何书都可以用这个打开，翻页浏览」）。外观仿 Internet Archive 的 BookReader：
   黑底、书页居中、宽屏双页、窄屏单页、底部进度条。由 js/hux-blog(.min).js 末段加载，不改任何书卷 layout。
   做法：打开时把本页正文节点**搬进**阅读器（不是复制，经文弹层、脚注等事件照旧），用 CSS 多栏按屏幕分页；关闭时放回原处。
   祖先元素以同 class 的空壳（display:contents）套在外面，各书按祖先写的样式照样生效。
   网址带 #reader 直接打开；#reader-end 打开在末页（从下一章往回翻）。 */
(function () {
  if (window.SiteReader) return;
  var D = document, H = D.documentElement, GAP_TOP = 44, GAP_BOT = 58;
  var seg = location.pathname.replace(/index\.html$/, '').split('/').filter(Boolean);
  var lang = /^(zh|en)$/.test(seg[seg.length - 1]) ? seg.pop() : '';
  var SKIP = 'script,style,link,template,noscript,nav,footer,.navbar,.navbar-custom,.site-lanterns,[id*="popup"],[class*="popup"],[class*="drawer"]';

  function len(e) {                                            // 看得见的正文字数
    if (e.matches(SKIP) || (!e.offsetParent && getComputedStyle(e).display === 'none')) return 0;
    var n = (e.textContent || '').replace(/\s+/g, '').length;
    e.querySelectorAll('script,style,template,noscript').forEach(function (x) { n -= x.textContent.replace(/\s+/g, '').length; });   // 正文框里常夹着整段样式、脚本
    return n;
  }
  function findRoot() {                                        // 从 body 往下走，一直走到装着绝大部分文字的那个框
    var e = D.body, want = /(^|[\s-])(content|body|post-container)(\s|$)/;
    for (;;) {
      var best = null, bl = 0, sum = 0;
      for (var i = 0; i < e.children.length; i++) { var n = len(e.children[i]); sum += n; if (n > bl) { bl = n; best = e.children[i]; } }
      if (!best || bl < sum * .82 || /^(P|TABLE|UL|OL|DL|BLOCKQUOTE)$/.test(best.tagName)) break;
      e = best;
      if (e !== D.body && want.test(e.className || '')) break;
    }
    return e === D.body || len(e) < 400 ? null : e;
  }
  function inBook(p) {                                         // 同一本书里的章页；目录（上级、中英文首页）不算
    if (/^\d/.test(seg[0])) return /^\/\d/.test(p);
    var b = '/' + seg.slice(0, 2).join('/') + '/';
    return p.indexOf(b) === 0 && !/^((zh|en)\/?)?$/.test(p.slice(b.length)) && location.pathname.indexOf(p) !== 0;
  }
  function links(next) {                                       // 上一章 / 下一章
    var re = next ? /(^|[\s_-])next([\s_-]|$)/i : /(^|[\s_-])prev(ious)?([\s_-]|$)/i;
    var tx = next ? /^(下一|Next)|(→|›|»|❯|▶)\s*$/i : /^(上一|Prev)|^\s*(←|‹|«|❮|◀)/i;
    var no = /返回|目录|English|中文|Contents|Back|Home/i, a = D.querySelectorAll('a[href]'), hit = null;
    for (var i = 0; i < a.length; i++) {
      var x = a[i], t = (x.textContent || '').trim();
      if (x.origin !== location.origin || x.pathname === location.pathname || no.test(t) || !inBook(x.pathname)) continue;
      if (x.closest('.navbar,footer,.rd')) continue;
      if (x.rel === (next ? 'next' : 'prev') || re.test(x.className) || (x.parentNode && re.test(x.parentNode.className || ''))) return x.pathname;
      if (!hit && t.length < 80 && tx.test(t)) hit = x.pathname;
    }
    return hit;
  }
  function home() {                                            // 本书目录
    var p = location.pathname.replace(/index\.html$/, '').split('/').filter(Boolean);
    var l = /^(zh|en)$/.test(p[p.length - 1]) ? p.pop() : '';
    p.pop();
    var back = D.querySelectorAll('a[href]');
    for (var i = 0; i < back.length; i++) {
      var t = (back[i].textContent || '').trim();
      if (/返回|目录|Contents/.test(t) && t.length < 40 && back[i].origin === location.origin && !back[i].closest('.navbar,footer') &&
          location.pathname.indexOf(back[i].pathname) === 0 && back[i].pathname !== location.pathname) return back[i].pathname;
    }
    return p.length > 1 || (p.length && !/^\d/.test(p[0])) ? '/' + p.join('/') + '/' + (l && p[p.length - 1] !== l ? l + '/' : '') : null;
  }

  var root, box, view, flow, end, mark, saved, fixed = [], margins = [], W = 0, pageW = 0, pageH = 0, step = 1, total = 1, cur = 0, pad = 0, scale = 1, base = 1, zoom = 1, side = [0, 0], y0 = 0, opened = false;
  var $ = function (c) { return box.querySelector('.rd-' + c); };

  function css() {
    if (D.getElementById('rd-css')) return;
    var s = D.createElement('style'); s.id = 'rd-css';
    s.textContent =
      '.rd-open{position:fixed;left:14px;bottom:18px;z-index:900;display:flex;align-items:center;gap:6px;height:36px;padding:0 13px 0 11px;border:0;border-radius:18px;' +
      'background:rgba(28,28,28,.84);color:#fff;font:14px/1 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;cursor:pointer;box-shadow:0 2px 9px rgba(0,0,0,.28)}' +
      '.rd-open svg{width:17px;height:17px}.rd-on .rd-open{display:none}' +
      'html.rd-on,html.rd-on body{overflow:hidden!important}' +
      '.rd{position:fixed;inset:0;z-index:9000;background:#111;color:#ddd;font:14px/1.4 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;-webkit-user-select:none;user-select:none;touch-action:pan-y pinch-zoom;text-align:left}' +
      '.rd-bar{position:absolute;left:0;right:0;display:flex;align-items:center;gap:4px;padding:0 10px;box-sizing:border-box}' +
      '.rd-top{top:0;height:' + GAP_TOP + 'px}.rd-bot{bottom:0;height:' + GAP_BOT + 'px;padding-bottom:env(safe-area-inset-bottom)}' +
      '.rd-title{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:0 6px;font-size:14px;color:#cfcfcf}' +
      '.rd-bar button{flex:none;min-width:38px;height:38px;border:0;border-radius:6px;background:none;color:#e6e6e6;font:inherit;font-size:16px;cursor:pointer;padding:0 8px}' +
      '.rd-bar button:hover{background:#2c2c2c}.rd-bar button[disabled]{opacity:.3}' +
      '.rd-range{flex:1;min-width:0;accent-color:#d8d8d8;height:30px;margin:0 6px}' +
      '.rd-no{flex:none;min-width:74px;text-align:center;font-size:13px;color:#bbb;font-variant-numeric:tabular-nums}' +
      '.rd-sheet{position:absolute;overflow:hidden;box-shadow:0 0 0 1px rgba(0,0,0,.5),0 6px 30px rgba(0,0,0,.75);-webkit-user-select:text;user-select:text;color:#222;border-radius:2px}' +
      '.rd-sheet.two:after{content:"";position:absolute;top:0;bottom:0;left:50%;width:70px;margin-left:-35px;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(0,0,0,.13) 48%,rgba(0,0,0,.2) 50%,rgba(0,0,0,.1) 52%,transparent)}' +
      '.rd-flow{position:absolute;column-fill:auto;transition:transform .26s ease-out}.rd-flow.now{transition:none}' +
      '.rd-shell{display:contents!important}' +
      '.rd-root{transition:none!important;display:block!important;position:static!important;float:none!important;width:auto!important;max-width:none!important;min-width:0!important;height:auto!important;min-height:0!important;max-height:none!important;' +
      'margin:0!important;padding-top:0!important;padding-bottom:0!important;box-sizing:border-box!important;border:0!important;box-shadow:none!important;background:none!important;transform:none!important;overflow:visible!important;columns:auto!important;left:auto!important;right:auto!important}' +
      '.rd-root,.rd-root *{content-visibility:visible!important;box-shadow:none!important;backdrop-filter:none!important;-webkit-backdrop-filter:none!important;animation:none!important}'+
      '.rd-root:before,.rd-root:after,.rd-root .rd-in:before,.rd-root .rd-in:after{display:none!important}.rd-root .rd-in{background:none!important;display:block!important;width:auto!important;max-width:none!important;min-width:0!important;margin-left:0!important;margin-right:0!important;padding-left:0!important;padding-right:0!important;float:none!important;position:static!important;box-shadow:none!important;border-left:0!important;border-right:0!important}' +
      '.rd-root .rd-w{width:auto!important;max-width:100%!important;min-width:0!important;margin-left:0!important;margin-right:0!important;box-sizing:border-box}' +
      '.rd-root .rd-ov{overflow:visible!important;max-height:none!important}.rd-root .rd-tall{height:auto!important}.rd-root .rd-blk{display:block!important}.rd-root .rd-1col{columns:auto!important}.rd-root .rd-hide{display:none!important}' +
      '.rd-root img,.rd-root svg{max-width:100%;max-height:var(--rd-h);break-inside:avoid}' +
      '.rd-root p{orphans:2;widows:2}.rd-root .rd-st{position:static!important}' +
      // 马太亨利、布里奇斯：网页上折起来的注释和经文，阅读器里一律展开
      '.rd-root .mh-unit-body,.rd-root .bridges-body{display:block!important}.rd-root .mh-expand-tab,.rd-root .bridges-toggle,.rd-root .bridges-scripture:after{display:none!important}' +
      '.rd-root .mh-verse,.rd-root .bridges-scripture{max-height:none!important;overflow:visible!important;padding-right:0!important}.rd-root .bridges-scripture{background:none!important}' +
      // 暗色：整张书页反相再把色相转回来，各书配色不用逐本改；彩色图片再反一次回到原色
      '.rd-dark .rd-sheet,.rd-dark .rd-face,.rd-dark .rd-photo,html.rd-dark #scripture-popup{filter:invert(.89) hue-rotate(180deg)}.rd-dark .rd-sheet{box-shadow:none}.rd-dark .rd-photo .rd-photo{filter:none}' +
      '.rd-dark .rd-sheet.two:after{background:linear-gradient(90deg,transparent,rgba(255,255,255,.5) 48%,rgba(255,255,255,.75) 50%,rgba(255,255,255,.4) 52%,transparent)}' +
      // 翻书：盖在书页上的一层，里面一张静止的旧页、一张绕中缝转的书页（正反两面）
      '.rd-turn{position:absolute;perspective:2600px;pointer-events:none;visibility:hidden}.rd-turn.on{visibility:visible}' +
      '.rd-leaf{position:absolute;top:0;left:50%;width:50%;height:100%;transform-origin:0 50%;transform-style:preserve-3d}' +
      '.rd-face{position:absolute;inset:0;overflow:hidden;color:#222;backface-visibility:hidden;-webkit-backface-visibility:hidden}.rd-face.back{transform:rotateY(180deg)}' +
      '.rd-face.still{width:50%;right:auto}.rd-face.still.right{left:50%}' +
      '.rd-face:after{content:"";position:absolute;top:0;bottom:0;left:0;width:35px;background:linear-gradient(90deg,rgba(0,0,0,.2),rgba(0,0,0,.1) 8%,transparent)}' +
      '.rd-face.back:after,.rd-face.still:not(.right):after{left:auto;right:0;background:linear-gradient(270deg,rgba(0,0,0,.2),rgba(0,0,0,.13) 8%,transparent)}' +
      '.rd-shade{position:absolute;inset:0;background:#000;opacity:0}.rd-dark .rd-shade{background:#fff}' +
      '.rd-pn{position:absolute;bottom:9px;font:12px/1 Georgia,serif;color:#8a8a8a;pointer-events:none}' +
      '.rd-toc{position:absolute;top:' + GAP_TOP + 'px;bottom:' + GAP_BOT + 'px;left:0;width:min(330px,84vw);background:#1d1d1d;overflow:auto;transform:translateX(-102%);visibility:hidden;transition:transform .2s,visibility .2s;z-index:3;padding:8px 0;box-sizing:border-box}' +
      '.rd-toc.on{transform:none;visibility:visible}.rd-toc a{display:block;padding:9px 16px;color:#ddd;text-decoration:none;font-size:14px;line-height:1.45;cursor:pointer}' +
      '.rd-toc a:hover{background:#2e2e2e}.rd-toc a.l2{padding-left:30px;color:#b9b9b9}.rd-toc b{display:block;padding:10px 16px 6px;color:#8c8c8c;font-weight:400;font-size:12px}' +
      '@media(max-width:600px){.rd-bar{padding:0 4px;gap:0}.rd-no{min-width:60px}}' +
      '@media(prefers-reduced-motion:reduce){.rd-flow,.rd-toc{transition:none}}' +
      '@media print{.rd-open{display:none!important}}';
    D.head.appendChild(s);
  }

  /* 位置用「页首那个字」来记：改字号、转屏、开关阅读器后都回到同一个字 */
  function caret(x, y) {
    var r = null, p;
    if (D.caretPositionFromPoint && (p = D.caretPositionFromPoint(x, y))) { r = D.createRange(); r.setStart(p.offsetNode, p.offset); }
    else if (D.caretRangeFromPoint) r = D.caretRangeFromPoint(x, y);
    return r && root.contains(r.startContainer) ? { n: r.startContainer, o: r.startOffset } : null;
  }
  function rectOf(a) {
    if (!a || !a.n.isConnected) return null;
    var r = D.createRange(), n = a.n, L = n.nodeType === 3 ? n.length : n.childNodes.length, o = Math.min(a.o, L);
    try { if (n.nodeType === 3) { r.setStart(n, Math.max(0, Math.min(o, L - 1))); r.setEnd(n, Math.min(L, Math.max(0, Math.min(o, L - 1)) + 1)); } else r.selectNodeContents(n); } catch (e) { return null; }
    var q = r.getClientRects();
    for (var i = 0; i < q.length; i++) if (q[i].width || q[i].height) return q[i];
    return n.nodeType === 1 ? n.getBoundingClientRect() : null;
  }
  function here() {                                            // 当前页最上面的字
    var b = view.getBoundingClientRect();
    for (var y = b.top + pad + 6; y < b.bottom - pad; y += 14)
      for (var x = b.left + pad + 4; x < b.left + pageW - pad; x += 60) { var c = caret(x, y), r = c && rectOf(c); if (r && r.left >= b.left - 2 && r.left < b.left + pageW) return c; }
    return null;
  }
  function pageOf(r) { return Math.max(0, Math.min(total - 1, Math.floor((r.left - flow.getBoundingClientRect().left + 2) / pageW))); }

  function layout(keep) {
    dropFaces();
    var vw = H.clientWidth, vh = window.innerHeight, small = vw < 700;
    step = vw >= 1000 && vw > vh ? 2 : 1;
    pageH = vh - GAP_TOP - GAP_BOT;
    pageW = Math.floor(step === 2 ? Math.min((vw - 40) / 2, pageH * .86) : small ? vw : Math.min(vw - 40, pageH * .8));
    pad = small ? 20 : Math.round(Math.min(52, pageW * .085));
    W = pageW - pad * 2;
    var h = pageH - pad - (small ? 30 : pad), st = view.style;
    st.width = pageW * step + 'px'; st.height = pageH + 'px'; st.top = GAP_TOP + 'px'; st.left = Math.round((vw - pageW * step) / 2) + 'px';
    view.classList.toggle('two', step === 2);
    var f = flow.style; f.left = pad + 'px'; f.top = pad + 'px'; f.width = W + 'px'; f.height = h + 'px';
    f.columnWidth = W + 'px'; f.columnGap = pad * 2 + 'px';
    base = 1; side = [0, 0]; set(h);
    var m = body(); base = m < 15.5 ? 16.5 / m : m > 21 ? 19 / m : 1;     // 印本版式的字号多按屏宽定，放进书页会过大或过小：先归到正常大小，再乘读者选的倍数
    set(h); fit();
    for (var t = 0; t < 3; t++) { var o = spill(); if (o[0] < 3 && o[1] < 3) break; side = [Math.min(W * .24, side[0] + o[0]), Math.min(W * .3, side[1] + o[1])]; set(h); }
    flow.classList.add('now'); f.transform = 'none';
    total = Math.max(1, Math.round((end.getBoundingClientRect().left - flow.getBoundingClientRect().left) / pageW) + 1);
    var r = rectOf(keep);
    $('range').max = Math.ceil(total / step) - 1;
    go(r ? pageOf(r) : Math.min(cur, total - 1), true);
    idle = setTimeout(makeFaces, 700);
  }
  function set(h) {
    zoom = scale * base;
    root.style.setProperty('zoom', zoom); root.style.setProperty('--rd-h', Math.floor((h - 4) / zoom) + 'px');
    root.style.setProperty('padding-left', side[0] / zoom + 'px', 'important'); root.style.setProperty('padding-right', side[1] / zoom + 'px', 'important');
  }
  function body() {                                            // 正文字号：字数最多的那一档
    var c = {}, best = 16, n = 0, ps = root.querySelectorAll('p,li,div'), gap = Math.max(1, Math.floor(ps.length / 200));
    for (var i = 0; i < ps.length; i += gap) { if (ps[i].tagName === 'DIV' && ps[i].children.length > 3) continue; var f = parseFloat(getComputedStyle(ps[i]).fontSize); c[f] = (c[f] || 0) + ps[i].textContent.length; if (c[f] > n) { n = c[f]; best = f; } }
    return best;
  }
  function wideOf(e) { var q = e.getClientRects(), m = 0; for (var i = 0; i < q.length; i++) m = Math.max(m, q[i].width); return m; }   // 跨页的框 offsetWidth 会把各页加起来
  function spill() {                                           // 页边旁注伸出版心多少（左、右）：给它让出位置
    var f = flow.getBoundingClientRect(), l = [], r = [];
    margins.forEach(function (e) {
      var q = e.getClientRects(); if (!q.length || !e.textContent.trim()) return;
      var c = q[0], x = c.left - f.left, g = getComputedStyle(e), p = (x + 2) / pageW;
      p = (parseFloat(g.marginLeft) < -20 ? Math.ceil(p - .15) : parseFloat(g.marginRight) < -20 ? Math.floor(p) : Math.round(p + (c.width / 2 - W / 2) / pageW)) * pageW;
      l.push(p - x); r.push(x + c.width - p - W);
    });
    function top(a) { a.sort(function (x, y) { return y - x; }); return Math.max(0, a[Math.floor(a.length * .02)] || 0); }
    return [top(l), top(r)];
  }
  function fit() {                                            // 过宽的表缩到页宽；比一页还高的滚动框放开，才能跨页
    root.querySelectorAll('.rd-ov').forEach(function (e) { e.classList.remove('rd-ov'); });
    root.querySelectorAll('[data-rd-z]').forEach(function (e) { e.style.zoom = ''; e.removeAttribute('data-rd-z'); });
    fixed.forEach(function (e) { e.classList.add('rd-ov'); });
    root.querySelectorAll('.rd-w').forEach(function (e) { e.classList.remove('rd-w'); });
    var wide = [];
    root.querySelectorAll('div,section,article,p,blockquote,ul,ol,dl,figure,h1,h2,h3,h4').forEach(function (e) { if (!e.closest('table,svg') && wideOf(e) > W + 2) wide.push(e); });
    wide.forEach(function (e) { e.classList.add('rd-w'); });
    root.querySelectorAll('table,pre').forEach(function (t) {
      if (t.parentElement.closest('table')) return;
      var w = Math.max(wideOf(t), t.tBodies && t.tBodies[0] ? wideOf(t.tBodies[0]) : 0, t.tagName === 'PRE' ? t.scrollWidth * zoom : 0);
      if (w > W + 2) { t.style.zoom = Math.max(.45, W / w); t.setAttribute('data-rd-z', 1); }
    });
  }
  function go(p, now) {
    p = Math.max(0, Math.min(total - 1, p)); cur = p - p % step;
    flow.classList.toggle('now', !!now);
    flow.style.transform = 'translateX(' + (-cur * pageW) + 'px)';
    var last = Math.min(total, cur + step);
    $('no').textContent = (step === 2 && last > cur + 1 ? (cur + 1) + '–' + last : cur + 1) + ' / ' + total;
    $('range').value = cur / step;
    var pn = box.querySelectorAll('.rd-pn');
    pn[0].textContent = cur + 1; pn[0].style.cssText = step === 2 ? 'left:' + pad + 'px' : 'left:0;right:0;text-align:center';
    pn[1].textContent = step === 2 && cur + 1 < total ? cur + 2 : ''; pn[1].style.cssText = 'right:' + pad + 'px';
    $('prev').disabled = !cur && !prevUrl; $('next').disabled = cur + step >= total && !nextUrl;
  }
  /* 翻书动画（双页时）。正反两面和静止的旧页各用一份正文副本，翻的时候只移动位置，不重排。
     副本在打开后空闲时备好；字号、窗口一变就作废重建。章太长（副本太重）或系统要求减弱动态时退回滑动。 */
  var turnBox = null, faces = null, flip = null, idle = 0;
  function dropFaces() { clearTimeout(idle); if (flip) flip.stop(); if (turnBox) turnBox.remove(); turnBox = faces = null; }
  function canFlip() { return step === 2 && total <= 130 && root.getElementsByTagName('*').length < 9000 && !matchMedia('(prefers-reduced-motion:reduce)').matches && !!Element.prototype.animate; }
  function makeFaces() {
    if (faces || !opened || !canFlip()) return;
    turnBox = D.createElement('div'); turnBox.className = 'rd-turn'; turnBox.setAttribute('aria-hidden', 'true');
    ['left', 'top', 'width', 'height'].forEach(function (k) { turnBox.style[k] = view.style[k]; });
    var leaf = D.createElement('div'); leaf.className = 'rd-leaf';
    function face(c, into) {
      var f = D.createElement('div'), copy = flow.cloneNode(true), n = D.createElement('span'), sh = D.createElement('div');
      copy.querySelectorAll('script,iframe,audio,video').forEach(function (x) { x.remove(); });
      f.className = 'rd-face ' + c; f.style.background = view.style.background; copy.classList.add('now'); n.className = 'rd-pn'; sh.className = 'rd-shade';
      f.appendChild(copy); f.appendChild(n); f.appendChild(sh); into.appendChild(f);
      return { el: f, shade: sh, show: function (p) {
        copy.style.transform = 'translateX(' + (-p * pageW) + 'px)'; n.textContent = p < total ? p + 1 : '';
        n.style.cssText = (p % 2 ? 'right:' : 'left:') + pad + 'px';
      } };
    }
    faces = { still: face('still', turnBox), front: face('front', leaf), back: face('back', leaf), leaf: leaf };
    turnBox.appendChild(leaf); box.insertBefore(turnBox, view.nextSibling);
  }
  function turnLeaf(d) {
    var from = cur, low = d > 0 ? cur : cur - 2, t = 620, ease = 'cubic-bezier(.45,.05,.35,1)';
    faces.front.show(low + 1); faces.back.show(low + 2); faces.still.show(d > 0 ? from : from + 1);
    faces.still.el.classList.toggle('right', d < 0);
    turnBox.classList.add('on'); go(from + d * 2, true);
    var a = d > 0 ? 0 : -180, b = d > 0 ? -180 : 0;
    var run = [faces.leaf.animate([{ transform: 'rotateY(' + a + 'deg)' }, { transform: 'rotateY(' + b + 'deg)' }], { duration: t, easing: ease, fill: 'both' })];
    [faces.front, faces.back].forEach(function (f) { run.push(f.shade.animate([{ opacity: 0 }, { opacity: .2 }, { opacity: 0 }], { duration: t, easing: ease })); });
    run.push(faces.still.shade.animate([{ opacity: 0 }, { opacity: .1 }], { duration: t, easing: ease }));
    flip = { stop: function () { flip = null; run.forEach(function (x) { x.onfinish = null; x.cancel(); }); if (turnBox) turnBox.classList.remove('on'); } };
    run[0].onfinish = flip.stop;
  }
  var prevUrl, nextUrl, homeUrl;
  function turn(d) {
    if (d > 0 && cur + step >= total) { if (nextUrl) location.href = nextUrl + '#reader'; else go(cur); return; }
    if (d < 0 && !cur) { if (prevUrl) location.href = prevUrl + '#reader-end'; else go(0); return; }
    if (flip) { flip.stop(); go(cur + d * step, true); return; }          // 连着快翻：不等动画
    makeFaces();
    if (faces) turnLeaf(d); else go(cur + d * step);
  }

  function toc() {
    var t = $('toc'), n = 0; t.textContent = '';
    function add(tx, fn, c) { var a = D.createElement('a'); a.textContent = tx; if (c) a.className = c; a.onclick = function () { t.classList.remove('on'); fn(); }; t.appendChild(a); }
    function nav(u, h) { return function () { location.href = u + (h || ''); }; }
    if (homeUrl) add('全书目录', nav(homeUrl));
    if (prevUrl) add('← 上一章', nav(prevUrl, '#reader'));
    if (nextUrl) add('下一章 →', nav(nextUrl, '#reader'));
    root.querySelectorAll('h1,h2,h3,h4').forEach(function (h) {
      var s = (h.textContent || '').replace(/\s+/g, ' ').trim();
      if (!s || !h.getClientRects().length) return;
      if (!n++) { var b = D.createElement('b'); b.textContent = '本章'; t.appendChild(b); }
      add(s.length > 70 ? s.slice(0, 70) + '…' : s, function () { go(pageOf(h.getBoundingClientRect())); }, /H[34]/.test(h.tagName) ? 'l2' : '');
    });
  }

  function photos() {                                          // 认出彩色图片；黑白的木刻、线图随书页一起反相
    function test(e, src) {
      var i = new Image();
      i.onload = function () {
        try {
          var c = D.createElement('canvas'), g = c.getContext('2d'), n = 0; c.width = c.height = 24; g.drawImage(i, 0, 0, 24, 24);
          var d = g.getImageData(0, 0, 24, 24).data;
          for (var k = 0; k < d.length; k += 4) if (d[k + 3] > 128 && Math.max(d[k], d[k + 1], d[k + 2]) - Math.min(d[k], d[k + 1], d[k + 2]) > 36) n++;
          if (n > 86 && opened) { e.classList.add('rd-photo'); dropFaces(); }
        } catch (_) { if (opened) { e.classList.add('rd-photo'); dropFaces(); } }
      };
      i.src = src;
    }
    root.querySelectorAll('img').forEach(function (e) { if (e.currentSrc || e.src) test(e, e.currentSrc || e.src); });
    root.querySelectorAll('div,section,header,figure').forEach(function (e) {
      var m = getComputedStyle(e).backgroundImage.match(/url\("?([^")]+)/); if (m && !/svg/.test(m[1])) test(e, m[1]);
    });
  }
  function paper() {                                           // 书页底色取正文原来的底色；没有就用白
    for (var e = root; e; e = e.parentElement) {
      var m = getComputedStyle(e).backgroundColor.match(/[\d.]+/g);
      if (m && (m.length < 4 || +m[3] > .9) && +m[0] + +m[1] + +m[2] > 560) return 'rgb(' + m.slice(0, 3) + ')';
    }
    return '#fff';
  }

  function open(at) {
    if (opened) return;
    root = findRoot(); if (!root) return;
    opened = true; css();
    y0 = window.pageYOffset;
    var bg = paper(), rr = root.getBoundingClientRect(), keep = null;
    if (!at && rr.top < 0) for (var y = 70; y < 400 && !keep; y += 20) keep = caret(rr.left + rr.width / 2, y);
    prevUrl = links(false); nextUrl = links(true); homeUrl = home();
    box = D.createElement('div'); box.className = 'rd';
    box.innerHTML = '<div class="rd-bar rd-top"><button class="rd-menu" title="目录">☰</button><div class="rd-title"></div><button class="rd-sm" title="缩小字号">A−</button><button class="rd-lg" title="放大字号">A+</button><button class="rd-tone" title="暗色 / 亮色">◐</button><button class="rd-full" title="全屏">⛶</button><button class="rd-x" title="关闭">✕</button></div>' +
      '<div class="rd-sheet"><div class="rd-flow now"></div><span class="rd-pn"></span><span class="rd-pn"></span></div>' +
      '<div class="rd-bar rd-bot"><button class="rd-prev" title="上一页">❮</button><input class="rd-range" type="range" min="0" value="0" aria-label="页码"><span class="rd-no"></span><button class="rd-next" title="下一页">❯</button></div><div class="rd-toc"></div>';
    view = $('sheet'); flow = $('flow'); view.style.background = bg;
    $('title').textContent = D.title.replace(/\s+[-|–—]\s+[^-|–—]*$/, '') || D.title;
    // 祖先空壳
    var chain = [], e, into = flow;
    for (e = root.parentElement; e && e !== D.body; e = e.parentElement) chain.unshift(e);
    chain.forEach(function (a) { var c = D.createElement(a.tagName); c.className = a.className + ' rd-shell'; if (a.id) c.id = a.id; if (a.lang) c.lang = a.lang; into.appendChild(c); into = c; });
    var cs = getComputedStyle(root.parentElement); flow.style.fontSize = cs.fontSize; flow.style.lineHeight = cs.lineHeight; flow.style.fontFamily = cs.fontFamily; flow.style.color = cs.color;
    mark = D.createComment('reader'); saved = root.getAttribute('style');
    fixed = []; margins = [];
    root.querySelectorAll('*').forEach(function (x) {
      if (x.closest('svg') && x.tagName !== 'svg') return;
      var s = getComputedStyle(x);
      if (s.position === 'fixed' || (/(^|[\s_-])(nav|pager|prevnext|chrome)([\s_-]|$)/.test(x.className || '') && x.querySelector('a') && len(x) < 200)) x.classList.add('rd-hide');
      if (s.position === 'absolute' || (s.float !== 'none' && (parseFloat(s.marginRight) < -20 || parseFloat(s.marginLeft) < -20))) margins.push(x);
      if (/auto|scroll|hidden/.test(s.overflowX + s.overflowY)) { fixed.push(x); if (x.scrollHeight > x.clientHeight + 2 && x.clientHeight > 150) x.classList.add('rd-tall'); }
      if (s.position === 'sticky') x.classList.add('rd-st');
      if (s.display === 'inline-block' && x.offsetHeight > 300) x.classList.add('rd-blk');
      if (s.columnCount !== 'auto' || s.columnWidth !== 'auto') x.classList.add('rd-1col');
    });
    // 正文里再套的整章外框（印本版式的「纸」）：去掉它自己的宽度和边距，只用阅读器的页边
    for (var q = root, all = len(root);;) {
      var k = null; for (var i = 0; i < q.children.length; i++) if (/^(DIV|SECTION|ARTICLE|MAIN)$/.test(q.children[i].tagName) && len(q.children[i]) > all * .6) k = q.children[i];
      if (!k) break; k.classList.add('rd-in'); q = k;
    }
    root.parentNode.insertBefore(mark, root);
    H.classList.add('rd-on'); D.body.appendChild(box);
    into.appendChild(root); root.classList.add('rd-root');
    end = D.createElement('div'); end.style.cssText = 'height:1px;clear:both'; flow.appendChild(end);
    try { scale = +localStorage.getItem('rd-scale') || 1; } catch (_) {}
    cur = 0; layout(keep); if (at === 'end') go(total - 1, true);
    wire();
    try { if (localStorage.getItem('rd-tone') === 'dark') { H.classList.add('rd-dark'); photos(); } } catch (_) {}
    if (D.fonts) D.fonts.ready.then(function () { if (opened) layout(cur ? here() : null); });
    root.querySelectorAll('img').forEach(function (i) { if (!i.complete) { i.loading = 'eager'; i.addEventListener('load', relay); } });
    if (!/^#reader/.test(location.hash)) history.pushState(null, '', '#reader');
  }
  var timer;
  function refold() { setTimeout(function () { if (opened && Math.round((end.getBoundingClientRect().left - flow.getBoundingClientRect().left) / pageW) + 1 !== total) relay(); }, 400); }   // 点开折叠内容后重新分页
  function relay() { if (!opened) return; clearTimeout(timer); timer = setTimeout(function () { if (opened) layout(cur ? here() : null); }, 120); }

  function close() {
    if (!opened) return;
    dropFaces();
    var k = cur ? here() : null; opened = false;
    if (D.fullscreenElement) D.exitFullscreen();
    fixed.forEach(function (e) { e.classList.remove('rd-ov'); });
    root.querySelectorAll('[data-rd-z]').forEach(function (e) { e.style.zoom = ''; e.removeAttribute('data-rd-z'); });
    root.querySelectorAll('.rd-1col,.rd-hide,.rd-in,.rd-w,.rd-tall,.rd-blk,.rd-st').forEach(function (e) { e.classList.remove('rd-1col', 'rd-hide', 'rd-in', 'rd-w', 'rd-tall', 'rd-blk', 'rd-st'); });
    root.classList.remove('rd-root');
    if (saved === null) root.removeAttribute('style'); else root.setAttribute('style', saved);
    mark.parentNode.replaceChild(root, mark);
    box.remove(); H.classList.remove('rd-on', 'rd-dark'); root.querySelectorAll('.rd-photo').forEach(function (e) { e.classList.remove('rd-photo'); });
    root.removeEventListener('click', refold); D.removeEventListener('keydown', key, true); window.removeEventListener('resize', relay);
    if (/^#reader/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
    var r = rectOf(k);
    window.scrollTo({ top: r ? r.top + window.pageYOffset - 90 : 0, behavior: 'instant' });
  }

  function key(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key, d = { ArrowRight: 1, PageDown: 1, ' ': e.shiftKey ? -1 : 1, ArrowDown: 1, ArrowLeft: -1, PageUp: -1, ArrowUp: -1 }[k];
    if (k === 'Escape') close(); else if (k === 'Home') go(0); else if (k === 'End') go(total - 1); else if (d && !/^(INPUT|TEXTAREA)$/.test((e.target || {}).tagName) || d && e.target.type === 'range') turn(d); else return;
    e.preventDefault(); e.stopPropagation();
  }
  function size(d) {
    var k = here(); scale = Math.max(.8, Math.min(1.8, Math.round((scale + d) * 10) / 10));
    try { localStorage.setItem('rd-scale', scale); } catch (_) {}
    layout(cur ? k : null);
  }
  function wire() {
    $('x').onclick = close; $('prev').onclick = function () { turn(-1); }; $('next').onclick = function () { turn(1); };
    $('sm').onclick = function () { size(-.1); }; $('lg').onclick = function () { size(.1); };
    $('tone').onclick = function () { var d = H.classList.toggle('rd-dark'); try { localStorage.setItem('rd-tone', d ? 'dark' : ''); } catch (_) {} if (d) photos(); };
    $('menu').onclick = function () { var t = $('toc'); if (!t.classList.contains('on')) toc(); t.classList.toggle('on'); };
    if (!H.requestFullscreen) $('full').style.display = 'none';
    else $('full').onclick = function () { D.fullscreenElement ? D.exitFullscreen() : H.requestFullscreen(); };
    $('range').oninput = function () { go(this.value * step, true); };
    D.addEventListener('keydown', key, true); window.addEventListener('resize', relay);
    var sx, sy, st = 0, drag = 0, moved = false, wheelT = 0;
    root.addEventListener('click', refold);
    box.addEventListener('click', function (e) {
      var t = e.target;
      if (t.closest('.rd-bar,.rd-toc')) return;
      if ($('toc').classList.contains('on')) { $('toc').classList.remove('on'); return; }
      var a = t.closest('a[href]');
      if (a) {
        var h = a.getAttribute('href'), to = a.hash && a.pathname === location.pathname && D.getElementById(decodeURIComponent(a.hash.slice(1)));
        if (to && root.contains(to)) { e.preventDefault(); go(pageOf(to.getClientRects()[0] || to.getBoundingClientRect())); }
        else if (h && h[0] === '#') e.preventDefault();
        return;
      }
      if (moved || e.defaultPrevented || String(getSelection())) return;
      if (t.closest('button,input,select,summary,label,[onclick],[role=button]') || getComputedStyle(t).cursor === 'pointer') return;
      var x = e.clientX / H.clientWidth;
      if (x > .6) turn(1); else if (x < .4) turn(-1);
    });
    view.addEventListener('touchstart', function (e) { drag = e.touches.length === 1 ? 1 : 0; moved = false; if (drag) { sx = e.touches[0].clientX; sy = e.touches[0].clientY; st = Date.now(); } }, { passive: true });
    view.addEventListener('touchmove', function (e) {
      if (!drag || String(getSelection())) return;
      var dx = e.touches[0].clientX - sx, dy = e.touches[0].clientY - sy;
      if (drag === 1) { if (Math.abs(dx) < 8 && Math.abs(dy) < 8) return; drag = Math.abs(dx) > Math.abs(dy) ? 2 : 0; if (!drag) return; }
      moved = true; if (canFlip()) return;                     // 双页：松手后翻书，不跟手滑
      flow.classList.add('now'); flow.style.transform = 'translateX(' + (-cur * pageW + dx) + 'px)';
    }, { passive: true });
    view.addEventListener('touchend', function (e) {
      if (drag !== 2) return; drag = 0;
      var dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > pageW * .18 || (Math.abs(dx) > 30 && Date.now() - st < 300)) { flow.classList.remove('now'); turn(dx < 0 ? 1 : -1); } else go(cur);
    });
    box.addEventListener('wheel', function (e) {
      if (e.ctrlKey || e.target.closest('.rd-toc')) return;
      e.preventDefault(); var d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY, n = Date.now();
      if (Math.abs(d) < 8 || n - wheelT < 420) return; wheelT = n; turn(d > 0 ? 1 : -1);
    }, { passive: false });
    view.addEventListener('scroll', function () {              // 浏览器「页内查找」会横向滚动书页：换算成翻页
      var x = view.scrollLeft; if (!x && !view.scrollTop) return;
      view.scrollLeft = 0; view.scrollTop = 0; if (x) go(cur + Math.round(x / pageW), true);
    });
  }

  function button(fn) {
    css();
    var b = D.createElement('button'); b.className = 'rd-open'; b.type = 'button'; b.title = '翻页阅读';
    b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 6c-2-1.6-5-2-9-2v14c4 0 7 .4 9 2 2-1.6 5-2 9-2V4c-4 0-7 .4-9 2zM12 6v14"/></svg>翻页阅读';
    b.onclick = fn; D.body.appendChild(b);
  }
  function firstChapter() {                                    // 书卷首页：第一篇
    var p = location.pathname.replace(/index\.html$/, ''), a = D.querySelectorAll('a[href]');
    for (var i = 0; i < a.length; i++) {
      var q = a[i].pathname;
      if (a[i].origin !== location.origin || a[i].closest('.navbar,footer') || q.indexOf(p) || q === p || /\.\w+$/.test(q)) continue;
      if (/^(zh|en)\/$/.test(q.slice(p.length)) || /verse-index/.test(q)) continue;
      return q;
    }
  }
  window.SiteReader = { open: open, close: close, info: function () { return { root: root && root.className, total: total, cur: cur, side: side, W: W, pageW: pageW, step: step, faces: !!faces, flipping: !!flip, prev: prevUrl, next: nextUrl, home: homeUrl }; }, go: go, turn: turn, findRoot: findRoot, first: firstChapter };
  if (seg.length === 2 && !/^\d/.test(seg[0])) {
    var f = firstChapter();
    if (f) { button(function () { location.href = f + '#reader'; }); return; }
  }
  if (!findRoot()) return;
  button(function () { open(); });
  window.addEventListener('popstate', function () { if (/^#reader/.test(location.hash)) open(location.hash === '#reader-end' ? 'end' : 'start'); else close(); });
  if (/^#reader/.test(location.hash)) open(location.hash === '#reader-end' ? 'end' : 'start');
})();
