import "@testing-library/jest-dom/vitest";

// jsdom doesn't implement layout, so `scrollIntoView` is missing --
// DocumentPane calls it on every selection change. A no-op stub is
// enough for tests to assert *that* it was called without needing real
// layout.
if (typeof window !== "undefined" && !window.HTMLElement.prototype.scrollIntoView) {
  window.HTMLElement.prototype.scrollIntoView = function scrollIntoView() {};
}
