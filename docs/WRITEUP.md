# Kohra: the safest hours to step out this winter

## The problem

In Delhi and across North India, winter brings three problems at once. Dense fog cuts visibility to under 200 m, delays trains and flights, and causes road accidents. Cold mornings and nights drop below 5°C. Air quality regularly crosses AQI 300, which is hazardous for everyone and especially for children, elders and people with asthma.

People check three different apps and still can't answer a simple question: **when is the best time today to go for a walk, commute, or take my parents out?**

## What I built

Kohra combines hourly visibility, feels-like temperature and air quality (US AQI) into one **outdoor score from 0 to 100** for each of the next 24 hours, for 10 North Indian cities. From that it:

- adapts to **who is going out**: Everyone, Asthma or lungs, Kids or Elders. Each profile makes the score and advice stricter, because AQI 150 is a different risk for a child or an asthma patient than for a healthy adult.
- picks the best windows for a walk or run, the morning commute and an evening outing
- gives short, practical advice in **English and Hindi** (N95 masks, fog driving, layering for cold)
- shows a 24-hour colour timeline (green, amber, red)
- sends a **daily 6 AM email brief** to anyone who subscribes, filtered by their city and health profile

It needs no login and no app install, works on mobile, and the Hindi option makes it usable for parents and grandparents too.

## Where AWS fits

The whole app is serverless and defined in one AWS SAM template:

- **AWS Lambda (Python 3.12):** one function serves the page and the API (forecast, scoring, subscriptions), and a second builds and sends the daily briefs.
- **Amazon API Gateway (HTTP API):** the public HTTPS endpoint.
- **Amazon DynamoDB:** single table, on-demand. It caches each city's forecast for 30 minutes (with TTL) and stores subscribers.
- **Amazon SNS:** email subscriptions with a **filter policy on city and health profile**, so one topic serves every combination and each person only gets the brief that fits them.
- **Amazon EventBridge Scheduler:** runs the brief at 06:00 Asia/Kolkata every day.
- **AWS SAM / CloudFormation:** the whole stack deploys with `sam deploy` and is removed with `sam delete`.

Weather and air-quality data come from Open-Meteo (free, no API key).

## How the score works

Each hour starts at 100 and loses points for poor air (up to 70), cold (up to 35) and fog (up to 40). A score of 70 or more is good, 45–69 is okay, and below 45 is avoid. The scoring is covered by unit tests, and the Lambda handlers are tested against mocked DynamoDB and SNS with moto.

## What's next

- Push notifications and WhatsApp alerts
- More cities, and station-level AQI where it's available
- Custom thresholds per person and push notifications for sudden AQI spikes

## AI tools used

Claude (Anthropic) helped with planning, code, tests and documentation. All code was written during the event.
