# SSC CGL daily current affairs

The live job runs in ChatGPT Tasks at 05:30 Asia/Kolkata every day with a 06:00 delivery target. Web search gathers dated reports and the connected Gmail account sends the email. No laptop or GitHub Actions runner is needed. Manage the schedule, recipient and permissions in Tasks. This public repository contains the reusable task instructions and a local preview renderer. Editing this repository does not change the live task.

## Sources

Check [PIB](https://www.pib.gov.in/), [RBI](https://www.rbi.org.in/), [ISRO](https://www.isro.gov.in/), [MEA](https://www.mea.gov.in/), relevant ministries, official sports bodies and [UN](https://www.un.org/) agencies. Link each item to the specific release. Keep dated revision separate from new developments.

## Preview

With Node.js 18+ run `node digest.cjs < example.json > issue.html` and open issue.html. No dependencies or credentials are needed. Each point has a topic, fact, source label and HTTPS URL. Each quiz entry has a question, four distinct choices and the correct answer text. The sample is a short revision issue. The renderer checks structure, not factual accuracy.

To reuse the scheduled job, replace the recipient placeholder in task.txt privately and configure one daily task with connected Gmail and web search. Never commit addresses or tokens.

