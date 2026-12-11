"use client";

import { useRouter } from "next/navigation";
import * as React from "react";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Segmented } from "@/components/ui/form";
import { Alert, PageHeader } from "@/components/ui/misc";
import { api } from "@/lib/api";

type Target = "main" | "advanced" | "both";
type Level = "class_11" | "class_12" | "dropper" | "other";
type Stage = "starting" | "building_basics" | "mid_syllabus" | "revision" | "final_months";

export default function OnboardingPage() {
  const { me, refresh } = useSession();
  const router = useRouter();
  const sp = me?.student_profile;
  const [target, setTarget] = React.useState<Target | null>((sp?.exam_target as Target) ?? null);
  const [level, setLevel] = React.useState<Level | null>((sp?.academic_level as Level) ?? null);
  const [stage, setStage] = React.useState<Stage | null>((sp?.preparation_stage as Stage) ?? null);
  const [detail, setDetail] = React.useState<"concise" | "standard" | "detailed">((sp?.preferences?.solution_detail as "standard") ?? "standard");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      await api("/me/student-profile", { method: "PUT", json: { exam_target: target, academic_level: level, preparation_stage: stage, preferences: { solution_detail: detail } } });
      await refresh();
      router.push(me?.has_learning_profile ? "/dashboard" : "/assessment");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save."); }
    finally { setBusy(false); }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="A little about your preparation" subtitle="Three quick choices. We don't ask you to judge your own strengths — the assessment works that out." />
      <Card>
        <CardBody>
          <form onSubmit={save} className="space-y-7">
            <Segmented name="target" label="Which exam are you preparing for?" value={target} onChange={setTarget}
              options={[{ value: "main", label: "JEE Main" }, { value: "advanced", label: "JEE Advanced" }, { value: "both", label: "Both" }]} />
            <Segmented name="level" label="Where are you academically?" value={level} onChange={setLevel}
              options={[{ value: "class_11", label: "Class 11" }, { value: "class_12", label: "Class 12" }, { value: "dropper", label: "Repeat year" }, { value: "other", label: "Other" }]} />
            <Segmented name="stage" label="How far along is your preparation?" value={stage} onChange={setStage}
              options={[{ value: "starting", label: "Just starting" }, { value: "building_basics", label: "Building basics" }, { value: "mid_syllabus", label: "Mid-syllabus" }, { value: "revision", label: "Revising" }, { value: "final_months", label: "Final months" }]} />
            <Segmented name="detail" label="Optional: how detailed should solutions be?" value={detail} onChange={setDetail}
              options={[{ value: "concise", label: "Concise" }, { value: "standard", label: "Standard" }, { value: "detailed", label: "Very detailed" }]} />
            {error && <Alert tone="danger">{error}</Alert>}
            <Button type="submit" size="lg" variant="accent" loading={busy} disabled={!target || !level || !stage}>Save and continue</Button>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
