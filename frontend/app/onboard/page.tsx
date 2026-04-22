"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const WORK_AUTH_OPTIONS = [
  "US Citizen",
  "Green Card",
  "F1 OPT",
  "F1 STEM OPT",
  "H1B",
  "Needs Sponsorship",
];

export default function OnboardPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({
    fullName: "",
    email: "",
    jobTitle: "",
    workAuth: "US Citizen",
  });
  const [resume, setResume] = useState<File | null>(null);

  function handleChange(
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  }

  async function handleSubmit(e: React.SyntheticEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!resume) return;
    setError(null);
    setLoading(true);

    try {
      const body = new FormData();
      body.append("full_name", form.fullName);
      body.append("email", form.email);
      body.append("resume", resume);
      body.append("job_title", form.jobTitle);
      body.append("work_auth", form.workAuth);

      const res = await fetch("http://localhost:8000/api/onboard", {
        method: "POST",
        body,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Server error");
      }

      const data = await res.json();
      localStorage.setItem("username", data.username);
      router.push("/dashboard");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not connect to the backend. Make sure the API is running."
      );
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-1 items-center justify-center min-h-screen bg-zinc-50 px-6 py-16">
      <div className="w-full max-w-md">
        <div className="mb-8">
          <h1 className="text-3xl font-semibold text-zinc-900 tracking-tight">
            Let&apos;s get you set up
          </h1>
          <p className="mt-2 text-zinc-500">
            We&apos;ll use this to find the best matches for you.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-5">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="fullName">Full name</Label>
            <Input
              id="fullName"
              name="fullName"
              type="text"
              placeholder="Jane Smith"
              value={form.fullName}
              onChange={handleChange}
              required
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              name="email"
              type="email"
              placeholder="jane@example.com"
              value={form.email}
              onChange={handleChange}
              required
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="resume">Resume</Label>
            <input
              id="resume"
              name="resume"
              type="file"
              accept=".pdf,.docx"
              required
              onChange={(e) => setResume(e.target.files?.[0] ?? null)}
              className="block w-full text-sm text-zinc-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-zinc-100 file:text-zinc-700 hover:file:bg-zinc-200 cursor-pointer"
            />
            <p className="text-xs text-zinc-400">Accepts .pdf or .docx</p>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="jobTitle">Job title you&apos;re looking for</Label>
            <Input
              id="jobTitle"
              name="jobTitle"
              type="text"
              placeholder="Software Engineer"
              value={form.jobTitle}
              onChange={handleChange}
              required
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workAuth">Work authorization</Label>
            <select
              id="workAuth"
              name="workAuth"
              value={form.workAuth}
              onChange={handleChange}
              required
              className="flex h-8 w-full rounded-lg border border-input bg-background px-3 py-1 text-sm text-foreground shadow-xs transition-colors focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              {WORK_AUTH_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          {error && (
            <p className="text-sm text-red-500 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              {error}
            </p>
          )}

          <Button
            type="submit"
            size="lg"
            disabled={loading}
            className="mt-2 h-11 rounded-xl text-base"
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <svg
                  className="animate-spin h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8v8H4z"
                  />
                </svg>
                Setting up your profile…
              </span>
            ) : (
              "Find My Jobs"
            )}
          </Button>
        </form>
      </div>
    </div>
  );
}
