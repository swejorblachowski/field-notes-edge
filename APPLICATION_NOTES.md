# PennApps demo notes

Treat these as portfolio prototypes, not as work built at the hackathon. Before submitting to the event itself, check the current edition’s rules on prior work. The prototypes were scaffolded with AI assistance; describe what you actually test, change, or contribute rather than claiming independent authorship.

## Pick a lead project

Lead with Curb Watch if you can run it on a staged clip and hand-check the counts. It has the stronger before-and-after demo: a convincing close pass, a one-frame detector glitch that does not get counted, and a file containing only grid counts. Lead with Call Check instead if you can show the live microphone version handling both a staged warning and a boring normal call.

## Demo flow

- **First 15 seconds:** Give one specific reason you care about the problem. Use a real observation of your own, not a made-up incident.
- **Next 25 seconds:** Run the positive example and a negative example. For Curb Watch, use close pass and tracker glitch. For Call Check, use gift-card demand and ordinary callback.
- **Next 15 seconds:** Show exactly what is retained. Show the Curb Watch JSON or the Call Check terminal warning without the transcript.
- **Last 20 seconds:** Show one quantum experiment only. Explain the expected result, and say it is a simulation rather than part of the detector.

## Make it yours before you submit

1. Change one threshold or add one phrase rule, then explain what got better and what got worse.
2. Invent five positive and five negative examples before running them. Record expected versus observed outcomes, including failures. For the street prototype, use staged situations with consenting participants and no dangerous driving.
3. Add one before/after screenshot or a short clip from your own test. Note what data the app saves versus what you intentionally filmed for the demo.
4. In the application, name one test you ran, one thing you changed, and one limitation you want to fix. Leave the repository private unless you deliberately make it accessible to reviewers.

## Laptop-only Call Check demo

See the [60-second video script](CALL_CHECK_DEMO_SCRIPT.md) and the [Call Check one-pager](ONE_PAGER.md) for the demo flow and labeled benchmark results.

The [FBI's 2025 IC3 report](https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf) lists about $7.7 billion in reported losses for complainants age 60 and older. That's broader than phone scams; do not present it as phone-scam losses or as a result of this project.

For a short demo, show the built-in input name, disconnect the network, and read a gift-card request into the laptop mic. Show the warning reason, then read an ordinary callback. If you include the optional post-quantum exercise, call it an in-memory round trip for a fictional alert, not a family messaging service. Compare the two reported speech model sizes, but don't use the synthetic speech benchmark as evidence about accents or real calls.

For a follow-up, ask a consenting volunteer whether the warning would have changed what they did. Run both scam examples and legitimate lookalikes such as a bank callback, pharmacy refill, and delivery notice. Keep expected versus observed outcomes and time-to-warning, not call audio or transcripts. An embedding baseline, six-qubit classifier, and real-device comparison are future experiments, not application claims.
