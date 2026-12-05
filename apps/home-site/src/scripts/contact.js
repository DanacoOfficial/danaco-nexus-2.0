// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/scripts/contact.js
// Responsibility:   Implements contact.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const LIMITS = { name: 120, subject: 200, messageMin: 10, messageMax: 5000 };
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const GENERAL_ERROR = "Nie udało się wysłać wiadomości. Spróbuj ponownie za chwilę albo napisz na adres e-mail z tej strony.";

const form = document.querySelector("[data-contact-form]");

function showFieldError(field, message) {
  const holder = form.querySelector(`[data-error-for="${field}"]`);
  const control = form.elements[field];
  holder.textContent = message;
  holder.hidden = false;
  control.setAttribute("aria-invalid", "true");
}

function clearErrors() {
  form.querySelectorAll("[data-error-for]").forEach((holder) => { holder.hidden = true; holder.textContent = ""; });
  [...form.elements].forEach((control) => control.removeAttribute("aria-invalid"));
  form.querySelector("[data-form-error]").hidden = true;
}

/** Zwraca błędy pól: { pole: komunikat }; pusty obiekt oznacza poprawny formularz. */
function validate(values) {
  const errors = {};
  if (!values.name) errors.name = "Podaj imię i nazwisko.";
  else if (values.name.length > LIMITS.name) errors.name = `Imię i nazwisko może mieć najwyżej ${LIMITS.name} znaków.`;
  if (!values.email) errors.email = "Podaj adres e-mail.";
  else if (!EMAIL_PATTERN.test(values.email)) errors.email = "Adres e-mail wygląda na niepoprawny. Sprawdź, czy zawiera znak @ i domenę.";
  if (!values.subject) errors.subject = "Podaj temat wiadomości.";
  else if (values.subject.length > LIMITS.subject) errors.subject = `Temat może mieć najwyżej ${LIMITS.subject} znaków.`;
  if (values.message.length < LIMITS.messageMin) errors.message = `Napisz co najmniej ${LIMITS.messageMin} znaków, żebyśmy mogli zrozumieć sprawę.`;
  else if (values.message.length > LIMITS.messageMax) errors.message = `Wiadomość może mieć najwyżej ${LIMITS.messageMax} znaków.`;
  return errors;
}

function readValues() {
  const data = new FormData(form);
  const text = (key) => String(data.get(key) ?? "").trim();
  return { name: text("name"), email: text("email"), subject: text("subject"), message: text("message"), page: String(data.get("page") ?? ""), app: text("app") || null };
}

function focusFirstInvalid() {
  form.querySelector('[aria-invalid="true"]')?.focus();
}

/** Komunikat dla odpowiedzi serwera; pola z problem+json (422) są zaznaczane przy odpowiednich kontrolach. */
async function describeFailure(response) {
  const problem = await response.json().catch(() => null);
  if (response.status === 422) {
    const fields = (problem?.errors ?? []).map((entry) => String(entry.pointer ?? "").replace(/^\//, "")).filter((field) => ["name", "email", "subject", "message"].includes(field));
    fields.forEach((field) => showFieldError(field, "Sprawdź to pole i popraw jego treść."));
    focusFirstInvalid();
    return fields.length ? "Niektóre pola wymagają poprawy." : "Nie udało się przyjąć wiadomości. Sprawdź wypełnione pola.";
  }
  if (response.status === 429) {
    const seconds = Number(problem?.retry_after_seconds);
    return Number.isFinite(seconds) && seconds > 0 ? `Wysłano zbyt wiele wiadomości. Spróbuj ponownie za ${Math.ceil(seconds)} s.` : "Wysłano zbyt wiele wiadomości. Spróbuj ponownie za kilka minut.";
  }
  return GENERAL_ERROR;
}

async function submit(event) {
  event.preventDefault();
  if (form.getAttribute("aria-busy") === "true") return;
  clearErrors();
  form.querySelector("[data-form-success]").hidden = true;
  const values = readValues();
  const errors = validate(values);
  const errorFields = Object.keys(errors);
  if (errorFields.length) {
    errorFields.forEach((field) => showFieldError(field, errors[field]));
    focusFirstInvalid();
    return;
  }
  const button = form.querySelector("[data-submit]");
  form.setAttribute("aria-busy", "true");
  button.disabled = true;
  button.textContent = "Wysyłanie…";
  const failure = form.querySelector("[data-form-error]");
  try {
    const response = await fetch(form.dataset.endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Nexus-Request": "1" },
      body: JSON.stringify({ name: values.name, email: values.email, subject: values.subject, message: values.message, page: values.page, app: values.app, sourceName: `${location.origin}${location.pathname}` }),
    });
    if (response.status === 201) {
      form.reset();
      updateCount();
      form.querySelector("[data-form-success]").hidden = false;
    } else {
      failure.textContent = await describeFailure(response);
      failure.hidden = false;
    }
  } catch (error) {
    console.warn("Wysłanie formularza kontaktowego nie powiodło się", error.name);
    failure.textContent = GENERAL_ERROR;
    failure.hidden = false;
  } finally {
    form.removeAttribute("aria-busy");
    button.disabled = false;
    button.textContent = "Wyślij wiadomość";
  }
}

function updateCount() {
  form.querySelector("[data-message-count]").textContent = `${form.elements.message.value.length} z ${LIMITS.messageMax}`;
}

/** Aplikacja z adresu strony (?app=mail) jest wstępnie wybrana, jeśli jest na liście. */
function preselectApp() {
  const id = new URLSearchParams(location.search).get("app");
  const select = form.elements.app;
  if (id && [...select.options].some((option) => option.value === id)) select.value = id;
}

if (form) {
  form.addEventListener("submit", submit);
  form.elements.message.addEventListener("input", updateCount);
  preselectApp();
  updateCount();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
