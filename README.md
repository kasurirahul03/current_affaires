# SSC CGL morning email

The GitHub workflow starts at 23:47 UTC (05:17 IST the next day). Delivery by 06:00 IST is a target. GitHub may delay scheduled jobs. Check Actions periodically for failures or disabled schedules.

The Python standard library fetches English releases from PIB Delhi and RSS from The Hindu, The Indian Express and UN News. See FEEDS in daily.py for URLs. The script selects up to 12 topic-matched headlines from yesterday and today in India, removes overlapping items and makes up to five fill-in-the-blank MCQs from recognizable names. These are linked headlines with keyword filters, not independently verified summaries. Topics can be missed. With no eligible headlines the job fails without sending old material.

## Setup

Keep the existing ChatGPT task active during preview. On a Mac with git and GitHub CLI, run bash install.sh from the unzipped package. It uses a temporary clone of kasurirahul03/current_affaires, checks the starting commit and pushes only reviewed project files to main. The current local project stays untouched. It defaults to preview, collects the sender and recipient Gmail addresses and a dedicated 16-character Google app password, then saves them as encrypted Actions secrets GMAIL_USER, DIGEST_TO and GMAIL_APP_PASSWORD. Never share the password in chat or put it in code. A dedicated sending account limits access. Only use this setup if you trust people who can edit workflows.

Create an app password at https://myaccount.google.com/apppasswords after enabling two-step verification. Some accounts do not support app passwords. The existing ChatGPT route does not require this.

Check the manual preview in Actions. Only after it succeeds, pause the existing ChatGPT task and run bash enable.sh from this package to enable scheduled mail. Do this after today's email and before the next morning. Manual runs and re-runs never send. The first scheduled delivery is the first live SMTP test. Check Gmail Sent and Actions after that run. If switching back, first set SSC_SEND to no under Settings > Secrets and variables > Actions > Variables. Revoke the app password when no longer required.

## Local check

Run python3 -m unittest -v and python3 daily.py with Python 3.11+ and Node 18+ in the project root. Open issue.html. Local --send uses the three environment variables and sends a real message. Do not use it alongside scheduled delivery. example.json, preview.html and task.txt are previous examples and are not read by the workflow.
