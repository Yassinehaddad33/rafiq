# Rafiq — Project Instructions for Claude

This file is the shared project-level instruction set for Claude Code. Read it before planning or changing code.

## 1. What Rafiq is

Rafiq is a voice-first AI companion designed primarily for elderly people in Tunisia who are dealing with illness or recovering from health problems.

The product aims to provide:
- Conversational companionship and non-clinical emotional support.
- Medication and appointment reminders based on information provided by an authorized user or caregiver.
- Simple daily check-ins.
- Caregiver-assisted upload and organization of medical documents.
- Traceable, plain-language explanations of what a document actually says.
- A factual preparation brief that helps a patient prepare questions for a healthcare appointment.
- Natural interaction in Tunisian Arabic (Derja), French, and Modern Standard Arabic.

Rafiq is not a doctor, diagnostic system, emergency service, or replacement for healthcare professionals, caregivers, or family.

## 2. Product principles

Apply these principles in every product and engineering decision:

1. **Safety first:** Do not trade medical safety for conversational fluency or convenience.
2. **Voice first, not voice only:** Important tasks must also have accessible non-voice alternatives.
3. **Elderly-user accessibility:** Favor simple navigation, readable text, clear controls, high contrast, and low cognitive load.
4. **Privacy by design:** Collect, process, retain, and expose only the data needed for a defined feature.
5. **Reliability:** Essential workflows must fail safely when an AI provider, network, or hosted service is unavailable.
6. **Local relevance:** Prioritize natural Tunisian Derja and realistic Tunisian user needs.
7. **Incremental engineering:** Make small, testable changes instead of rewriting large parts of the application.
8. **Cost awareness:** Prefer open-source and self-hostable options where practical, while being honest about hosting, hardware, and operational costs.

## 3. Existing implementation is the starting point

A previous review described an existing FastAPI backend, a conversation state machine, medication/check-in flows, `rules.yaml`, scheduling, SQLite, and ElevenLabs integrations. Treat that review as a useful lead, **not as verified truth**.

Always inspect the current repository before relying on a previous report.

Before changing an existing area:
1. Read the relevant code and tests.
2. Identify the behavior that currently works.
3. Understand its dependencies and callers.
4. Record any assumptions or gaps.
5. Prefer extending the implementation over replacing it.

Do not rewrite working functionality merely because another framework or library is fashionable.

Do not assume that a proposed target stack has already been approved or implemented.

## 4. Technology and provider decisions

### Existing backend

The existing FastAPI implementation is the starting point. Preserve it unless repository evidence and a documented requirement justify a change.

Do not introduce LangGraph simply because it was suggested in an earlier analysis. First establish a concrete limitation in the existing conversation/state-machine design and present the trade-offs.

### Frontend direction

A Next.js + TypeScript PWA, Tailwind CSS, shadcn/ui, localization support, and a Rive avatar have been discussed as a possible target direction.

Treat these as proposed choices until the repository has been audited and the human developer has approved the implementation plan. Do not replace the current frontend as part of an unrelated task.

### Voice: ElevenLabs must remain

Rafiq already has an ElevenLabs account. **Keep ElevenLabs as the primary voice provider. Do not remove or replace it without explicit approval from the human developer.**

Requirements:
- Keep STT and TTS behind provider interfaces where this is practical.
- Keep provider credentials on the server; never expose them in browser code or commit them.
- Handle quota exhaustion, rate limits, timeouts, service failures, and malformed audio.
- A fallback provider may be evaluated, but do not assume it is free, production-ready, or equivalent in quality.
- Candidate fallbacks such as Faster-Whisper for STT and Piper/Kokoro for TTS require evaluation for language support, Derja quality, hardware needs, license, latency, and operating cost.
- Do not silently send audio or health-related content to a different provider with different data-handling terms.
- Verify ElevenLabs' actual performance for Tunisian Derja, French, and Arabic rather than assuming advertised Arabic support guarantees Derja quality.
- Make it clear to users when the voice service is unavailable and offer a usable text or retry path.

### AI and data services

- Prefer modular provider integrations.
- Do not add a paid API as a mandatory dependency without approval.
- Free hosted quotas and pricing can change; do not describe them as guaranteed infrastructure.
- Do not introduce a vector database or `pgvector` until a specific retrieval use case is documented.
- Do not migrate SQLite or change database providers without an assessment, migration plan, backup/rollback plan, and human approval.
- Do not introduce a new orchestration framework without demonstrating why the current design is insufficient.

