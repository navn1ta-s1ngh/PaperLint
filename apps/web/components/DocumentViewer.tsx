// Renders the uploaded document and scrolls/highlights a block by
// block_id when an issue is selected (spec §7.4).
//
// TODO(backend): replace mock-document.ts with real parsed content once
// an endpoint exists -- there is no backend endpoint that returns parsed
// document structure yet, so this renders `mockDocument`
// (lib/mock-document.ts) instead of anything fetched from `apiClient`.

"use client";

import { useEffect, useRef } from "react";
import type { DocBlock } from "@/lib/mock-document";
import { mockDocument } from "@/lib/mock-document";

function BlockContent({ block }: { block: DocBlock }) {
  switch (block.type) {
    case "heading": {
      const sizeByLevel: Record<number, string> = {
        1: "text-xl font-bold",
        2: "text-lg font-semibold",
        3: "text-base font-semibold",
        4: "text-sm font-semibold uppercase tracking-wide text-gray-700",
      };
      const className = sizeByLevel[block.level] ?? "text-sm font-semibold";
      return <p className={className}>{block.text}</p>;
    }
    case "paragraph":
      return <p className="text-sm leading-relaxed text-gray-800">{block.text}</p>;
    case "figure":
      return (
        <div className="flex flex-col items-center gap-2 rounded border border-dashed border-gray-300 bg-gray-50 p-6 text-center">
          <span className="text-xs font-medium uppercase tracking-wide text-gray-400">
            Figure
          </span>
          <span className="text-xs text-gray-500">
            {block.caption ?? "No caption"}
          </span>
        </div>
      );
    case "table":
      return (
        <div className="flex flex-col items-center gap-2 rounded border border-dashed border-gray-300 bg-gray-50 p-6 text-center">
          <span className="text-xs font-medium uppercase tracking-wide text-gray-400">
            Table
          </span>
          <span className="text-xs text-gray-500">
            {block.caption ?? "No caption"}
          </span>
        </div>
      );
  }
}

export function DocumentViewer({ highlightedBlockId }: { highlightedBlockId?: string }) {
  const highlightedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (highlightedBlockId && highlightedRef.current) {
      highlightedRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [highlightedBlockId]);

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded border border-gray-200 p-4">
      {mockDocument.map((block) => {
        const isHighlighted = block.blockId === highlightedBlockId;
        return (
          <div
            key={block.blockId}
            ref={isHighlighted ? highlightedRef : undefined}
            className={
              isHighlighted
                ? "rounded outline outline-2 outline-offset-2 outline-amber-400 bg-amber-50 p-2"
                : "p-2"
            }
          >
            <BlockContent block={block} />
          </div>
        );
      })}
    </div>
  );
}
