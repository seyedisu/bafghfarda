(function () {
  "use strict";

  function previewFiles(input) {
    var row = input.closest("tr.form-row") || input.closest(".inline-related") || input.parentNode;
    var previewCell = row ? row.querySelector("td.field-preview") : null;
    var target = previewCell || input.parentNode;
    var wrap = target.querySelector("p");
    if (!wrap) {
      wrap = document.createElement("p");
      target.appendChild(wrap);
    }

    // Remove previously generated live previews.
    wrap.querySelectorAll("img.gallery-live-preview").forEach(function (img) {
      img.remove();
    });

    // Hide the readonly saved-image preview when a new file is chosen.
    var saved = wrap.querySelector('img.gallery-image-preview[data-preview="true"]:not(.gallery-live-preview)');
    if (saved) saved.style.display = "none";

    if (!input.files || !input.files.length) return;

    Array.prototype.forEach.call(input.files, function (file) {
      if (!file || !file.type || file.type.indexOf("image/") !== 0) return;
      var img = document.createElement("img");
      img.className = "admin-image-thumb gallery-image-preview gallery-live-preview";
      img.alt = "";
      img.style.display = "none";
      var reader = new FileReader();
      reader.onload = function (e) {
        img.src = e.target.result;
        img.style.display = "block";
      };
      reader.readAsDataURL(file);
      wrap.appendChild(img);
    });
  }

  function bind() {
    var inputs = document.querySelectorAll('input[type="file"].gallery-multi-file, input[type="file"][accept*="image"]');
    inputs.forEach(function (input) {
      if (input.dataset.previewBound === "1") return;
      input.dataset.previewBound = "1";
      input.addEventListener("change", function () {
        previewFiles(input);
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
  document.addEventListener("formset:added", bind);
})();