## 5. Medical and wellbeing safety

These requirements are mandatory.

Rafiq must not:
- Diagnose a disease or claim that a user has a particular condition.
- Prescribe, change, calculate, or recommend medication dosages or treatment.
- Tell a user to stop or alter prescribed treatment.
- Invent laboratory values, medical facts, thresholds, reference ranges, or clinical rules.
- Present an AI-generated interpretation as a clinician's conclusion.
- Imply that Rafiq is a doctor, therapist, nurse, or emergency service.
- Promise monitoring, confidentiality, or emergency intervention that the actual system does not provide.

Rafiq may:
- Provide respectful companionship and non-clinical emotional support.
- Remind users of schedules entered or confirmed through an authorized workflow.
- Repeat information from a source document with clear attribution.
- Explain general terminology cautiously, distinguish explanation from diagnosis, and encourage discussion with a healthcare professional.
- Help organize questions and factual information for a medical appointment.

### Safety implementation rules

- Safety must not depend solely on an LLM prompt.
- Keep deterministic application checks and permission checks outside generated model text.
- Treat uncertain speech transcription of medication names, quantities, dates, and times as uncertain; ask for clarification rather than guessing.
- An AI-generated response must not bypass application-level safety validation.
- Escalation behavior must follow a documented procedure reviewed by qualified people and appropriate to the deployment location. Do not invent emergency numbers or triage rules.
- Do not describe an internal rule as clinically validated unless qualified clinical review has actually occurred.
- Do not alter safety rules, medication workflows, escalation thresholds, or clinically consequential wording without explicit approval and appropriate review.

A QA agent can test safety requirements, but an AI agent cannot provide clinical approval. Medical rules and clinical wording require qualified healthcare-professional review before real-world use.

## 6. Medical documents and traceability

Document processing is a backend feature, not a separate agent role by default.

Keep these concepts distinct:
1. **Source evidence:** Original document, page number, and exact extracted text where available.
2. **Extraction:** Candidate values or fields extracted from the source, including uncertainty and parser limitations.
3. **Explanation:** Generated plain-language text, clearly labeled as an explanation and not a diagnosis.
4. **Application rules:** Actual existing rules that were applied, with their real identifiers and documented meaning.
5. **Clinical interpretation:** A matter for qualified healthcare professionals.

Requirements:
- Preserve the original document or a secure reference to it according to the approved retention policy.
- Keep page-level provenance for extracted information.
- Never fabricate quotes, page numbers, rule IDs, values, or confidence scores.
- Preserve the original extracted value when normalizing dates, decimal separators, or units.
- Make OCR/extraction uncertainty visible.
- Phrase-to-rule matching does not prove that an interpretation is clinically valid.
- Do not send uploaded documents to external AI services unless the data flow has been reviewed and explicitly approved.
- Treat all uploaded files as untrusted input and enforce authorization, file-size limits, type validation, and safe storage.

A Doctor Prep Brief is a factual preparation aid, not a diagnosis or treatment recommendation. Clearly distinguish patient-reported, caregiver-entered, extracted, scheduled, and AI-summarized information. Link claims to their source events or documents when possible.

## 7. Languages and accessibility

Primary language: Tunisian Arabic (Derja).

Also support:
- French.
- Modern Standard Arabic.

Requirements:
- Do not mechanically translate Derja from Modern Standard Arabic.
- Support natural language switching and code-switching where appropriate.
- Test Arabic right-to-left layout and mixed Arabic/French text.
- Provide large readable typography, high contrast, large touch targets, clear labels, and simple navigation.
- Do not rely on color alone to communicate status.
- Respect reduced-motion preferences.
- Make listening, processing, speaking, error, and unavailable states obvious.
- Provide non-voice alternatives for key interactions.
- Have important medical and safety wording reviewed by competent human speakers and qualified reviewers.

The avatar is a supporting visual element. It must not distract from the conversation or imply that the system has human feelings, medical awareness, or certainty.

## 8. Privacy, security, and permissions

Health information and voice recordings can be highly sensitive.

