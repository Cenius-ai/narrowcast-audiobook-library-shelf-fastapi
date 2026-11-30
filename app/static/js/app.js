/* Narrowcast shelf: small progressive enhancements, no framework. */
(function () {
  "use strict";

  function formatClock(totalSeconds) {
    var total = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    var hours = Math.floor(total / 3600);
    var minutes = Math.floor((total % 3600) / 60);
    var seconds = total % 60;
    var paddedSeconds = String(seconds).padStart(2, "0");
    if (hours > 0) {
      return hours + ":" + String(minutes).padStart(2, "0") + ":" + paddedSeconds;
    }
    return minutes + ":" + paddedSeconds;
  }

  function setupPasswordToggles() {
    document.querySelectorAll("[data-password-toggle]").forEach(function (button) {
      var targetId = button.getAttribute("data-password-toggle");
      var target = targetId ? document.getElementById(targetId) : null;
      if (!target) {
        return;
      }
      button.addEventListener("click", function () {
        var isVisible = target.type === "text";
        target.type = isVisible ? "password" : "text";
        button.textContent = isVisible ? "Show" : "Hide";
        button.setAttribute("aria-pressed", isVisible ? "false" : "true");
        target.focus();
      });
    });
  }

  function setupDemoFill() {
    document.querySelectorAll("[data-demo-fill]").forEach(function (button) {
      button.addEventListener("click", function () {
        var email = document.querySelector('input[name="email"]');
        var password = document.querySelector('input[name="password"]');
        if (email) {
          email.value = button.getAttribute("data-email") || "";
        }
        if (password) {
          password.value = button.getAttribute("data-password") || "";
        }
        var submit = document.querySelector('.auth-card button[type="submit"]');
        if (submit) {
          submit.focus();
        }
      });
    });
  }

  function buildChapterRow(index) {
    var row = document.createElement("li");
    row.className = "chapter-editor__row";
    row.setAttribute("data-chapter-row", "");

    var marker = document.createElement("span");
    marker.className = "chapter-editor__index";
    marker.setAttribute("data-chapter-index", "");
    marker.setAttribute("aria-hidden", "true");
    marker.textContent = String(index + 1);

    var titleField = document.createElement("div");
    titleField.className = "field";
    var titleLabel = document.createElement("label");
    titleLabel.className = "label";
    titleLabel.setAttribute("for", "chapter_title_" + index);
    titleLabel.textContent = "Chapter title";
    var titleInput = document.createElement("input");
    titleInput.className = "input";
    titleInput.id = "chapter_title_" + index;
    titleInput.name = "chapter_title";
    titleInput.type = "text";
    titleField.appendChild(titleLabel);
    titleField.appendChild(titleInput);

    var minutesField = document.createElement("div");
    minutesField.className = "field field--narrow";
    var minutesLabel = document.createElement("label");
    minutesLabel.className = "label";
    minutesLabel.setAttribute("for", "chapter_minutes_" + index);
    minutesLabel.textContent = "Length (minutes)";
    var minutesInput = document.createElement("input");
    minutesInput.className = "input";
    minutesInput.id = "chapter_minutes_" + index;
    minutesInput.name = "chapter_minutes";
    minutesInput.type = "number";
    minutesInput.min = "1";
    minutesInput.max = "600";
    minutesInput.step = "1";
    minutesInput.inputMode = "numeric";
    minutesInput.value = "30";
    minutesField.appendChild(minutesLabel);
    minutesField.appendChild(minutesInput);

    var remove = document.createElement("button");
    remove.type = "button";
    remove.className = "btn btn--ghost btn--small chapter-editor__remove";
    remove.setAttribute("data-remove-chapter", "");
    remove.textContent = "Remove";

    row.appendChild(marker);
    row.appendChild(titleField);
    row.appendChild(minutesField);
    row.appendChild(remove);
    return row;
  }

  function reindexChapterRows(list) {
    list.querySelectorAll("[data-chapter-row]").forEach(function (row, position) {
      var marker = row.querySelector("[data-chapter-index]");
      if (marker) {
        marker.textContent = String(position + 1);
      }
    });
  }

  function setupChapterEditor() {
    document.querySelectorAll("[data-chapter-rows]").forEach(function (list) {
      var nextIndex = Number(list.getAttribute("data-next-index") || "1");

      list.addEventListener("click", function (event) {
        var remove = event.target.closest("[data-remove-chapter]");
        if (!remove) {
          return;
        }
        var rows = list.querySelectorAll("[data-chapter-row]");
        if (rows.length <= 1) {
          rows.forEach(function (row) {
            row.querySelectorAll("input").forEach(function (input) {
              input.value = "";
            });
          });
          return;
        }
        var row = remove.closest("[data-chapter-row]");
        if (row) {
          row.remove();
          reindexChapterRows(list);
        }
      });

      var addButton = document.querySelector("[data-add-chapter]");
      if (addButton) {
        addButton.addEventListener("click", function () {
          list.appendChild(buildChapterRow(nextIndex));
          nextIndex += 1;
          reindexChapterRows(list);
          var inputs = list.querySelectorAll('[data-chapter-row]:last-child input[name="chapter_title"]');
          if (inputs.length) {
            inputs[0].focus();
          }
        });
      }
    });
  }

  function setupProgressForms() {
    document.querySelectorAll("[data-progress-form]").forEach(function (form) {
      var range = form.querySelector("[data-position-range]");
      var number = form.querySelector("[data-position-number]");
      var readout = form.querySelector("[data-position-label]");
      var panel = form.closest(".panel");
      if (!readout && panel) {
        readout = panel.querySelector("[data-position-label]");
      }
      var duration = range ? Number(range.max) : 0;

      function render(value) {
        var safe = Math.max(0, Math.min(Number(value) || 0, duration));
        if (readout && duration) {
          readout.textContent = formatClock(safe) + " of " + formatClock(duration);
        }
      }

      if (range) {
        range.addEventListener("input", function () {
          if (number) {
            number.value = range.value;
          }
          render(range.value);
        });
      }

      if (number) {
        number.addEventListener("input", function () {
          if (range) {
            range.value = number.value;
          }
          render(number.value);
        });
      }

      render(number ? number.value : range ? range.value : 0);
    });
  }

  function setupConfirmations() {
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        var message = form.getAttribute("data-confirm");
        if (message && !window.confirm(message)) {
          event.preventDefault();
        }
      });
    });
  }

  function setupSubmitGuards() {
    document.querySelectorAll("form").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        window.setTimeout(function () {
          if (event.defaultPrevented) {
            return;
          }
          form.querySelectorAll('button[type="submit"]').forEach(function (button) {
            button.disabled = true;
            button.classList.add("is-busy");
          });
        }, 0);
      });
    });
  }

  function setupAutoSubmit() {
    document.querySelectorAll("[data-auto-submit]").forEach(function (select) {
      select.addEventListener("change", function () {
        if (!select.form) {
          return;
        }
        if (typeof select.form.requestSubmit === "function") {
          select.form.requestSubmit();
        } else {
          select.form.submit();
        }
      });
    });
  }

  function focusFirstInvalidField() {
    var invalid = document.querySelector(".field--invalid .input, .field--invalid .textarea, .field--invalid .select");
    if (invalid) {
      invalid.focus();
    }
  }

  function start() {
    setupPasswordToggles();
    setupDemoFill();
    setupChapterEditor();
    setupProgressForms();
    setupConfirmations();
    setupSubmitGuards();
    setupAutoSubmit();
    focusFirstInvalidField();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
