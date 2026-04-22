import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <div className="flex flex-1 items-center justify-center min-h-screen bg-white">
      <div className="flex flex-col items-center text-center gap-8 px-6 max-w-2xl">
        <div className="flex flex-col items-center gap-4">
          <span className="text-sm font-medium tracking-widest text-zinc-400 uppercase">
            Career Copilot
          </span>
          <h1 className="text-5xl font-semibold leading-tight tracking-tight text-zinc-900">
            Find jobs you&apos;ll actually get hired for
          </h1>
          <p className="text-lg text-zinc-500 max-w-md leading-relaxed">
            Upload your resume. Get 5–10 perfectly matched jobs daily. Apply in
            one click.
          </p>
        </div>

        <Button asChild size="lg" className="px-8 py-3 text-base h-12 rounded-xl">
          <Link href="/onboard">Get Started</Link>
        </Button>

        <p className="text-sm text-zinc-400">
          Free to use &middot; No account required
        </p>
      </div>
    </div>
  );
}
