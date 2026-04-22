"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const SALESFORCE_JD = `Salesforce Developer
Salesforce — Remote | Full-time

About the role:
We're looking for a skilled Salesforce Developer to join our team and build custom solutions on the Salesforce platform.

What you'll do:
- Develop and maintain Salesforce applications using Apex, Lightning Web Components, and Visualforce
- Integrate Salesforce with external systems via REST and SOAP APIs
- Design and implement custom workflows, process builders, and flows
- Write unit tests and ensure code coverage meets Salesforce deployment standards
- Collaborate with business stakeholders to gather requirements and deliver solutions

Who you are:
- 2+ years of Salesforce development experience
- Proficiency in Apex, SOQL, and Lightning Web Components
- Salesforce Platform Developer I certification preferred
- Experience with Sales Cloud, Service Cloud, or Experience Cloud
- Strong understanding of Salesforce data model and governor limits

Nice to have:
- Experience with Salesforce DX and version control (Git)
- Familiarity with CI/CD pipelines for Salesforce deployments
- Platform Developer II or advanced Salesforce certifications

Compensation: $120,000 – $160,000 base salary + benefits`;

interface ScoreResult {
  score: number;
  category: string;
  reasoning: string;
  skill_gaps: string[];
}

interface TailorResult {
  full_name: string;
  email: string;
  phone: string;
  summary: string;
  experience: {
    company: string;
    title: string;
    dates: string;
    bullets: string[];
  }[];
  skills: {
    languages: string[];
    frameworks: string[];
    databases: string[];
    tools: string[];
  };
  education: {
    institution: string;
    degree: string;
    dates: string;
  }[];
  changes_made: string[];
}

interface MatchResult {
  score_result: ScoreResult;
  tailor_result: TailorResult | null;
  status: string;
}

function Spinner() {
  return (
    <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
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
  );
}

function ScoreBadge({ score, category }: { score: number; category: string }) {
  const isHigh = category === "high_match";
  const isMedium = category === "medium_match";
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        isHigh
          ? "bg-emerald-100 text-emerald-700"
          : isMedium
          ? "bg-amber-100 text-amber-700"
          : "bg-zinc-100 text-zinc-500"
      }`}
    >
      {score}% match
    </span>
  );
}

