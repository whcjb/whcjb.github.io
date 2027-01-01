/*!
 * Clean Blog v1.0.0 (http://startbootstrap.com)
 * Copyright 2015 Start Bootstrap
 * Licensed under Apache 2.0 (https://github.com/IronSummitMedia/startbootstrap/blob/gh-pages/LICENSE)
 */

 /*!
 * Hux Blog v1.6.0 (http://startbootstrap.com)
 * Copyright 2016 @huxpro
 * Licensed under Apache 2.0 
 */

// Tooltip Init
// Unuse by Hux since V1.6: Titles now display by default so there is no need for tooltip
// $(function() {
//     $("[data-toggle='tooltip']").tooltip();
// });


// make all images responsive
/* 
 * Unuse by Hux
 * actually only Portfolio-Pages can't use it and only post-img need it.
 * so I modify the _layout/post and CSS to make post-img responsive!
 */
// $(function() {
//  $("img").addClass("img-responsive");
// });

// responsive tables
$(document).ready(function() {
    $("table").wrap("<div class='table-responsive'></div>");
    $("table").addClass("table");
});

// responsive embed videos
$(document).ready(function() {
    $('iframe[src*="youtube.com"]').wrap('<div class="embed-responsive embed-responsive-16by9"></div>');
    $('iframe[src*="youtube.com"]').addClass('embed-responsive-item');
    $('iframe[src*="vimeo.com"]').wrap('<div class="embed-responsive embed-responsive-16by9"></div>');
    $('iframe[src*="vimeo.com"]').addClass('embed-responsive-item');
});

// Navigation Scripts to Show Header on Scroll-Up
jQuery(document).ready(function($) {
    var MQL = 1170;

    //primary navigation slide-in effect
    if ($(window).width() > MQL) {
        var headerHeight = $('.navbar-custom').height(),
            bannerHeight  = $('.intro-header .container').height();     
        $(window).on('scroll', {
                previousTop: 0
            },
            function() {
                var currentTop = $(window).scrollTop(),
                    $catalog = $('.side-catalog');

                //check if user is scrolling up by mouse or keyborad
                if (currentTop < this.previousTop) {
                    //if scrolling up...
                    if (currentTop > 0 && $('.navbar-custom').hasClass('is-fixed')) {
                        $('.navbar-custom').addClass('is-visible');
                    } else {
                        $('.navbar-custom').removeClass('is-visible is-fixed');
                    }
                } else {
                    //if scrolling down...
                    $('.navbar-custom').removeClass('is-visible');
                    if (currentTop > headerHeight && !$('.navbar-custom').hasClass('is-fixed')) $('.navbar-custom').addClass('is-fixed');
                }
                this.previousTop = currentTop;


                //adjust the appearance of side-catalog
                $catalog.show()
                if (currentTop > (bannerHeight + 41)) {
                    $catalog.addClass('fixed')
                } else {
                    $catalog.removeClass('fixed')
                }
            });
    }
});;

/* 2027 新年（用户 2026-12-28）：每天第一次打开本站任意页面时，在页面前面放一次整屏开场 js/newyear-2027.js，
   当天跳转、再打开都不再放。独立功能，挂在这个全站公共脚本里，不改任何页面。首页有自己的装饰（_includes/newyear-2027.html），
   不放这个，但也算当天第一次。北京时间 2027-02-21 零点起自动停用；之后可连同本段一起删掉。
   本段在 hux-blog.js 与 hux-blog.min.js 里各有一份（grunt uglify 会由前者生成后者）。 */
(function () {
  if (new Date() >= new Date('2027-02-21T00:00:00+08:00')) return;
  var me = document.currentScript, base = me ? me.src.replace(/\/js\/hux-blog(\.min)?\.js.*$/, '') : '';
  function go() {
    if (document.visibilityState !== 'visible') return;   // 后台标签页：等切过来再放
    document.removeEventListener('visibilitychange', go);
    var d = new Date(), day = d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(), K = 'ny2027-day';
    try {
      if (localStorage.getItem(K) === day) return;
      localStorage.setItem(K, day);
      if (localStorage.getItem(K) !== day) return;
    } catch (e) { return; }                               // 记不住日期就不放，免得每页都放
    if (/^\/(index\.html)?$/.test(location.pathname)) return;
    var s = document.createElement('script');
    s.src = base + '/js/newyear-2027.js'; s.setAttribute('data-base', base);
    document.body.appendChild(s);
  }
  document.addEventListener('visibilitychange', go); go();
})();

/* 章首彩灯（用户 2026-12-28）：历代解经的章页（/作者/书卷/章/，含 *-lock 加密页）加载 js/lanterns.js。
   书卷目录、经文索引、commentaries/ 选择页、日期开头的文章不挂。与上一段一样，两份脚本里各有一份。 */
(function () {
  var me = document.currentScript, base = me ? me.src.replace(/\/js\/hux-blog(\.min)?\.js.*$/, '') : '';
  var seg = location.pathname.replace(/index\.html$/, '').split('/').filter(Boolean);
  if (/^(zh|en)$/.test(seg[seg.length - 1])) seg.pop();
  var essay = seg[0] === 'vos' && seg.length === 2;       // 魏司坚诗篇末世论：单篇，没有章
  if (!essay && (seg.length < 3 || seg[0] === 'commentaries' || /^\d/.test(seg[0]) || seg.indexOf('verse-index') > 0)) return;
  var s = document.createElement('script');
  s.src = base + '/js/lanterns.js'; s.setAttribute('data-base', base);
  document.body.appendChild(s);
})();

/* 翻页阅读器（用户 2027-01-01）：书卷首页、章页、文章页都加载 js/reader.js；有没有正文、要不要出按钮由它自己判断。
   选择页 commentaries/、经文索引不挂。两份脚本里各有一份。 */
(function () {
  var me = document.currentScript, base = me ? me.src.replace(/\/js\/hux-blog(\.min)?\.js.*$/, '') : '';
  var seg = location.pathname.replace(/index\.html$/, '').split('/').filter(Boolean);
  if (seg.length < 2 || seg[0] === 'commentaries' || seg.indexOf('verse-index') > 0) return;
  var done;
  function go() { if (done) return; done = 1; var s = document.createElement('script'); s.src = base + '/js/reader.js'; document.body.appendChild(s); }
  // 等各书自己的排版脚本先跑完；外站资源慢时 load 迟迟不来，最多等 1.5 秒
  if (document.readyState === 'complete') go(); else { window.addEventListener('load', go); setTimeout(go, 1500); }
})();
