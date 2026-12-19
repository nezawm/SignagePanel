(function () {
  "use strict";
  var root = document.documentElement;
  var logo = document.getElementById("logo");
  var panel = document.querySelector(".panel");

  /* نمایش رمز */
  var show = document.getElementById("show"), pass = document.getElementById("id_password");
  if (show && pass) show.addEventListener("change", function () { pass.type = show.checked ? "text" : "password"; });

  /* جلوگیری از دوبار ارسال */
  var form = document.querySelector("form");
  if (form) form.addEventListener("submit", function () {
    var b = form.querySelector("button[type=submit]");
    if (b) setTimeout(function () { b.disabled = true; }, 0);
  });

  /* پس‌زمینه همیشه «پوشاننده» (cover) بماند */
  addEventListener("resize", function () {
    root.style.setProperty("--s", Math.max(innerWidth / 1600, innerHeight / 900).toFixed(4));
  });

  function remember() { try { sessionStorage.setItem("nz-intro", "1"); } catch (e) {} }

  if (!root.classList.contains("intro") || !logo) return;
  remember();

  var done = false;

  function finish() {
    if (done) return; done = true;
    var first = logo.getBoundingClientRect();           /* وسط صفحه، بزرگ */
    root.classList.remove("intro");                      /* لوگو به جای خودش در کارت برمی‌گردد */
    var last = logo.getBoundingClientRect();
    panel.classList.add("reveal");
    if (!logo.animate || !last.width) return;
    var dx = (first.left + first.width / 2) - (last.left + last.width / 2);
    var dy = (first.top + first.height / 2) - (last.top + last.height / 2);
    var s = first.width / last.width;
    logo.style.position = "relative"; logo.style.zIndex = "20"; logo.style.willChange = "transform";
    logo.animate([
      { transform: "translate(" + dx + "px," + dy + "px) scale(" + s + ")" },
      { transform: "none" }
    ], { duration: 950, easing: "cubic-bezier(.7,0,.2,1)" }).onfinish = function () { logo.style.zIndex = ""; logo.style.willChange = ""; };
  }

  /* شروع موشن بعد از دیکد شدن همهٔ لایه‌های لوگو؛ شروع هم‌زمان با دیکد باعث پرش فریم‌های اول می‌شد */
  var started = false;
  function play() {
    if (started) return; started = true;
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      root.classList.add("play");
      setTimeout(finish, 3600);
    }); });
  }
  var imgs = Array.prototype.slice.call(logo.querySelectorAll("img"));
  Promise.all(imgs.map(function (im) { return im.decode ? im.decode().catch(function () {}) : Promise.resolve(); })).then(play);
  setTimeout(play, 1200);

  /* پایان انیمیشنِ آخرین لایه (ODIN) + مکثی کوتاه؛ برای اطمینان یک زمان‌سنج هم هست */
  var odin = logo.querySelector(".l-odin");
  if (odin) odin.addEventListener("animationend", function () { setTimeout(finish, 450); });
})();
