"use client";

import { useEffect, useRef } from "react";
import type { MouseEvent } from "react";

// Utility classes toggled directly on the raw DOM node found inside
// the `dangerouslySetInnerHTML` fragment -- that markup isn't
// React-managed, so highlighting is imperative (classList add/remove
// in an effect), not conditional JSX. Tailwind's compiled stylesheet
// is global, so utility classes applied this way still work.
const EXACT_HIGHLIGHT = [
  "outline",
  "outline-2",
  "outline-offset-4",
  "outline-amber-500",
  "bg-amber-50",
  "rounded-sm",
];
const APPROXIMATE_HIGHLIGHT = [
  "outline",
  "outline-2",
  "outline-dashed",
  "outline-offset-4",
  "outline-sky-500",
  "bg-sky-50/60",
  "rounded-sm",
];

function findByAttribute(
  container: HTMLElement,
  selector: string,
  attribute: string,
  value: string,
): HTMLElement | null {
  const candidates = Array.from(container.querySelectorAll<HTMLElement>(selector));
  return candidates.find((el) => el.getAttribute(attribute) === value) ?? null;
}

export function DocumentPane({
  html,
  selectedBlockId,
  approximateSectionPath,
  onBlockClick,
}: {
  html: string;
  /** Set when the active issue resolved to a real block ("exact"). */
  selectedBlockId: string | null;
  /** Set when the active issue resolved to "approximate" -- the nearest
   * enclosing `<section data-section-path>` to fall back to. */
  approximateSectionPath: string | null;
  onBlockClick: (blockId: string) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const highlightedRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    if (highlightedRef.current) {
      highlightedRef.current.classList.remove(...EXACT_HIGHLIGHT, ...APPROXIMATE_HIGHLIGHT);
      highlightedRef.current = null;
    }

    if (selectedBlockId) {
      const match = findByAttribute(container, "[data-block-id]", "data-block-id", selectedBlockId);
      if (match) {
        match.classList.add(...EXACT_HIGHLIGHT);
        highlightedRef.current = match;
        match.scrollIntoView({ behavior: "smooth", block: "center" });
        return;
      }
    }

    if (approximateSectionPath) {
      const match = findByAttribute(
        container,
        "section[data-section-path]",
        "data-section-path",
        approximateSectionPath,
      );
      if (match) {
        match.classList.add(...APPROXIMATE_HIGHLIGHT);
        highlightedRef.current = match;
        match.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  }, [selectedBlockId, approximateSectionPath, html]);

  function handleClick(event: MouseEvent<HTMLDivElement>) {
    const target = event.target as HTMLElement;
    const blockEl = target.closest("[data-block-id]");
    const blockId = blockEl?.getAttribute("data-block-id");
    if (blockId) {
      onBlockClick(blockId);
    }
  }

  return (
    <div
      ref={containerRef}
      data-testid="document-pane"
      onClick={handleClick}
      className="paperlint-document h-full overflow-y-auto bg-white px-8 py-10"
      // The engine's `render_html` fragment is trusted, deterministic,
      // engine-generated content (stdlib `html.escape` only, no
      // scripts, no attacker-controlled input) -- see ARCHITECTURE.md's
      // `render_html` section.
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
