export type Dim = "D1" | "D2" | "D3" | "D4" | "D5" | "D6";

export const DIM_ORDER: Dim[] = ["D1", "D2", "D3", "D4", "D5", "D6"];
export const DIM_SHORT: Record<Dim, string> = {
  D1: "Concepts", D2: "Memory", D3: "Application", D4: "Problem-solving", D5: "Advanced reasoning", D6: "Accuracy",
};
export const DIM_HELP: Record<Dim, string> = {
  D1: "Understanding why ideas work and how variables relate.",
  D2: "Keeping formulas and definitions available after a delay.",
  D3: "Turning theory into a working solution, including changed conditions.",
  D4: "Choosing the right principle or strategy before calculating.",
  D5: "Handling unfamiliar, multi-concept problems.",
  D6: "Carrying out known methods without calculation, unit or reading slips.",
};

export interface Me {
  id: string; email: string; age_band: "unknown" | "under_18" | "adult"; processing_allowed: boolean;
  guardian_consent_pending: boolean; onboarded: boolean; has_learning_profile: boolean; is_admin: boolean;
  student_profile: null | { exam_target: string; academic_level: string; preparation_stage: string; preferences: Record<string, string> };
}

export interface Recommendation { dimension: Dim; priority: string; technique: string; how: string; why: string }

export interface Profile {
  id: string; version: number; created_at: string; dimension_scores: Record<Dim, number>;
  dimension_names: Record<Dim, string>; primary_focus: Dim | null; secondary_focus: Dim | null; strengths: Dim[];
  recommendations: Recommendation[]; assessment_confidence: "low" | "moderate" | "high"; disclaimer: string;
  evidence?: { dimensions: Record<Dim, { score: number; evidence_weight: number; confidence: string;
    items: { question_id: string; weight: number; credit: number; reason: string }[] }>; observations: string[] };
}

export interface Question {
  id: string; position: number; type: "single" | "multi" | "numeric" | "study"; prompt: string;
  options: { id: string; text: string }[]; unit: string | null; subject: string; ask_confidence: boolean; suggested_time_s: number;
}

export interface Material {
  id: string; subject: string; chapter: string; exam_target: string; filename: string; size_bytes: number;
  page_count: number; processing_status: string; created_at: string; likely_scanned?: boolean;
}

export interface Job {
  id: string; status: "queued" | "running" | "succeeded" | "failed"; stage: string; stages: string[];
  completed_stages: string[]; error: null | { code: string; message: string; stage: string }; document_id: string | null;
}

export interface DocumentItem {
  id: string; title: string; material_id: string; subject: string; chapter: string; exam_target: string;
  original_available: boolean; profile_version: number | null; generation_status: string; validation_status: string;
  created_at: string; job_id: string | null; validation_summary: { questions: number | null; warnings: string[] };
  teaching_plan?: { primary: Dim | null; secondary: Dim | null; style_directives: string[]; sequence: string[] } | null;
}

export interface PracticeQuestion {
  id: string; document_id: string; question_type: string; exam_category: string; difficulty: string; concept_tested: string;
  question: string; options: { id: string; text: string }[]; answer_unit: string; chapter: string; subject: string;
  attempted: boolean; last_correct: boolean | null;
}

export const EXAM_LABEL: Record<string, string> = { main: "JEE Main", advanced: "JEE Advanced", both: "Main + Advanced" };
export const SUBJECT_LABEL: Record<string, string> = { physics: "Physics", chemistry: "Chemistry", mathematics: "Mathematics" };