function ResumePreview({ r }: { r: TailorResult }) {
  const allSkills = [
    ...r.skills.languages,
    ...r.skills.frameworks,
    ...r.skills.databases,
    ...r.skills.tools,
  ];

  return (
    <div className="bg-white border border-zinc-200 rounded-xl p-8 text-sm leading-relaxed">
      <div className="mb-6 border-b border-zinc-100 pb-5">
        <h2 className="text-2xl font-bold text-zinc-900">{r.full_name}</h2>
        <p className="text-zinc-500 mt-0.5">
          {r.email}
          {r.phone ? ` · ${r.phone}` : ""}
        </p>
      </div>

      <section className="mb-5">
        <h3 className="text-xs font-semibold uppercase tracking-widest text-zinc-400 mb-2">
          Summary
        </h3>
        <p className="text-zinc-700">{r.summary}</p>
      </section>

      {r.experience.length > 0 && (
        <section className="mb-5">
          <h3 className="text-xs font-semibold uppercase tracking-widest text-zinc-400 mb-3">
            Experience
          </h3>
          <div className="flex flex-col gap-5">
            {r.experience.map((exp, i) => (
              <div key={i}>
                <div className="flex items-baseline justify-between">
                  <div>
                    <span className="font-semibold text-zinc-900">
                      {exp.title}
                    </span>
                    <span className="text-zinc-500"> · {exp.company}</span>
                  </div>
                  <span className="text-xs text-zinc-400 shrink-0 ml-4">
                    {exp.dates}
                  </span>
                </div>
                <ul className="mt-2 flex flex-col gap-1.5 list-disc list-outside ml-4">
                  {exp.bullets.map((b, j) => (
                    <li key={j} className="text-zinc-600">
                      {b}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {allSkills.length > 0 && (
        <section className="mb-5">
          <h3 className="text-xs font-semibold uppercase tracking-widest text-zinc-400 mb-2">
            Skills
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {allSkills.map((s) => (
              <span
                key={s}
                className="rounded-md bg-zinc-100 px-2 py-0.5 text-xs text-zinc-700"
              >
                {s}
              </span>
            ))}
          </div>
        </section>
      )}

      {r.education.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-widest text-zinc-400 mb-2">
            Education
          </h3>
          {r.education.map((ed, i) => (
            <div key={i} className="flex justify-between">
              <div>
                <span className="font-medium text-zinc-900">{ed.degree}</span>
                <span className="text-zinc-500"> · {ed.institution}</span>
              </div>
              <span className="text-xs text-zinc-400">{ed.dates}</span>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const [username, setUsername] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MatchResult | null>(null);

  useEffect(() => {
    setUsername(localStorage.getItem("username"));
  }, []);

  async function findMatches() {
    if (!username) return;
    setError(null);
    setLoading(true);
    setResult(null);

    try {
      const res = await fetch("http://localhost:8000/api/match", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username,
          job_description: SALESFORCE_JD,
        }),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Server error");
      }

      const data: MatchResult = await res.json();
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong. Try again."
      );
    } finally {
      setLoading(false);
    }
  }

  const score = result?.score_result.score ?? 0;
  const isStrongEnough = score >= 55;

  return (
    <div className="flex flex-col min-h-screen bg-zinc-50">
      <header className="bg-white border-b border-zinc-200 px-8 py-4 flex items-center justify-between">
        <div>
          <span className="text-xs font-semibold uppercase tracking-widest text-zinc-400">
            Career Copilot
          </span>
          <h1 className="text-xl font-semibold text-zinc-900 mt-0.5">
            Your matches today
          </h1>
        </div>
        {username && (
          <p className="text-sm text-zinc-500 truncate max-w-xs">{username}</p>
        )}
      </header>

      {!result && !loading && (
        <div className="flex flex-1 items-center justify-center">
          <div className="flex flex-col items-center gap-4 text-center">
            <div className="text-4xl">🎯</div>
            <h2 className="text-xl font-semibold text-zinc-900">
              Ready to find your match?
            </h2>
            <p className="text-zinc-500 max-w-sm">
              We&apos;ll score a Salesforce Developer role against your profile
              and tailor your resume if it&apos;s a strong fit.
            </p>
            {error && (
              <p className="text-sm text-red-500 bg-red-50 border border-red-200 rounded-lg px-4 py-2 max-w-sm">
                {error}
              </p>
            )}
            <Button
              size="lg"
              onClick={findMatches}
              disabled={!username}
              className="mt-2 h-11 px-8 rounded-xl text-base"
            >
              Find My Matches
            </Button>
            {!username && (
              <p className="text-xs text-zinc-400">
                No profile found —{" "}
                <a href="/onboard" className="underline">
                  complete onboarding first
                </a>
              </p>
            )}
          </div>
        </div>
      )}

      {loading && (
        <div className="flex flex-1 items-center justify-center">
          <div className="flex flex-col items-center gap-4 text-center">
            <Spinner />
            <p className="text-zinc-500 text-sm">
              Scoring and tailoring your resume…
            </p>
          </div>
        </div>
      )}

      {result && (
        <div className="flex flex-1 overflow-hidden">
          <aside className="w-[40%] border-r border-zinc-200 overflow-y-auto bg-white">
            <div className="px-6 py-4 border-b border-zinc-100 flex items-center justify-between">
              <p className="text-xs font-semibold uppercase tracking-widest text-zinc-400">
                1 result
              </p>
              <button
                onClick={() => setResult(null)}
                className="text-xs text-zinc-400 hover:text-zinc-700"
              >
                Run again
              </button>
            </div>

            <div className="px-6 py-5">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="font-semibold text-zinc-900">Salesforce</p>
                  <p className="text-sm text-zinc-600 mt-0.5">Developer</p>
                  <p className="text-xs text-zinc-400 mt-0.5">Remote</p>
                </div>
                <ScoreBadge
                  score={result.score_result.score}
                  category={result.score_result.category}
                />
              </div>

              <p className="mt-4 text-sm text-zinc-600 leading-relaxed">
                {result.score_result.reasoning}
              </p>

              {result.score_result.skill_gaps.length > 0 && (
                <div className="mt-4">
                  <p className="text-xs font-semibold uppercase tracking-widest text-zinc-400 mb-2">
                    Skill gaps
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {result.score_result.skill_gaps.map((gap) => (
                      <Badge key={gap} variant="outline" className="text-xs">
                        {gap}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              <p className="mt-4 text-xs text-zinc-400 italic">
                Status: {result.status}
              </p>
            </div>
          </aside>

          <main className="flex-1 flex flex-col overflow-hidden bg-zinc-50">
            <div className="px-8 py-5 border-b border-zinc-200 bg-white flex items-center justify-between">
              <div>
                <h2 className="font-semibold text-zinc-900">
                  {isStrongEnough
                    ? "Tailored resume preview"
                    : "Match analysis"}
                </h2>
                <p className="text-sm text-zinc-500 mt-0.5">
                  Salesforce Developer · Remote
                </p>
              </div>
              {isStrongEnough && result.tailor_result && (
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" asChild>
                    <a
                      href="https://salesforce.com/careers"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Apply Now
                    </a>
                  </Button>
                  <Button size="sm" variant="secondary">
                    Download PDF
                  </Button>
                </div>
              )}
            </div>

            <div className="flex-1 overflow-y-auto p-8">
              {isStrongEnough && result.tailor_result ? (
                <ResumePreview r={result.tailor_result} />
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-center gap-4">
                  <div className="text-4xl">⚠️</div>
                  <h3 className="text-lg font-semibold text-zinc-800">
                    Not a strong match
                  </h3>
                  <p className="text-zinc-500 max-w-sm text-sm leading-relaxed">
                    Score of {score}/100 is below our threshold to tailor a
                    resume. This role likely requires skills or experience your
                    profile doesn&apos;t yet cover.
                  </p>
                  {result.score_result.skill_gaps.length > 0 && (
                    <p className="text-sm text-zinc-400">
                      Key gaps:{" "}
                      {result.score_result.skill_gaps.slice(0, 3).join(", ")}
                    </p>
                  )}
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setResult(null)}
                    className="mt-2"
                  >
                    Try a different job
                  </Button>
                </div>
              )}
            </div>
          </main>
        </div>
      )}
    </div>
  );
}
