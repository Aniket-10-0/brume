# Brume

**Winter air, hour by hour.** Brume (an old word for mist) puts fog, cold and smog in one place and finds the safest hours to step out today.

Every winter, North India gets three problems at once: dense fog that delays trains and causes road accidents, cold mornings and nights, and air quality that regularly crosses AQI 300. Weather apps show these separately, and none of them answer the question people actually have: *when is the best time today to go for a walk, commute, or take my parents out?*

Brume combines hourly fog (visibility), cold (feels-like temperature) and air quality into one **outdoor score from 0 to 100** for each of the next 24 hours. It then picks the best windows for a walk or run, the morning commute and an evening outing, and gives short, practical advice in **English and Hindi**. Anyone can subscribe for a **6 AM email brief**.

**Live app:** https://xcpwe1m4we.execute-api.ap-south-1.amazonaws.com/ (deployed on AWS Lambda in ap-south-1, Mumbai)

**Demo video:** https://youtu.be/k9Jm8GVX4pM

Built for **Winter Hacks 2026** (WeMakeDevs × AWS Builder Center, Bharat Builds Tour, Event 03).

![Brume screenshot (sample data)](docs/screenshot.png)

## Features

- 10 North Indian cities: Delhi, Noida, Gurugram, Chandigarh, Amritsar, Jaipur, Lucknow, Kanpur, Varanasi, Patna
- Hourly outdoor score from visibility, feels-like temperature and US AQI, plus a count of how many of the next 24 hours are okay to be outside
- **Health profiles:** Everyone, Asthma or lungs, Kids, Elders. Each one makes the score and advice stricter (for example, asthma treats AQI 120 like AQI 190)
- Best time windows: walk or run (2 hours, daytime), morning commute, evening outing
- Plain-language advice in English and Hindi: N95 masks, fog driving, layering for cold
- Headline with the best time to step out, the main risks, and a one-line summary of the day ("Fog clears by 08:00. Air is worst at 00:00…")
- **Why this score:** the current score broken down into its air, cold and fog deductions, so the number is never a black box
- 24-hour timeline you can switch between outdoor score, AQI, fog and feels-like temperature, with the best walking window highlighted. Hover, tap or use the arrow keys to inspect any hour
- **Plan your own outing:** under the best times, pick how long (1 to 4 hours) and between which hours. Brume finds the best stretch, names its main risk and suggests the next best time
- **Take with you:** items picked from the forecast and shown under the advice: N95 mask, warm layers, gloves, low-beam headlights, torch, inhaler (asthma profile) or umbrella
- **Listen:** reads the day's brief aloud in English or Hindi (Web Speech API), for elders and anyone who would rather hear it
- **Add to calendar:** download any best window or planned outing as an `.ics` event
- **Share:** one button opens your phone's share sheet (WhatsApp, Telegram, SMS…) with today's brief, or copies it on desktop. Links keep the city, health profile and language, so family opens the same view
- **Near me:** picks the closest supported city from your location
- **Live on AWS trace:** the page shows the path of your last request (API Gateway → Lambda in Mumbai → DynamoDB) and whether it was a cache hit, with real timings from the Lambda
- Light and dark themes, and a background whose fog and smog haze follow the live conditions
- Daily email brief at 6 AM IST through Amazon SNS, filtered per city and health profile
- Works on mobile, with no login and no API keys

## Architecture

```
Browser ──> Amazon API Gateway (HTTP API)
               │
               ▼
         AWS Lambda: brume-api (Python 3.12)
           ├── GET  /                -> serves the web page
           ├── GET  /api/cities, /api/profiles
           ├── GET  /api/forecast    -> Open-Meteo weather + air quality -> score -> cached in DynamoDB (30 min)
           └── POST /api/subscribe   -> saves subscriber in DynamoDB + SNS email subscription (city + profile filter)

Amazon EventBridge Scheduler (06:00 Asia/Kolkata, daily)
               │
               ▼
         AWS Lambda: brume-daily-alert -> builds each subscribed city's brief -> Amazon SNS -> email
```

