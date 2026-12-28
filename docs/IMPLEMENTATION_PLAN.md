# LS_PORT: idea, analysis and plan

Village vehicle booking in Telugu, Hindi and English: people book bikes, autos and 7 seaters for travel, trolleys for vegetables, paddy and cotton, and tractors, harvesters and JCBs for farm work. The app keeps the contacts, addresses and availability, shows where the vehicle is, and earns a service charge.

## 1. Assessment

**The strong part is farm equipment and goods transport.** These are planned in advance, high in value, hard to find at peak season and usually arranged by phone calls and word of mouth. A calendar of who is free is worth paying for.

**The weak part is short rides.** In a village the auto driver is already known, fares are small and waiting for an app is slower than walking to the stand. Uber, Ola and Rapido style "nearest driver in two minutes" needs many drivers online, which one village will not have.

**Suggestion:** lead with trolley, tractor, harvester and JCB. Keep rides, and grow them as scheduled and shared trips (village to town at fixed times).

## 2. The biggest risks

| Risk | Why it matters | What to do |
|---|---|---|
| **Service charge is not collected** | The farmer pays the owner in cash, so the app never holds the money | Keep an account per owner: each completed job adds a charge, the owner pays by UPI, and new jobs stop above a limit (built, limit ₹1000) |
| **People bypass the app** | After one job they have each other's number | Keep the charge small; give owners what a phone call cannot: a calendar, steady jobs, dues records, season reminders. Consider a flat fee per vehicle per month or season instead |
| **Owner does not see the request** | A website cannot reliably ring a phone | Add WhatsApp or SMS alerts before launch; the Android app adds push notifications |
| **No smartphone** | Many elders and some owners | Office books on their behalf by phone; a village helper |
| **Harvest rush** | Everyone wants the harvester the same week | Waiting list, and group neighbouring fields so the machine moves less |
| **Disputes over hours or acres** | The owner enters the final figure | Customer confirms it; photo of the hour meter at start and end |

## 3. Improvements

### Booking
1. Two styles: **ride now or today** (bike, auto) and **schedule ahead** (trolley and farm machines).
   Travel and transport are priced per km with a minimum fare (built); farm machines by hour or acre.
2. **Shared rides on fixed routes** with seat booking, for example village to Patancheru at 7 AM.
3. **Book by phone:** the office enters the booking for a caller.
4. **Group booking:** farmers or an FPO book a harvester or big trolley together.
5. **Load details** for transport: crop, number of bags, destination mill or market.
6. **Repeat booking** and a reminder before sowing and harvest, from last season's record.
7. **Voice and picture first** screens for users who read little.

### Trust and safety
8. Start code, so work starts only with the right person (built).
9. Documents with expiry reminders: RC, insurance, permit, fitness, pollution certificate, driving licence.
10. Ratings both ways, and a cancellation rule.
11. SOS button and "share my trip" for rides.

### Money
12. Rate card per vehicle shown before booking (built), plus loading charges, diesel included or not, and night rates.
13. Advance for harvester and JCB to cut no-shows.
14. Direct UPI to the owner with their QR. Do not hold customers' money yourself; that needs a licensed payment partner.

## 4. Check before launch

Ask a transport consultant or the RTA, and a chartered accountant. These rules differ by state and change.

- **Passengers in trolleys and goods vehicles** is not allowed. The app offers no ride booking on them; keep it that way.
- **Bike taxi and ride booking:** whether private bikes may carry paying passengers in Telangana, what permits autos need, and whether a booking platform needs an aggregator licence.
- **Tractors and trolleys** registered for farm use may not be allowed commercial haulage.
- **GST** on your service charge, and written terms with owners (who is responsible for accidents and damage).
- **Privacy:** location and phone numbers are personal data (DPDP Act): privacy policy, consent and account deletion.
- **Name:** check that "LS Port" is free to use.

## 5. Technology

| Part | Choice |
|---|---|
| Frontend | React, Vite, TypeScript, phone-first, light and dark |
| Backend | FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL, database `LS_PORT`, schema `lsport` |
| Map | Leaflet with OpenStreetMap. Its free tile server is for light use; choose a tile provider before growth |
| Phone app | Android with Capacitor later, needed for location in the background |
| Ports | Web 5210, API 8400 |
| Hosting | As LS Mart: Azure Static Web Apps, Azure Container Apps, Neon |

## 6. Phases

| Phase | Build | State |
|---|---|---|
| 1. Core | Sign-in, villages, vehicle and owner register with approval, availability, booking, fares by road distance with From and To on a map, start code, location, service charge and dues, office screens, three languages | **Built** |
| 2. Ready for a pilot | WhatsApp alerts and phone booking by the office (**built**); office accepts and completes for an owner without a smartphone (**built**), office registers such owners and their vehicles (**built**), office changes their rates and closed dates (**built**), customer confirms hours and acres, old requests expire, documents upload, hosting with HTTPS | Next |
| 3. Android app | Capacitor app, push notifications, background location, Play Store | Later |
| 4. Season features | Waiting list, group booking, field routing, advance payment, reminders | Later |
| 5. Rides | Fixed routes, shared seats on a timetable, SOS | Later |

## 7. Pilot

1. Start in **Indresham** and nearby villages, with farm machines and trolleys.
2. Sign up 15 to 25 owners in person before inviting farmers. An empty search loses a farmer for good.
3. Charge nothing for the first season, while recording what the charge would have been.
4. Track: requests accepted, time to accept, jobs completed, repeat customers, charges collected.

## 8. Decisions for you

| Question | Assumed for now |
|---|---|
| Service charge | 5% of the job, editable per vehicle type in Office > Setup |
| Percentage or monthly fee? | Percentage |
| Who pays the charge? | The vehicle owner |
| Who approves vehicles? | You, after seeing the documents |
| First village | Indresham, as for LS Mart |
