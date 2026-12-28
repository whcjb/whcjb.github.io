/* 2027 新年整屏开场（首页以外的页面统一用这一个；用户 2026-12-28）。
   由全站公共脚本 js/hux-blog.js 末尾那段按「每天第一次打开」载入，约 11 秒后整层自行撤走，不改动页面本身。
   不接点击；点按页面任意处或按键即提前收场。首页自己的装饰在 _includes/newyear-2027.html，与此无关。 */
(function () {
  var base = (document.currentScript && document.currentScript.getAttribute('data-base')) || '';
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var small = innerWidth < 768;
  var css = '#nyx{position:fixed;inset:0;z-index:2147483000;overflow:hidden;pointer-events:none;contain:strict}' +
    '#nyx *{box-sizing:border-box}' +
    '#nyx .veil{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 35%,rgba(70,0,6,.30),rgba(50,0,4,.62));transition:opacity 1.1s}' +
    '#nyx .swag{position:absolute;left:0;right:0;top:0;height:110px;z-index:4;background:url("' + base + '/img/newyear/swag.svg") 0 0/264px 110px round no-repeat;filter:drop-shadow(0 4px 5px rgba(50,0,0,.45));transition:transform 1.1s ease-in}' +
    '#nyx .drape{position:absolute;top:0;bottom:0;left:0;width:17vw;max-width:300px;z-index:3;background:url("' + base + '/img/newyear/drape.svg") 0 0/100% 100% no-repeat;filter:drop-shadow(3px 0 6px rgba(50,0,0,.5));transition:transform 1.1s ease-in}' +
    '#nyx .drape.r{left:auto;right:0;transform:scaleX(-1)}' +
    '#nyx .panel{position:absolute;top:0;bottom:0;left:0;width:50.5%;z-index:2;transform-origin:0 0;border-right:5px solid #e9bd4d;background:repeating-linear-gradient(90deg,#58060d 0,#a5121d 20px,#ce1e2a 32px,#97101a 46px,#58060d 62px);animation:nyx-open 2.2s .5s cubic-bezier(.6,0,.25,1) both}' +
    '#nyx .panel.r{left:auto;right:0;transform-origin:100% 0;border-right:0;border-left:5px solid #e9bd4d}' +
    '@keyframes nyx-open{0%{transform:scaleX(1);opacity:1}80%{opacity:1}100%{transform:scaleX(.14);opacity:0}}' +
    '#nyx .year{position:absolute;z-index:5;left:0;right:0;top:27%;display:flex;justify-content:center;gap:1.2vw;transition:transform 1.1s ease-in,opacity 1.1s}' +
    '#nyx .year svg{height:min(26vh,21vw);width:auto;overflow:visible;filter:drop-shadow(0 6px 8px rgba(40,0,0,.55));animation:nyx-pop .9s cubic-bezier(.2,1.5,.4,1) both}' +
    '@keyframes nyx-pop{from{transform:scale(0) rotate(-20deg)}to{transform:none}}' +
    '#nyx .fly{position:absolute;top:100%;z-index:3;width:' + (small ? 54 : 88) + 'px;animation:nyx-fly linear both}' +
    '#nyx .fly svg{display:block;width:100%;overflow:visible}' +
    '@keyframes nyx-fly{from{transform:translate(0,0) rotate(-4deg)}50%{transform:translate(28px,-65vh) rotate(5deg)}to{transform:translate(-10px,calc(-100vh - 260px)) rotate(-4deg)}}' +
    '#nyx canvas{position:absolute;inset:0;width:100%;height:100%;z-index:6;transition:opacity 1.1s}' +
    '#nyx.out .veil,#nyx.out canvas,#nyx.out .year{opacity:0}#nyx.out .year{transform:translateY(-60px)}' +
    '#nyx.out .swag{transform:translateY(-130%)}#nyx.out .drape{transform:translateX(-115%)}#nyx.out .drape.r{transform:translateX(115%) scaleX(-1)}' +
    '#nyx.out .fly,#nyx.out .panel{opacity:0;transition:opacity .8s}' +
    '@media (max-width:767px){#nyx .swag{height:76px;background-size:182px 76px}#nyx .drape{width:19vw}}' +
    '@media (prefers-reduced-motion:reduce){#nyx .year svg{animation:none}#nyx.out .swag,#nyx.out .drape{transform:none;opacity:0;transition:none}#nyx.out .drape.r{transform:scaleX(-1)}}' +
    '@media print{#nyx{display:none!important}}';

  function balloon(c) {
    return '<svg viewBox="0 0 70 160"><path d="M35,75Q41,110 38,156" fill="none" stroke="#d9a12f"/><path d="M31,76h8l-4,-7z" fill="' + (c === 'r' ? '#8a0a14' : '#a86f12') + '"/>' +
      '<ellipse cx="35" cy="38" rx="30" ry="35" fill="url(#nyx-' + c + ')"/><ellipse cx="24" cy="23" rx="5" ry="8.5" fill="#fff" opacity=".6" transform="rotate(28 24 23)"/></svg>';
  }
  var glyph = { 2: 'M14,30C12,6 56,6 56,32C56,54 16,64 14,86H57', 0: 'M35,14C10,14 10,86 35,86C60,86 60,14 35,14Z', 7: 'M13,15H57C44,38 34,60 30,86' };
  var html = '<style>' + css + '</style><svg width="0" height="0" style="position:absolute"><defs>' +
    '<radialGradient id="nyx-r" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#ff8a80"/><stop offset=".35" stop-color="#dc2430"/><stop offset="1" stop-color="#8a0a14"/></radialGradient>' +
    '<radialGradient id="nyx-g" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#fff6cf"/><stop offset=".4" stop-color="#f0be45"/><stop offset="1" stop-color="#a86f12"/></radialGradient>' +
    '<linearGradient id="nyx-f" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="70" y2="100"><stop offset="0" stop-color="#fff3bf"/><stop offset=".35" stop-color="#f2c14a"/><stop offset=".6" stop-color="#d1951f"/><stop offset=".8" stop-color="#ffe08a"/><stop offset="1" stop-color="#b57a14"/></linearGradient></defs></svg>' +
    '<div class="veil"></div><div class="drape"></div><div class="drape r"></div>' + (still ? '' : '<div class="panel"></div><div class="panel r"></div>') + '<div class="swag"></div><div class="year">' +
    '2027'.split('').map(function (d, i) {
      var p = '<path fill="none" stroke-linecap="round" stroke-linejoin="round" d="' + glyph[d] + '" ';
      return '<svg viewBox="0 0 70 100" style="animation-delay:' + (1.7 + i * .16) + 's">' + p + 'stroke="#8f5c0c" stroke-width="25"/>' + p + 'stroke="url(#nyx-f)" stroke-width="21"/>' + p + 'stroke="#fffbe6" stroke-opacity=".75" stroke-width="3" transform="translate(-4 -4)"/></svg>';
    }).join('') + '</div>';
  if (!still) for (var i = 0, n = small ? 7 : 13; i < n; i++)
    html += '<div class="fly" style="left:' + (2 + (i + Math.random() * .6) * 92 / n) + '%;animation-duration:' + (6 + Math.random() * 2.5) + 's;animation-delay:' + (1.6 + Math.random() * 2.2) + 's">' + balloon(i % 2 ? 'g' : 'r') + '</div>';

  var box = document.createElement('div');
  box.id = 'nyx'; box.setAttribute('aria-hidden', 'true'); box.innerHTML = html;
  document.body.appendChild(box);

  var gone = false;
  function leave() {
    if (gone) return; gone = true;
    removeEventListener('pointerdown', leave, true); removeEventListener('keydown', leave, true);
    box.classList.add('out');
    setTimeout(function () { box.remove(); }, 1200);
  }
  addEventListener('pointerdown', leave, true); addEventListener('keydown', leave, true);
  setTimeout(leave, still ? 4000 : 10000);
  if (still) return;

  /* 彩带纸屑 */
  var COL = ['#d81e2c', '#f0be45', '#b30f1b', '#ffdf7e', '#c98d1c', '#f04a50'];
  var cv = document.createElement('canvas'), ctx = cv.getContext('2d'), bits = [], last = 0, t0 = 0, shot = false, W, H;
  box.appendChild(cv);
  function size() { var d = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W * d; cv.height = H * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  size(); addEventListener('resize', size);
  function bit(x, y, vx, vy) {
    var rib = Math.random() < .35;
    bits.push({ x: x, y: y, vx: vx, vy: vy, rib: rib, c: COL[Math.random() * COL.length | 0], a: Math.random() * 6.3, s: 2 + Math.random() * 4,
      w: rib ? 6 : 6 + Math.random() * 6, h: rib ? 45 + Math.random() * 55 : 9 + Math.random() * 8, t: 90 + Math.random() * 80 });
  }
  function frame(now) {
    if (!box.isConnected) { removeEventListener('resize', size); return; }
    if (!t0) t0 = last = now;
    var dt = Math.min((now - last) / 1000, .05), t = now - t0; last = now;
    if (!shot && t > 1700) {
      shot = true;
      for (var i = 0, k = small ? 50 : 130; i < k; i++) { var l = i % 2; bit(l ? -8 : W + 8, H * .75, (l ? 1 : -1) * (200 + Math.random() * W * .75), -(300 + Math.random() * H * 1.1)); }
    }
    if (shot && t < 7500 && Math.random() < dt * (small ? 14 : 34)) bit(Math.random() * W, -60, 0, 90);
    ctx.clearRect(0, 0, W, H);
    bits = bits.filter(function (p) { return p.y < H + 100; });
    bits.forEach(function (p) {
      p.a += p.s * dt; p.vx *= 1 - 1.3 * dt; p.vy += (p.t - p.vy) * 1.6 * dt;
      p.x += (p.vx + Math.sin(p.a * .7) * 22) * dt; p.y += p.vy * dt;
      ctx.save(); ctx.translate(p.x, p.y);
      if (p.rib) {
        ctx.rotate(Math.sin(p.a * .4) * .5); ctx.strokeStyle = p.c; ctx.lineWidth = p.w * .8; ctx.lineCap = ctx.lineJoin = 'round'; ctx.beginPath();
        for (var j = 0; j <= 28; j++) { var q = j / 28; ctx.lineTo(Math.sin(q * 11 + p.a) * 9, (q - .5) * p.h); }
        ctx.stroke();
      } else { ctx.rotate(p.a * .6); ctx.scale(1, Math.cos(p.a)); ctx.fillStyle = p.c; ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); }
      ctx.restore();
    });
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
