/* 章首彩灯（用户 2026-12-28）：原先只在达拉谟雅歌一至八章，抽成独立模块，历代解经每一章的页首都挂。
   由 js/hux-blog(.min).js 末段加载，不改任何书卷 layout；加密上站的书（*-lock）解锁后同样加载，不必重出密文。
   新开的书只要网址是 /作者/书卷/章/ 就自动有。图在 img/lanterns.svg（自带闪烁，系统开「减弱动态效果」时不闪）。
   哪些页挂由 hux-blog.js 判断；这里只管画。不接点击，打印时不出。撤下：删 hux-blog 两份里的那一段和本文件。 */
(function () {
  if (document.querySelector('.site-lanterns')) return;
  var me = document.currentScript, base = (me && me.getAttribute('data-base')) || '';
  var nav = document.querySelector('nav.navbar-custom');
  if (!nav) return;
  var css = document.createElement('style');
  css.textContent =
    '.site-lanterns{position:relative;height:50px;pointer-events:none;z-index:2}' +      // 占 50px：把正文让到灯下面
    '.site-lanterns.over{height:0}' +                                                    // 页首本来就有空白或题图：不占高度
    '.site-lanterns i{position:absolute;left:0;right:0;height:62px;' +
    'background:url("' + base + '/img/lanterns.svg") 50% 0/auto 100% repeat-x}' +             // 平铺到整个屏幕宽（图两端都是挂点，接得上）
    // 手机窄，原大小只放得下五六盏：灯缩小，再加一串错开半幅的，上下两排（用户 2026-12-28）
    '@media(max-width:767px){.site-lanterns i{height:66px;background-image:url("' + base + '/img/lanterns.svg"),url("' + base + '/img/lanterns.svg");' +
    'background-size:auto 38px;background-position:0 0,-215px 28px}}' +
    '@media(max-width:767px){.lanterns-on .intro-header{padding-top:44px}}' +             // 手机题图矮，标题往下让
    '@media print{.site-lanterns{display:none!important}.lanterns-on .intro-header{padding-top:0}}';
  document.head.appendChild(css);
  document.documentElement.classList.add('lanterns-on');

  var box = document.createElement('div');
  box.className = 'site-lanterns';
  box.setAttribute('aria-hidden', 'true');
  if (document.querySelector('.intro-header, .dp-print, .smith-print')) box.className += ' over';
  var i = document.createElement('i');
  i.style.top = nav.offsetHeight + 'px';
  box.appendChild(i);

  // 带 #节号 打开或已往下滚的，插入后把滚动位置补回来（Chrome 自己会补，Safari 不会）
  var mark = window.pageYOffset > 0 ? nav.nextElementSibling : null;
  var was = mark && mark.getBoundingClientRect().top;
  nav.parentNode.insertBefore(box, nav.nextSibling);
  if (mark) { var d = mark.getBoundingClientRect().top - was; if (d) window.scrollBy(0, d); }
})();
