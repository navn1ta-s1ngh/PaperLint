import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-8">
      <h1 className="text-2xl font-semibold">PaperLint</h1>
      <p className="text-gray-600">
        A deterministic linter for research papers. Upload a manuscript, get a
        list of everything that violates the target journal&apos;s submission
        template — before it gets desk-rejected.
      </p>
      <Link href="/dashboard" className="text-sm font-medium text-blue-600 hover:underline">
        Go to dashboard →
      </Link>
      <Link href="/viewer" className="text-sm font-medium text-blue-600 hover:underline">
        Open standalone report viewer (sample data) →
      </Link>
    </main>
  );
}
