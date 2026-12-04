// Full-screen viewer: click a photo, arrows or swipe to move, Esc to close.
(function () {
  var box = document.getElementById("lightbox");
  var img = box.querySelector("img");
  var cap = box.querySelector(".caption");
  var links = Array.prototype.slice.call(document.querySelectorAll("a.lb"));
  var i = 0, startX = null;

  function show(n) {
    i = (n + links.length) % links.length;
    img.src = links[i].getAttribute("href");
    img.alt = links[i].querySelector("img").alt;
    cap.textContent = links[i].dataset.caption || "";
    box.hidden = false;
    document.body.style.overflow = "hidden";
  }
  function close() { box.hidden = true; img.src = ""; document.body.style.overflow = ""; }

  links.forEach(function (a, n) {
    a.addEventListener("click", function (e) { e.preventDefault(); show(n); });
  });
  box.querySelector(".close").onclick = close;
  box.querySelector(".prev").onclick = function () { show(i - 1); };
  box.querySelector(".next").onclick = function () { show(i + 1); };
  box.addEventListener("click", function (e) { if (e.target === box) close(); });
  document.addEventListener("keydown", function (e) {
    if (box.hidden) return;
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft") show(i - 1);
    if (e.key === "ArrowRight") show(i + 1);
  });
  box.addEventListener("touchstart", function (e) { startX = e.touches[0].clientX; }, { passive: true });
  box.addEventListener("touchend", function (e) {
    if (startX === null) return;
    var dx = e.changedTouches[0].clientX - startX;
    if (Math.abs(dx) > 40) show(dx < 0 ? i + 1 : i - 1);
    startX = null;
  });
})();