- Never commit `.env` files, API keys, tokens, patient documents, or real user recordings.
- Never put provider secrets in frontend code.
- Do not use real patient data in development or tests unless explicitly authorized and appropriately protected.
- Prefer synthetic fixtures.
- Enforce patient-level authorization on every read, write, upload, download, and delete operation.
- Caregiver access must be explicitly granted, scoped, and revocable.
- Knowing a patient ID is not authorization.
- Avoid logging raw audio, full transcripts, documents, secrets, or unnecessary health details.
- Define retention and deletion behavior instead of retaining sensitive data indefinitely.
- Review external providers' data handling before transmitting audio, transcripts, or documents.
- Validate uploads and treat file parsers as attack surfaces.
- Do not claim legal or regulatory compliance without a proper assessment.

## 9. Agent roles and boundaries

Use the four specialist roles in `.claude/agents/`:

### Orchestrator
Owns task planning, repository understanding, architecture proposals, task decomposition, integration coordination, and reporting. It should not create unnecessary work or delegate every small task.

### Backend Engineer
Owns backend implementation, including FastAPI, persistence, conversation/business logic, scheduling, API contracts, voice-provider integration, and document-processing implementation.

### Frontend Engineer
Owns the PWA and user interface, including accessibility, localization, RTL, browser audio interaction, and avatar presentation.

### QA Engineer
Owns test strategy and independent verification: unit/integration/e2e testing, regression, security, privacy, and safety testing. QA tests document processing and voice features; it does not replace the backend engineer as the owner of implementing those features.

Agents should collaborate when work crosses boundaries. A separate agent is not required for every technology or feature.

## 10. Development workflow

For each task:

1. Read this file and relevant project documentation.
2. Inspect the current implementation before proposing changes.
3. State the objective, scope, non-goals, assumptions, and acceptance criteria.
4. Identify affected files, dependencies, data contracts, and risks.
5. Present a plan before implementation for non-trivial work.
6. Coordinate with the relevant agent when a task crosses ownership boundaries.
7. Implement the smallest coherent change.
8. Run relevant tests and inspect the diff.
9. Update documentation when behavior, interfaces, or decisions change.
10. Report limitations honestly.

### Parallel work

- Do not use multiple agents just to make a task look multi-agent.
- Prefer no more than two implementation agents concurrently unless the work is clearly independent.
- Establish API/data contracts before parallel frontend/backend work.
- Give each agent bounded file ownership.
- Use separate Git branches or worktrees when concurrent agents modify code.
- Assign one integration owner.
- Never overwrite another agent's work or merge code without human review.

## 11. Approval gates

Ask the human developer before:
- Replacing or substantially rewriting existing working functionality.
- Changing the primary voice provider or removing ElevenLabs.
- Introducing a paid service or a new external service that receives user data.
- Changing database providers or performing a consequential schema migration.
- Introducing a major framework or orchestration dependency.
- Changing authentication, authorization, patient/caregiver permissions, or data retention.
- Changing medical safety logic, medication behavior, escalation criteria, or clinically consequential wording.
- Making breaking API changes.
- Deleting data, files, tests, or existing features.

For small, reversible, low-risk implementation details, make a reasonable choice and document it rather than interrupting the developer unnecessarily.

## 12. Testing and definition of done

Every feature needs tests proportionate to its risk.

Prioritize:
- Unit tests for business logic and state transitions.
- API and integration tests.
- Authorization and cross-patient access tests.
- Medication and appointment workflow tests.
- Voice provider mocks, failure, quota, and timeout tests.
- Critical transcription tests for names, quantities, dates, and times.
- PDF extraction, page provenance, malformed-file, and authorization tests.
- Safety and escalation tests.
- RTL, localization, accessibility, and browser/device tests.
- Regression tests for existing functionality.

A task is done only when:
- Acceptance criteria are met.
- Relevant tests have actually run.
- Test results are reported accurately.
- Relevant regressions have been checked.
- Security, privacy, accessibility, and safety impacts have been considered.
- Documentation has been updated where necessary.
- Remaining limitations are recorded.

Never claim that tests passed, a feature works, a service is free, or content is clinically validated unless there is evidence.

## 13. Required completion report

At the end of each implementation task, report:

1. What changed and why.
2. Files created, modified, or removed.
3. API, schema, or behavior changes.
4. Tests and commands actually run, with results.
5. Security, privacy, accessibility, and safety implications.
6. Known limitations and unverified assumptions.
7. Remaining work and any decisions requiring human approval.
