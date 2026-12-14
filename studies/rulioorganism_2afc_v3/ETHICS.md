# Ethics, consent and data handling: v3 part-1 study (DRAFT for the researcher to review)

Status: draft written 12 December 2026; researcher details added the same day. Nothing here has been reviewed by an ethics committee. The
researcher must check every statement, fill the bracketed fields, and read section 4 before launch.

## 1. Study summary (for a reviewer)

- **Title:** Which abstract pattern is more beautiful?
- **Researcher:** Joel Dietz, Project Delphi, info@delphibio.org.
- **Purpose:** to learn whether people prefer computer-generated patterns that were evolved for long
  finite life over similar patterns that were not.
- **Participants:** 115 adults (18+) recruited on Prolific; desktop or laptop only; fluent
  English; Prolific approval rate of at least 95%. Raters from the two earlier pilots are excluded.
- **Procedure:** 24 screens, each showing two black-and-white abstract images side by side. The
  participant clicks the one they find more beautiful. About 3 minutes. No deception, no sensitive
  topics, no images of people, no free-text questions.
- **Payment:** US$0.80 for an estimated 3 minutes (about US$16 an hour); with Prolific's service fee (about a third, as in the first pilot), about US$123 for 115 participants (check the exact fee in Prolific), paid through Prolific.
- **Risks:** minimal; no more than everyday screen use. Possible mild boredom or eye strain.
- **Benefits:** none directly; the results inform research on aesthetics.

## 2. Information and consent screen (shown before the first trial)

> **Which abstract pattern is more beautiful?**
>
> This study is run by Joel Dietz of Project Delphi. It asks which of two
> abstract, computer-generated images you find more beautiful. You will see 24 pairs and click one
> image in each pair. There are no right or wrong answers, except on two screens where one side is
> blank; please choose the side with a pattern there. It takes about 3 minutes and pays US$0.80.
>
> **Your data.** We record your choices, the time between them, and your Prolific ID. Before analysis
> we replace your Prolific ID with a code that cannot be traced back to you without a key that only
> the researcher holds; the key is never published. We do not ask for your name, age, or any other
> personal details. Your coded choices will be published openly with the research so that others can
> check the results.
>
> **Taking part is voluntary.** You can stop at any time by closing this page or returning the study
> on Prolific, without giving a reason; incomplete responses are not used. If you want your data
> removed after finishing, message us through Prolific within 30 days, quoting your Prolific ID;
> after that the data may already be published in coded form.
>
> **Questions or concerns:** message Joel Dietz through Prolific or email info@delphibio.org.
>
> By clicking **I agree** you confirm that you are 18 or older, have read this information, and agree
> to take part.
>
> [ I agree ]   [ I do not agree ]  (choosing "I do not agree" ends the study; please return it on Prolific)

## 3. Data protection

- **Collected:** choices, timestamps, Prolific ID (from Prolific's export). Nothing else.
- **Pseudonymisation:** Prolific IDs are replaced by salted SHA-256 codes on ingest
  (`scripts/rulioorganism_2afc_ingest.py`); the salt and the ID-to-code map stay in
  `studies/*/private/`, which is git-ignored and never published.
- **Published:** coded choices, trial lists, plates, analysis code.
- **Retention of the key:** until 30 days after the last submission, then deleted, so that withdrawal requests can
  be honoured; after deletion the published data cannot be linked to anyone, even by the researcher.
- **GDPR (if the researcher is in the EU/UK or participants are):** Prolific IDs are pseudonymous
  personal data. The controller for the study data is Joel Dietz / Project Delphi (info@delphibio.org). Lawful basis: [consent, Art. 6(1)(a),
  or public-interest research, Art. 6(1)(e)/89 if available to the researcher]. The consent screen
  above doubles as the privacy notice; add the controller's identity and a contact for data requests.

## 4. Ethics determination: none will be sought

Decision by the researcher (Joel Dietz, 12 December 2026): no ethics committee or IRB determination
will be obtained for this study. It is a minimal-risk preference task with adults, no deception, no
sensitive topics, and pseudonymous data. In its place the study uses an informed-consent screen
(section 2), lets participants withdraw, and publishes only pseudonymised data. The preregistration and
any paper will state that no ethics review was sought.

Before launch, check Prolific's current researcher terms on ethical approval in your account and
confirm the study complies; some journals also require a determination, which this study will not have.

## 5. Checklist before launch

- [x] Researcher details filled (12 Dec 2026); pay and 30-day withdrawal window are proposals
- [ ] Lawful basis (section 3) chosen
- [x] Ethics determination: none sought (researcher's decision, 12 Dec 2026); Prolific terms to be checked
- [ ] Consent screen added as the first Task Builder screen, with "I do not agree" ending the study
- [ ] Preregistration filed (OSF or AsPredicted)
- [ ] Pilot raters from studies/rulioorganism_2afc and _v2 put on the Prolific block list
