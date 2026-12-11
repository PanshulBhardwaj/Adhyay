import { LegalPage } from "@/components/landing/legal-page";

export const metadata = { title: "Privacy Policy" };

export default function PrivacyPage() {
  return (
    <LegalPage title="Privacy Policy">
      <p>This policy explains what Adhyay (&quot;we&quot;) collects, why, and the choices you have. Operator: [legal entity name, registered address]. Privacy contact / Grievance Officer: [name, email].</p>
      <h2>What we collect</h2>
      <ul>
        <li><b>Account:</b> email address and a password managed by our authentication provider. We do not ask for your date of birth.</li>
        <li><b>Age band and consent records:</b> whether you are under 18 or an adult, the consents given, and — for students under 18 — your parent or guardian&apos;s email and their decision.</li>
        <li><b>Preparation details:</b> exam target, class and preparation stage.</li>
        <li><b>Assessment data:</b> your answers, response times, confidence ratings and the learning profile computed from them.</li>
        <li><b>Study files:</b> PDFs you upload, text extracted from them, and the documents and practice questions generated for you.</li>
        <li><b>Practice answers</b> you submit, used to show chapter mastery.</li>
        <li><b>Security logs:</b> limited technical records (e.g. which account performed an action and when). We do not log passwords, one-time codes or document contents.</li>
      </ul>
      <h2>How we use it</h2>
      <p>Only to provide the service: scoring your assessment, recommending study techniques, generating your personalised documents, and keeping the service secure. We do not sell personal data, show advertising, or profile students for advertising.</p>
      <h2>AI processing</h2>
      <p>To generate study documents, extracted text from your PDF and your computed learning profile are sent to an AI model provider acting as our processor: [provider name and region]. Your assessment scores are calculated by our own rule-based engine, not by AI. We do not use your uploads to train AI models, and we configure providers not to train on them.</p>
      <h2>Children</h2>
      <p>Students under 18 can only use personalised features after a parent or guardian consents through a link sent to them. Guardians may withdraw consent or request deletion at any time via [contact].</p>
      <h2>Processors</h2>
      <ul><li>Authentication and storage: [Supabase, region]</li><li>Application hosting: [Vercel / AWS / Render, region]</li><li>AI model provider: [name, region]</li><li>Transactional email: [provider]</li></ul>
      <h2>Retention</h2>
      <p>Uploaded PDFs and generated documents are kept until you delete them, or for [365] days after upload, whichever is sooner. Account data is kept while your account is active and deleted when you delete your account. Security logs are kept for [12] months.</p>
      <h2>Your rights</h2>
      <p>You can access and export your data (Settings → Export), correct your details, delete individual files, withdraw consent and delete your account in the app. You may also contact us or, where applicable, your data protection authority (in India, the Data Protection Board).</p>
      <h2>Cookies and analytics</h2>
      <p>We use only cookies needed to keep you logged in. Fonts are self-hosted. Session replay is not used. [Describe any privacy-preserving analytics and opt-out if added.]</p>
      <h2>Security</h2>
      <p>Files are stored privately, served only to their owner via short-lived links, and checked for unsafe content. We maintain an incident response process and will notify affected users and authorities as required by law.</p>
      <p className="text-sm text-[var(--muted)]">Version 2026-12-v1 · Last updated [date]</p>
    </LegalPage>
  );
}