| AWS service | What it does in Brume |
|---|---|
| AWS Lambda | Runs the API, the scoring logic and the daily brief |
| Amazon API Gateway (HTTP API) | Public HTTPS endpoint for the page and the API |
| Amazon DynamoDB | Forecast cache (with TTL) and subscribers, single table, on-demand |
| Amazon SNS | Email subscriptions and daily briefs, with a filter policy per city and health profile |
| Amazon EventBridge Scheduler | Triggers the 6 AM IST brief |
| AWS SAM + CloudFormation | The whole stack is defined in `template.yaml` and deployed with one command |

Weather and air-quality data come from [Open-Meteo](https://open-meteo.com/) (free, no API key).

## How the score works

Each hour starts at 100 and loses points for:

| Factor | Penalty |
|---|---|
| Air (US AQI) | 0 (≤50), 10 (≤100), 25 (≤150), 40 (≤200), 55 (≤300), 70 (>300) |
| Cold (feels-like °C) | 0 at 15°C or above, up to 10 between 10–15°C, up to 35 below 10°C |
| Fog (visibility) | 10 (<5 km), 25 (<1 km or a fog weather code), 40 (<200 m) |

Health profiles scale the inputs before scoring. Asthma multiplies AQI by 1.6, kids and elders by 1.35. Kids and asthma feel 3°C colder, elders feel 5°C colder, and elders also get 25% more fog penalty.

70 and above is **good**, 45–69 is **okay**, below 45 is **avoid**. The logic lives in `src/brume.py` and is covered by tests.

## Run locally

Requires Python 3.10+.

```bash
python3 local_server.py
```

Open http://localhost:8000. This uses live Open-Meteo data. To use the bundled sample data (no internet), run `BRUME_FIXTURE=1 python3 local_server.py`.

Tests:

```bash
pip install -r requirements-dev.txt
python3 -m pytest -q
```

## Deploy to AWS

You need an AWS account, the AWS CLI and the AWS SAM CLI.

```bash
brew install awscli aws-sam-cli
```

**1. Sign in from the terminal**

```bash
aws login
```

If your AWS CLI doesn't have `aws login`, create an IAM user with an access key instead (IAM → Users → Create user → attach `AdministratorAccess` → Security credentials → Create access key → "Command Line Interface"), then run `aws configure` with region `ap-south-1`.

**2. Deploy**

```bash
git clone https://github.com/Aniket-10-0/brume.git
cd brume
sam deploy
```

No `sam build` step is needed, because the code has no external dependencies. When it finishes, the output **AppUrl** is your live app link.

If CloudFormation fails with *"The security token included in the request is invalid"* (seen with `aws login` sessions on brand-new accounts), give CloudFormation its own service role (trusted by `cloudformation.amazonaws.com`) and deploy with it: `sam package --s3-bucket <your-bucket> --output-template-file packaged.yaml`, then `aws cloudformation deploy --template-file packaged.yaml --stack-name brume --role-arn <role-arn> --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND`.

**3. Try the daily brief right away**

Subscribe on the page and click **Confirm subscription** in the email from AWS Notifications. Then:

```bash
aws lambda invoke --function-name brume-daily-alert \
  --cli-binary-format raw-in-base64-out \
  --payload '{"city":"delhi"}' out.json
```

**4. Clean up after judging**

```bash
sam delete
```

Everything fits in the AWS Free Tier for hackathon-level traffic.

## Project structure

```
template.yaml        AWS SAM template (Lambda, HTTP API, DynamoDB, SNS, EventBridge Scheduler)
samconfig.toml       Deploy settings (stack "brume", region ap-south-1)
src/app.py           Lambda handlers (API routes, daily brief)
src/brume.py         Scoring, best windows, bilingual advice, email text
src/weather.py       Open-Meteo client (standard library only)
src/store.py         DynamoDB cache and subscribers
src/static/index.html  Web page (vanilla HTML, CSS, JS)
local_server.py      Local preview server
tests/               Unit tests and mocked AWS tests (moto)
```

## Built with AI assistance

Following the hackathon rules, AI tools used: **Claude (Anthropic)** helped with planning, code, tests and documentation. All code was written during the event (Dec 17–20, 2026).

## License

MIT
