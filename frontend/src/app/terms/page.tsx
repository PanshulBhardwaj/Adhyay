import { LegalPage } from "@/components/landing/legal-page";

export const metadata = { title: "Terms of Service" };

export default function TermsPage() {
  return (
    <LegalPage title="Terms of Service">
      <p>These terms govern your use of Adhyay, operated by [legal entity name, address]. By creating an account you agree to them.</p>
      <h2>The service</h2>
      <p>Adhyay provides a diagnostic assessment, a provisional learning profile and AI-assisted personalised study documents. The learning profile is an educational indicator, not a psychological, medical or official assessment. Generated content is checked automatically but may contain errors; verify important results with your textbook or teacher. We make no claim that use of Adhyay will improve exam results.</p>
      <h2>Eligibility</h2>
      <p>Students under 18 may use personalised features only with the consent of a parent or legal guardian.</p>
      <h2>Your uploads</h2>
      <p>Only upload material you have the right to use for your personal study. You keep any rights you have in your uploads; you grant us a limited licence to store and process them solely to provide the service to you. Generated documents are for your personal, non-commercial study use. Do not upload malicious files or attempt to manipulate the AI system.</p>
      <h2>Practice questions</h2>
      <p>Practice questions are original AI-generated questions in the style of JEE. They are not official or previous-year JEE questions unless explicitly sourced as such.</p>
      <h2>Copyright complaints</h2>
      <p>If you believe content on Adhyay infringes your copyright, contact [designated agent, email, postal address]. We will review valid notices, may remove content, and maintain a repeat-infringer policy. [Complete with DMCA agent registration details if offering a US-facing service.]</p>
      <h2>Termination</h2>
      <p>You may delete your account at any time. We may suspend accounts that violate these terms or threaten the security of the service.</p>
      <h2>Liability</h2>
      <p>[Limitation of liability and governing law clauses to be drafted by counsel.]</p>
      <p className="text-sm text-[var(--muted)]">Version 2026-12-v1 · Last updated [date]</p>
    </LegalPage>
  );
}
