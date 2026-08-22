import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DocumentPane } from "./DocumentPane";

const SAMPLE_HTML =
  '<h1 data-block-id="heading-1">Title</h1>' +
  '<section data-section-path="Abstract">' +
  '<h2 data-block-id="heading-2">Abstract</h2>' +
  '<p data-block-id="p-1">Abstract text.</p>' +
  "</section>" +
  '<section data-section-path="Related Work">' +
  '<h2 data-block-id="heading-3">Related Work</h2>' +
  '<p data-block-id="p-2">Body text.</p>' +
  "</section>";

describe("DocumentPane", () => {
  it("renders the trusted HTML fragment as-is", () => {
    render(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId={null}
        approximateSectionPath={null}
        onBlockClick={vi.fn()}
      />,
    );
    expect(screen.getByText("Body text.")).toBeInTheDocument();
  });

  it("highlights the exact block when selectedBlockId matches a real data-block-id", () => {
    render(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId="p-2"
        approximateSectionPath={null}
        onBlockClick={vi.fn()}
      />,
    );
    const el = screen.getByText("Body text.");
    expect(el.className).toContain("outline-amber-500");
  });

  it("moves the highlight when selectedBlockId changes", () => {
    const { rerender } = render(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId="p-1"
        approximateSectionPath={null}
        onBlockClick={vi.fn()}
      />,
    );
    expect(screen.getByText("Abstract text.").className).toContain("outline-amber-500");

    rerender(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId="p-2"
        approximateSectionPath={null}
        onBlockClick={vi.fn()}
      />,
    );
    expect(screen.getByText("Abstract text.").className).not.toContain("outline-amber-500");
    expect(screen.getByText("Body text.").className).toContain("outline-amber-500");
  });

  it("calls onBlockClick with the nearest ancestor's data-block-id when a block is clicked", async () => {
    const user = userEvent.setup();
    const onBlockClick = vi.fn();
    render(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId={null}
        approximateSectionPath={null}
        onBlockClick={onBlockClick}
      />,
    );
    await user.click(screen.getByText("Body text."));
    expect(onBlockClick).toHaveBeenCalledWith("p-2");
  });

  it("falls back to highlighting the nearest section when the block is not found (missing-block fallback), without crashing", () => {
    expect(() =>
      render(
        <DocumentPane
          html={SAMPLE_HTML}
          selectedBlockId="p-does-not-exist"
          approximateSectionPath="Related Work"
          onBlockClick={vi.fn()}
        />,
      ),
    ).not.toThrow();

    const heading = screen.getByText("Related Work");
    const section = heading.closest("section");
    expect(section?.className).toContain("outline-sky-500");
    expect(section?.className).toContain("outline-dashed");
  });

  it("does not crash and highlights nothing when neither the block nor the section can be resolved", () => {
    expect(() =>
      render(
        <DocumentPane
          html={SAMPLE_HTML}
          selectedBlockId="nope"
          approximateSectionPath="Nonexistent Section"
          onBlockClick={vi.fn()}
        />,
      ),
    ).not.toThrow();

    const { container } = render(
      <DocumentPane
        html={SAMPLE_HTML}
        selectedBlockId="nope"
        approximateSectionPath="Nonexistent Section"
        onBlockClick={vi.fn()}
      />,
    );
    expect(container.querySelector(".outline-amber-500")).toBeNull();
    expect(container.querySelector(".outline-sky-500")).toBeNull();
  });
});
