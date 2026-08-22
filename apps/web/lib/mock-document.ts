// Hand-authored mock structured document for Track 5 (Document viewer).
//
// TODO(backend): replace mock-document.ts with real parsed content once
// an endpoint exists -- there is no backend endpoint that returns parsed
// document structure yet (frontend-prompt.md, Track 5). Do not invent one
// here; this file is a known, stated gap.
//
// `blockId`s below intentionally reuse a subset of the real blockIds
// already present in `mockIssues` (lib/mock-data.ts, generated from real
// engine output) -- e.g. "heading-2", "p-2", "figure-1", "table-1" --
// rather than inventing unrelated ids, so that DocumentViewer can be
// exercised against the same locations Track 1's issue list navigates to.

export type DocBlockType = "heading" | "paragraph" | "figure" | "table";

interface DocBlockBase {
  blockId: string;
  type: DocBlockType;
}

export interface HeadingBlock extends DocBlockBase {
  type: "heading";
  level: number;
  text: string;
}

export interface ParagraphBlock extends DocBlockBase {
  type: "paragraph";
  text: string;
}

export interface FigureBlock extends DocBlockBase {
  type: "figure";
  caption: string | null;
}

export interface TableBlock extends DocBlockBase {
  type: "table";
  caption: string | null;
}

export type DocBlock = HeadingBlock | ParagraphBlock | FigureBlock | TableBlock;

// Ordered as they'd appear in the manuscript. Not every mockIssues
// blockId needs a corresponding block here (e.g. ref-1/ref-2 live in a
// References section this mock keeps lightweight), but every block here
// that shares an id with a mockIssues location is a real reuse, not a
// coincidence.
export const mockDocument: DocBlock[] = [
  {
    blockId: "heading-1",
    type: "heading",
    level: 1,
    text: "Attention Mechanisms in Sparse Transformers",
  },
  {
    blockId: "heading-2",
    type: "heading",
    level: 2,
    text: "Abstract",
  },
  {
    blockId: "p-1",
    type: "paragraph",
    text: "This paper studies sparse attention patterns in transformer architectures and their effect on long-context reasoning. We propose a hybrid routing mechanism and evaluate it against three baseline models.",
  },
  {
    blockId: "heading-3",
    type: "heading",
    level: 2,
    text: "Related Work",
  },
  {
    blockId: "p-2",
    type: "paragraph",
    text: "Prior work on efficient attention (Smith and Lee, 2021) has explored fixed sparsity patterns, while later approaches learn the sparsity structure directly from data.",
  },
  {
    blockId: "heading-4",
    type: "heading",
    level: 4,
    text: "Dataset Details",
  },
  {
    blockId: "p-3",
    type: "paragraph",
    text: "We evaluate on two long-document benchmarks, described further in [3] and [7], covering both extractive and abstractive tasks.",
  },
  {
    blockId: "figure-1",
    type: "figure",
    caption: "Figure 1. Attention weight distribution across layers.",
  },
  {
    blockId: "table-1",
    type: "table",
    caption: "Table I. Dataset statistics by split.",
  },
  {
    blockId: "figure-2",
    type: "figure",
    caption: null,
  },
  {
    blockId: "heading-5",
    type: "heading",
    level: 2,
    text: "Conclusion",
  },
  {
    blockId: "p-4",
    type: "paragraph",
    text: "We presented a hybrid sparse attention mechanism and showed consistent gains over dense baselines on long-context benchmarks.",
  },
];
