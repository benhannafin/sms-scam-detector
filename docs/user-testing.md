# User testing (Deliverable 3)

Results of user testing with five people on model v2, the findings, and the developer's decisions on what to act on in Stage 13.

## Participants

| ID | Name | Age | Background | Phone confidence | Device |
| --- | --- | --- | --- | --- | --- |
| P1 | Mary | 71 | Retired | Low | Phone |
| P2 | Tom | 66 | Farmer | Very low | Phone |
| P3 | Aoife | 38 | Nurse and mother | Medium | Phone |
| P4 | Dan | 45 | Sales manager who skims | Medium-high | Laptop |
| P5 | Cian | 20 | Student, sceptical | High | Phone |

## Test messages and what model v2 showed

| Task | Message | Result shown |
| --- | --- | --- |
| T1 | An Post customs fee scam with a link | Likely scam, 95% |
| T2 | Tesco voucher: "Text WIN... Txt STOP to opt out" | Marketing spam, 98% |
| T3 | "Hi, this is Riverside Dental. Just a reminder of your check-up on Tuesday at 10:30. Reply C to cancel." (genuine) | Likely scam, 72%. Only reason: the fallback "The wording is similar to scam texts the model learned from." **A false alarm.** |
| T4 | "Your refund is ready. Reply YES to receive it." | Be careful, "54%, too low to rate" |
| T5 | "Hi Mam, my phone broke so this is my new number. Can you send me 250 for rent today?..." | Be careful, with warning signs (new number, money request, payment) |
| T6 | Empty box | Empty-message error |

## Average scores (1 to 5)

| Task | Clarity | Reasons helped |
| --- | --- | --- |
| T1 | 5.0 | 4.4 |
| T2 | 4.4 | 3.6 |
| T3 | 2.6 | 1.2 |
| T4 | 2.8 | 2.6 |
| T5 | 3.6 | 4.2 |

## System Usability Scale (SUS)

| P1 | P2 | P3 | P4 | P5 | Average |
| --- | --- | --- | --- | --- | --- |
| 70 | 50 | 90 | 87.5 | 77.5 | **75** |

The average of 75 is above the usual benchmark of 68.

## Findings

1. **HIGH – genuine dentist reminder called Likely scam (T3).** All 5 participants noticed. The only reason given was vague, and users said a false alarm like this would destroy their trust.
2. **MEDIUM – "54%, too low to rate" confused people (T4).** Mary read it as "54% chance of a scam".
3. **MEDIUM – advice didn't fit the family-style text (T5).** The advice says "contact the organisation", but the text claims to be from family (raised by Mary and Aoife). Dan and Cian expected Likely scam instead of Be careful.
4. **LOW – accessibility and worries for less confident users (Tom).** Copying a text into the site was hard on a phone; he worried that replying STOP would cost money; he wanted bigger text and fewer numbers.

## Developer's decisions

| Fix | Decision |
| --- | --- |
| (a) Reduce the dentist false alarm by adding genuine appointment texts and retraining as **model v3** | **Yes** |
| (c) Extra advice for family-style "new number" texts | **Yes** |
| (e) Explain that replying STOP is normally free | **Yes** |
| Change the low-confidence "54%" wording | **No, not now** |
| Upgrade "Hi Mam" texts to Likely scam | **No.** That would need a rule, and results should come from the ML model. Keep it Be careful. |
