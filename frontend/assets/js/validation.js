export function formData(form) {
  const out = {};
  for (const el of form.elements) {
    if (!el.name || el.type === "file" || el.type === "submit") continue;
    if (el.type === "checkbox") out[el.name] = el.checked;
    else out[el.name] = el.value.trim() === "" ? null : el.type === "password" ? el.value : el.value.trim();
  }
  return out;
}

export function clearErrors(form) {
  form.querySelectorAll(".field-error, .form-error").forEach((e) => e.remove());
  form.querySelectorAll("[aria-invalid]").forEach((e) => e.removeAttribute("aria-invalid"));
}

function note(className, text) {
  const e = document.createElement("span");
  e.className = className;
  e.textContent = text;
  return e;
}

export function showErrors(form, error) {
  clearErrors(form);
  let placed = 0;
  for (const d of error.details || []) {
    const input = form.elements[d.field];
    if (input?.after) {
      input.setAttribute("aria-invalid", "true");
      input.after(note("field-error", d.message.replace(/^Value error, /, "")));
      placed++;
    }
  }
  const loose = (error.details || []).filter((d) => !form.elements[d.field]).map((d) => d.message.replace(/^Value error, /, ""));
  const summary = note("form-error alert error", [placed ? "Please check the highlighted fields." : error.message, ...loose].join(" "));
  summary.style.display = "block";
  summary.setAttribute("role", "alert");
  form.prepend(summary);
}

/** Runs the handler once per submit, with the button disabled and errors shown in the form. */
export function onSubmit(form, handler) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    const button = event.submitter || form.querySelector('[type="submit"]');
    if (button) button.disabled = true;
    try {
      await handler(formData(form), form);
    } catch (error) {
      showErrors(form, error);
    } finally {
      if (button) button.disabled = false;
    }
  });
}
