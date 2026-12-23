(function () {
  // Home page: the spine starts curved and straightens as you scroll past it.
  var svg = document.querySelector(".spine");
  if (svg && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var bones = Array.prototype.slice.call(svg.querySelectorAll(".v"));
    var section = svg.closest("section");
    var length = svg.viewBox.baseVal.height;
    var queued = false;
    var draw = function () {
      queued = false;
      var box = section.getBoundingClientRect();
      var travelled = (innerHeight * 0.1 - box.top) / (box.height * 0.5);
      var bend = 1 - Math.min(1, Math.max(0, travelled));
      var size = 34 * bend * bend * (3 - 2 * bend);
      bones.forEach(function (bone) {
        var y = parseFloat(bone.dataset.y);
        var angle = (y / length) * Math.PI * 2;
        var x = 80 + size * Math.sin(angle);
        var tilt = -Math.atan((size * Math.cos(angle) * Math.PI * 2) / length) * 180 / Math.PI;
        bone.setAttribute("transform", "translate(" + x.toFixed(1) + " " + y + ") rotate(" + tilt.toFixed(1) + ")");
      });
    };
    var queue = function () { if (!queued) { queued = true; requestAnimationFrame(draw); } };
    addEventListener("scroll", queue, { passive: true });
    addEventListener("resize", queue);
    draw();
  }

  // Contact page: turn the form into a ready-to-send email.
  var form = document.getElementById("contact");
  if (form) {
    var email = form.dataset.email;
    document.getElementById("no-email").hidden = Boolean(email);
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var name = form.elements.namedItem("name").value.trim();
      var topic = form.elements.namedItem("topic").value;
      var text = form.elements.namedItem("message").value.trim() + "\n\n" + name;
      var link = "mailto:" + email +
        "?subject=" + encodeURIComponent(topic + ": message from " + name) +
        "&body=" + encodeURIComponent(text.replace(/\r?\n/g, "\r\n"));
      document.getElementById("draft").value = text;
      document.getElementById("after-text").textContent = email
        ? "If your email app did not open, copy this message and send it to " + email + "."
        : "If your email app did not open, you can copy this message.";
      document.getElementById("after").hidden = false;
      location.href = link;
    });
    document.getElementById("copy").addEventListener("click", function () {
      var button = this, draft = document.getElementById("draft");
      var done = function () { button.textContent = "Copied"; setTimeout(function () { button.textContent = "Copy message"; }, 2000); };
      var byHand = function () { draft.focus(); draft.select(); if (document.execCommand("copy")) { done(); } };
      if (navigator.clipboard) { navigator.clipboard.writeText(draft.value).then(done, byHand); } else { byHand(); }
    });
  }
})();
