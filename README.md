# [![StudyBuddyAI — open the interactive demo](.github/cover.png)](https://mevaserzehoray.com/studybuddy/index.html?lang=en)

**[Try the demo](https://mevaserzehoray.com/studybuddy/index.html?lang=en) · [Improved code](https://github.com/mevaser/studybuddy-ai-learning-assistant/tree/feature/studybuddy-engineering-v2) · [Test results](https://github.com/mevaser/studybuddy-ai-learning-assistant/actions/runs/51608889547) · [Original version](https://github.com/mevaser/studybuddy-ai-learning-assistant/tree/6e52736da403ff2f69497dfad88b70bf0b4c71fe)**

> **Engineering follow-up** — I rebuilt the request path in a local lab to check course access, protect student conversations and count repeated events once.

**AWS Lambda · Cognito · DynamoDB · Pinecone · JavaScript**  
[Try the student and lecturer demo](https://mevaserzehoray.com/studybuddy/index.html?lang=en) · [Student chat](frontend/pages-chat.html) · [Lecturer dashboard](frontend/pages-teacher.html)

A student gets stuck on a lecture topic late at night. The lecturer could address it in the next class, but only if they know where students are struggling. Our team built StudyBuddyAI to connect those two parts of a course.

## My contribution

I worked on indexing course materials, controlling the student chat experience and building the lecturer dashboard. A key decision was to offer **two views of the same activity**. A lecturer can follow one student's questions or look for patterns across the class.

## Try the workflow

1. Open the [portfolio demo](https://mevaserzehoray.com/studybuddy/index.html?lang=en) and explore the student profile. Interests help personalize explanations.
2. Ask about a course topic in the student chat.
3. Switch to the lecturer view to compare individual activity with class trends.

The demo recreates the workflow with sample data. The original AWS deployment has been retired. The HTML pages in this repository depend on that environment and cannot reproduce the full service on their own.

## Original architecture

| Layer | Responsibility |
| --- | --- |
| HTML, JavaScript, Bootstrap and Chart.js | Student chat, profiles and lecturer visualizations |
| Cognito and API Gateway | Authentication and access to the application APIs |
| Python on Lambda | Chat, retrieval, activity analysis and reporting |
| S3, OpenAI embeddings and Pinecone | Course documents and semantic retrieval |
| DynamoDB | User and session data |

## Engineering decisions

- **Separate course knowledge from conversation history.** Course material provides evidence for answers. Conversation history helps interpret follow-up questions.
- **Index documents before a question arrives.** The chat can retrieve relevant passages without processing the entire course on each request.
- **Make repeated confusion visible.** Topic trends, recurring questions and inactivity give lecturers specific signals to investigate.

## Read the code

| Follow a request | Source |
| --- | --- |
| Set up a student profile | [Profile](frontend/users-profile.html) · [Profile validation](backend/lambdas/CheckMissingField/lambda_function.py) |
| Index course files | [Document loader](ingestion/load_documents.py) · [Pinecone ingestion](ingestion/uploadtopineconeFixed.py) |
| Ask a question | [Student chat](frontend/pages-chat.html) · [Chat handler](backend/lambdas/GPTlambda/lambda_function.py) |
| Review learning patterns | [Topic classification](backend/lambdas/classify_topic/lambda_function.py) · [Lecturer report](backend/lambdas/generateLecturerReport/lambda_function.py) · [Dashboard](frontend/pages-teacher.html) |

[All 13 Lambda source files](backend/lambdas/) are extracted from the original deployment archives. These include experiments and helper functions. The repository preserves the original names for comparison. Bundled third-party dependencies are excluded.

## Local inspection

From the repository root, run `python -m unittest discover -s tests -v` to check the source layout without AWS credentials or provider calls. For the complete interaction, use the portfolio demo above.

The [export utility](tools/zip_all_lambdas.py) is retained for historical context. It requires an AWS account and is unrelated to local verification. The original deployment bundles remain available in [the earlier revision](https://github.com/mevaser/studybuddy-ai-learning-assistant/tree/ced11924cd4607e5ed69a248d1b2681a401eb899/extras%20for%20run%20local%20in%20dev/downloaded_lambdas).
