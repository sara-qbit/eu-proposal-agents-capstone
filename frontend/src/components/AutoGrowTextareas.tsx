"use client";

import { useEffect } from "react";

// Every text box on every page grows to show all its text, so nobody has to drag a corner to
// read a table cell. A box never gets smaller than its `rows` or its own min-height. A box
// with data-fixed-height keeps its size.

export function fitTextarea(el: HTMLTextAreaElement) {
  if (el.dataset.fixedHeight !== undefined) return;
  el.style.height = "auto"; // back to the rows / min-height size, then grow to the content
  const borders = el.offsetHeight - el.clientHeight;
  const needed = el.scrollHeight + borders;
  if (needed > el.offsetHeight) el.style.height = `${needed}px`;
  el.style.overflowY = "hidden";
}

export default function AutoGrowTextareas() {
  useEffect(() => {
    const seen = new WeakMap<HTMLTextAreaElement, string>(); // value + width last fitted
    const check = () => {
      document.querySelectorAll("textarea").forEach((el) => {
        const key = `${el.clientWidth}|${el.value}`;
        if (seen.get(el) === key) return;
        fitTextarea(el);
        seen.set(el, `${el.clientWidth}|${el.value}`);
      });
    };
    // typing fits at once; text an agent fills in, new rows and new pages are found by the check
    const onInput = (e: Event) => {
      if (e.target instanceof HTMLTextAreaElement) fitTextarea(e.target);
    };
    document.addEventListener("input", onInput, true);
    window.addEventListener("resize", check);
    const timer = window.setInterval(check, 300);
    check();
    return () => {
      document.removeEventListener("input", onInput, true);
      window.removeEventListener("resize", check);
      window.clearInterval(timer);
    };
  }, []);
  return null;
}
