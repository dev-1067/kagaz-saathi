# Kagaz Saathi: abstract

**Got a strange message? Ask Kagzi first.**

Cyber fraud cost Indians thousands of crore in 2025, and many scams succeed because the person has nobody to ask in the moment. Kagaz Saathi is a web app that checks any SMS, WhatsApp message, bill or notice and answers in plain English, Hindi or Marathi, with read aloud. A small trained classifier (16 message types) works with transparent safety rules to give one of three verdicts: very likely a scam, be careful, or looks genuine. A **Scam X-ray** highlights the exact words behind each reason. One tap alerts a family member; if money has already gone, the app gives the first-hour steps led by the 1930 helpline and drafts the complaint; and a practice drill teaches families to spot scams before they arrive.

It runs serverless on AWS: Lambda with a Function URL, DynamoDB, CloudWatch and one SAM template. On 100 messages frozen before the last round of work, the checker was 97% correct (previous version 83%), with 49 of 50 scams flagged and no real message called a scam. These messages were written by the team, so real-world accuracy will be lower.

**Team HackBots · Devaansh Sharma, TCET Mumbai**
