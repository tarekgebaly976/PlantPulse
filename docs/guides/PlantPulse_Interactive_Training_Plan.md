# PlantPulse – hands-on training plan (on the phone)

Decks: `PlantPulse_Interactive_Training.pptx` (English) and `PlantPulse_Interactive_Training_AR.pptx` (Arabic): 32 slides each,
the same parts and steps, with trainer notes. Both are built by one script:
`python docs/guides/source/build_interactive_training_deck.py docs/guides/PlantPulse_Interactive_Training.pptx en`
`python docs/guides/source/build_interactive_training_deck.py docs/guides/PlantPulse_Interactive_Training_AR.pptx ar`

## The idea
Every trainee holds a phone and does every step in the public demo (https://demo.plantpulse-cmms.com), in a real role:
technician, supervisor, planner, engineer, manager… QR codes of demo equipment are on the slides; trainees read them
inside the app (Scan QR page).

## Audience and length
- Maintenance and production teams of a plant, 10 to 25 trainees.
- About 3 hours; app terms as they appear on the screen.

## Parts
| Part | Contents | Time |
|---|---|---|
| 1. Setup | Install the app from Google Play, request demo access, company code demo, sign in with the role, a quick look around | 20 min |
| 2. Request to closure | Breakdown on grinding mill L2-MILL: request, accept, approval, planning and assignment, permit and LOTO, issue spare parts, carry out (checklist, labor, parts), finish with failure codes, review and close | 50 min |
| 3. Root cause analysis | On the same breakdown: request from the work order, manager's decision and team, investigation (5W1H, evidence, fishbone, 5 Whys, root causes), action plan with an action turned into a work order, approval, effectiveness check, closure | 35 min |
| Break | | 15 min |
| 4. Plant tour | Five QR stations: vibration, temperature and current readings, lubrication, meters, PM plans | 35 min |
| 5. Planning, stores, KPIs | Three groups: weekly schedule, spare parts, KPIs | 20 min |
| 6. Wrap-up | Quick review and questions | 10 min |

## Roles and accounts (one password, from the demo e-mail – never on a slide)
| Role | Account | Job in the training |
|---|---|---|
| Production user | production@demo.example.com | Reports the breakdown |
| Mechanical technician | tech1@ / tech2@demo.example.com | Carries out the work, readings, lubrication |
| Electrical technician | tech3@demo.example.com | Motor readings |
| Mechanical supervisor | mech.sup@demo.example.com | Accepts the request, permit, review and closure |
| Electrical supervisor | elec.sup@demo.example.com | Electrical work |
| Maintenance planner | planner@demo.example.com | Planning, reservation, assignment, weekly schedule |
| Engineer | engineer@demo.example.com | Requests the root cause analysis |
| Reliability engineer | reliability@demo.example.com | Leads the RCA team |
| Maintenance manager | manager@demo.example.com | Approval, RCA decision, KPIs |
| Storekeeper | store@demo.example.com | Issues spare parts |
| Plant director (view only) | viewer@demo.example.com | Follows KPIs |

## Tour stations
| Station | Equipment | Code | What we record |
|---|---|---|---|
| Scenario | Grinding Mill | L2-MILL | Request, breakdown and RCA |
| 1 | Mixer Drive Bearing (Drive End) | L1-MIX-M1-DRV-BRG-DE | VIB-MIX-DE, TMP-MIX-DE, lubrication |
| 2 | Aeration Blower 1 | WWT-BLW1 | VIB-AER1, lubrication, PM |
| 3 | Air Compressor 1 | UTIL-AIR-C1 | TMP-C1-OUT, PM |
| 4 | Mixer Gearbox | L1-MIX-M1-DRV-GBX | Running-hours meter, PM |
| 5 | Crusher Main Motor 400 kW | L2-CRS-MTR | CUR-CRS-MTR, lubrication |

## Before the training (trainer)
1. The demo runs the stable QR version (6141ea7 or later) and has been reloaded at least once since.
2. Sign in to the demo as a technician and scan the mill's code from the slide: it opens L2-MILL.
3. Send the "Try the demo" form beforehand to get the password.
4. Give the roles by the trainees' real jobs.

## Points to watch
- Equipment QR codes are read inside the app only; the Google Play and website codes are read with the normal phone camera.
- The "Try the demo" form accepts 5 requests per hour from the same network: one or two trainees send it.
- Many wrong sign-ins from the same network (about 20 in 15 minutes) block sign-in from it for a while. Type the password carefully, or use mobile data.
- The demo is public and shared, and goes back to its sample data every night at 03:00 Riyadh time: what is recorded in the training stays until then.
- The RCA effectiveness check lasts weeks in real life; in the training it is explained, not waited for.
