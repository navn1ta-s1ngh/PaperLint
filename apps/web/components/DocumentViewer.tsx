// Renders the uploaded document and scrolls/highlights a block by
// block_id when an issue is selected (spec §7.4). Not implemented yet
// -- Phase 5 (spec §15): needs a report's version and a way to render
// its structured content, neither of which exist before the parser and
// backend land.

export function DocumentViewer({ highlightedBlockId }: { highlightedBlockId?: string }) {
  return (
    <div className="flex h-full items-center justify-center rounded border border-dashed border-gray-300 text-sm text-gray-400">
      Document viewer — Phase 5{highlightedBlockId ? ` (would highlight ${highlightedBlockId})` : ""}
    </div>
  );
}
