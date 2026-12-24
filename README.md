# [![StudyBuddyAI — original portfolio demo](.github/cover.png)](https://mevaserzehoray.com/studybuddy/index.html?lang=en)

**StudyBuddyAI · Engineering v2**
[Original team project](https://github.com/mevaser/studybuddy-ai-learning-assistant/tree/6e52736da403ff2f69497dfad88b70bf0b4c71fe) · [Portfolio demo](https://mevaserzehoray.com/studybuddy/index.html?lang=en) · [Design decisions](docs/architecture.md) · [Tests](tests/)

How do you show a lecturer where students need help while keeping their conversations private? This branch explores that question with a working local lab, role checks and a testable AWS reference design.

## Original work and new work

Our team built a course assistant on AWS. I worked on course indexing, chat controls and the lecturer dashboard. The original cloud deployment has been retired. The original code and exports remain in the linked revision.

I rebuilt the request path for this branch to replace the original browser and Lambda entry points. The V2 lab uses synthetic enrollments, four bilingual notes and deterministic classification. It does not call GPT, Gemini, Pinecone or AWS. The existing portfolio demo is a separate experience.

## Try it locally

Use Python 3.11 or newer with the IANA time zone database. On Windows, install tzdata if needed.

```bash
git clone --branch feature/studybuddy-engineering-v2 https://github.com/mevaser/studybuddy-ai-learning-assistant.git
cd studybuddy-ai-learning-assistant
python demo.py
```

Open [English](http://127.0.0.1:8769/) or [עברית](http://127.0.0.1:8769/?lang=he). Keep this simulator on loopback. Use fictional questions only. Reloading starts a new sandbox.

1. Choose an interest as Noa and ask about DNS. The note and an example are displayed separately.
2. Switch to the lecturer. One student has asked a question. Two have not. The mean is 0.33 per enrolled student and 1 per active student.
3. Select Maya for an individual view. Switch courses and check the independent history.

## What changed

- [Access](backend/access.py) checks the verified subject, role and enrollment. Reports contain counts instead of chat text.
- [Analytics](backend/reports.py) includes students with zero questions, handles time zones and distinguishes quiet students from those with no activity.
- [Storage](backend/dynamo.py) queries paginated partitions. Transactions prevent duplicate counts. The [worker](backend/events.py) retries failures separately.
- [Retrieval](backend/retrieval.py) combines BM25 with a curated bilingual concept vocabulary. Answers quote a local note with a page reference or say that evidence is missing. The sample pack does not reproduce the original embedding model or support free-form generation.

## Verify offline

Use an isolated Python environment and Node 22+. Package installation downloads open-source tools. The tests need no accounts, API keys or live services.

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
node --test tests/login.test.mjs
cfn-lint template.yaml
```

The [workflow](.github/workflows/offline.yml) uses a standard Linux runner on the public repository. Moto simulates DynamoDB and SQS. The AWS template is for review only. No infrastructure is deployed.
