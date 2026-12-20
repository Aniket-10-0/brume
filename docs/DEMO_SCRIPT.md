# Brume: 3-minute demo video script

The judges score only what the video and repo show, and the video has to show AWS. Record the deployed app (the `AppUrl` from `sam deploy`), not localhost, and keep a browser tab with the AWS Console open for the last part.

## 0:00 – 0:20 · The problem (who it's for)

On screen: the hero, with Delhi selected.

> "Every winter in North India, people juggle three apps: fog, cold and air quality. None of them answers the real question: when is it safe to go for a walk, do the school run, or take my parents out? Brume answers it in one number."

## 0:20 – 1:05 · The core: one score, the best time, and why

- Point at **Best time to step out** and the **outdoor score** dial. Read the one-line summary.
- Scroll to **Why this score**: "It starts at 100 and loses points for air, cold and fog. Right now air takes away 70."
- Switch **Planning for** from *Everyone* to *Asthma or lungs*: the score drops and the advice gets stricter. "AQI 150 is a different risk for an asthma patient."
- On the **Next 24 hours** timeline, switch between *Score*, *AQI* and *Fog*, and tap an hour.

## 1:05 – 1:50 · Planning features

- Open **Plan your own outing**, choose *3 h*, *between 08:00 and 20:00*. "It finds the best three hours and tells me the main risk." Click **Add to calendar**.
- Under **Heads up**, point at **Take with you**: "N95 mask, low-beam headlights, gloves, picked from the forecast."
- Switch to **हिं**, then click **सुनें** (Listen) for a few seconds: "My grandparents can listen in Hindi."
- Tap **Share** on your phone and pick WhatsApp: "The link opens the same city, profile and language."

## 1:50 – 2:45 · Where AWS fits (must be on screen)

Start in the app: scroll to **How it works**. The **Your last request, live on AWS** box shows the path API Gateway → Lambda (Mumbai) → DynamoDB. Switch the profile and come back: a new profile goes to Open-Meteo and is saved, and a repeat visit shows **cache hit** in a few milliseconds. Then the AWS Console:

1. **CloudFormation → stack `brume`:** "The whole app is one AWS SAM template, deployed with `sam deploy`."
2. **Lambda → `brume-api`:** "One Python Lambda serves the page and the API behind API Gateway." Open the Monitor tab and show the invocations from your clicks.
3. **DynamoDB → table → Explore items:** show a cached forecast row with its TTL. "Forecasts are cached per city and profile, and old ones expire on their own."
4. **EventBridge Scheduler → `brume-morning-brief`:** "Every day at 6 AM IST it runs a second Lambda."
5. **SNS → topic → Subscriptions:** show the filter policy on city and profile. "One topic, and each person gets only their city and profile." Show the email brief arriving in your inbox. Run `aws lambda invoke --function-name brume-daily-alert ...` from the README to trigger one live.

## 2:45 – 3:00 · Close

> "Brume: winter air, hour by hour. Serverless on AWS Lambda, API Gateway, DynamoDB, EventBridge and SNS. Built during Winter Hacks."

## Checklist before uploading

- [ ] Under 3:00
- [ ] Uploaded to YouTube as public or unlisted, and opens in a signed-out browser
- [ ] AWS Console is clearly visible (not only mentioned)
- [ ] The repo is public, and the writeup lists the AI tools used
