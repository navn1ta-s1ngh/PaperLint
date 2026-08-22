// Auth is Phase 4 work on the backend (spec §15) -- routes still 501 for
// real requests, so this form resolves against the frozen mock layer
// (lib/mock-data.ts's `useMock` flag) instead of hitting the network,
// while still calling through `apiClient` the same way it would against
// a live backend once `NEXT_PUBLIC_USE_MOCK=false`.

"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiClient } from "@/lib/api-client";
import { useMock } from "@/lib/mock-data";
import type { AuthTokens } from "@/lib/types";

// Client-side shape checks only -- never a stand-in for a server-side
// rule (spec §6.3: the frontend never re-implements backend logic).
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;

interface FieldErrors {
  email?: string;
  password?: string;
}

function validate(email: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  if (!email.trim()) {
    errors.email = "Email is required.";
  } else if (!EMAIL_PATTERN.test(email.trim())) {
    errors.email = "Enter a valid email address.";
  }
  if (!password) {
    errors.password = "Password is required.";
  } else if (password.length < MIN_PASSWORD_LENGTH) {
    errors.password = `Password must be at least ${MIN_PASSWORD_LENGTH} characters.`;
  }
  return errors;
}

// No live backend yet, so under the mock flag we resolve a fake token
// instead of routing through `apiClient.login`'s real `fetch` call
// (which would just 501). Swap to `apiClient.login` unconditionally once
// `NEXT_PUBLIC_USE_MOCK=false`.
function mockLogin(): Promise<AuthTokens> {
  return new Promise((resolve) => {
    setTimeout(() => resolve({ accessToken: "mock-access-token", tokenType: "bearer" }), 300);
  });
}

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setFormError(null);

    const errors = validate(email, password);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setSubmitting(true);
    try {
      // Auth is cookie-based (api-client.ts sends credentials: "include"
      // and the backend's intended design is an httpOnly cookie, not a
      // JS-readable token) -- the resolved AuthTokens value isn't stashed
      // client-side; a successful call is itself the signal to navigate.
      await (useMock ? mockLogin() : apiClient.login(email.trim(), password));
      router.push("/dashboard");
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Login failed. Try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto flex max-w-sm flex-col gap-4 p-8">
      <h1 className="text-xl font-semibold">Log in</h1>
      <form className="flex flex-col gap-3" onSubmit={handleSubmit} noValidate>
        <div className="flex flex-col gap-1">
          <label htmlFor="email" className="text-sm text-gray-700">
            Email
          </label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="rounded border border-gray-300 px-3 py-2 text-sm focus:border-gray-400 focus:outline-none"
            autoComplete="email"
          />
          {fieldErrors.email && <p className="text-xs text-red-600">{fieldErrors.email}</p>}
        </div>
        <div className="flex flex-col gap-1">
          <label htmlFor="password" className="text-sm text-gray-700">
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="rounded border border-gray-300 px-3 py-2 text-sm focus:border-gray-400 focus:outline-none"
            autoComplete="current-password"
          />
          {fieldErrors.password && <p className="text-xs text-red-600">{fieldErrors.password}</p>}
        </div>
        {formError && <p className="text-sm text-red-600">{formError}</p>}
        <button
          type="submit"
          disabled={submitting}
          className="rounded bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:bg-gray-400"
        >
          {submitting ? "Logging in…" : "Log in"}
        </button>
      </form>
      <p className="text-sm text-gray-500">
        Don&apos;t have an account?{" "}
        <Link href="/register" className="text-gray-900 underline">
          Register
        </Link>
      </p>
    </main>
  );
}
