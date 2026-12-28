# WhatsApp alerts

LS Port sends booking messages with Meta's WhatsApp Cloud API, to people who agreed to get them.

| When | Who gets it | Template |
|---|---|---|
| A booking is requested | Owner | `lsport_request` |
| The office books for a caller | Caller | `lsport_booked` |
| The owner accepts or rejects | Customer | `lsport_accepted`, `lsport_rejected` |
| A booking is cancelled | Everyone except the person who cancelled | `lsport_cancelled` |
| The work is completed | Customer | `lsport_completed` |

## Before it is set up

Every message is listed in **Office > Messages** with the text in the person's language. **Open WhatsApp** opens it in your own WhatsApp, ready to send; then press **Mark as done**. This is free. A message that fails to send appears in the same list.

## Automatic sending (once)

1. Create a Meta business account and an app with the WhatsApp product at developers.facebook.com.
2. Add a phone number for LS Port. A number already used in the ordinary WhatsApp app cannot be added as it is, so a separate number is simplest.
3. Create a permanent access token (a system user with `whatsapp_business_messaging`).
4. In WhatsApp Manager, create the six templates below, category **Utility**, each in English (`en`), Telugu (`te`) and Hindi (`hi`). Copy the text exactly: the blanks are written with two braces, as shown.
5. Put the values in `backend/.env` and restart the API:

```
WHATSAPP_TOKEN=...
WHATSAPP_PHONE_ID=...
```

Meta charges for template messages and must approve each template. Check current prices and rules before launch. If Meta refuses `lsport_accepted` because of the start code, tell Claude; the code would then be removed from that message.

"Sent" means Meta accepted the message, not that it reached the phone. Delivery reports need a webhook, which is not built.

## Template texts

### lsport_request

Blanks in order: owner name, vehicle, date, time, place.

`en`

```
Namaste {{1}}. There is a new booking request for your {{2}} on {{3}} ({{4}}). Place: {{5}}. Please open LS Port to accept or reject it.
```

`te`

```
నమస్తే {{1}}. మీ {{2}} కు {{3}} ({{4}}) న కొత్త బుకింగ్ అభ్యర్థన వచ్చింది. స్థలం: {{5}}. ఒప్పుకోవడానికి లేదా వద్దనడానికి LS Port తెరవండి.
```

`hi`

```
नमस्ते {{1}}। आपके {{2}} के लिए {{3}} ({{4}}) की नई बुकिंग आई है। जगह: {{5}}। मंज़ूर या मना करने के लिए LS Port खोलें।
```

### lsport_booked

Blanks in order: name, vehicle, date, time, place.

`en`

```
Namaste {{1}}. We have sent your booking request for {{2}} on {{3}} ({{4}}), place: {{5}}. We will tell you when the owner accepts it.
```

`te`

```
నమస్తే {{1}}. {{2}} కోసం {{3}} ({{4}}) న మీ బుకింగ్ అభ్యర్థన పంపాము. స్థలం: {{5}}. యజమాని ఒప్పుకోగానే మీకు తెలియజేస్తాము.
```

`hi`

```
नमस्ते {{1}}। {{2}} के लिए {{3}} ({{4}}) का आपका बुकिंग अनुरोध भेज दिया है। जगह: {{5}}। मालिक के मंज़ूर करते ही हम बताएँगे।
```

### lsport_accepted

Blanks in order: name, vehicle, date, time, owner name, owner phone, start code.

`en`

```
Namaste {{1}}. Your booking for {{2}} on {{3}} ({{4}}) is accepted. Owner: {{5}}, phone {{6}}. Start code: {{7}}. Tell the code only when the vehicle arrives.
```

`te`

```
నమస్తే {{1}}. {{3}} ({{4}}) న {{2}} కోసం మీ బుకింగ్ ఒప్పుకున్నారు. యజమాని: {{5}}, ఫోన్ {{6}}. స్టార్ట్ కోడ్: {{7}}. వాహనం వచ్చిన తర్వాతే కోడ్ చెప్పండి.
```

`hi`

```
नमस्ते {{1}}। {{3}} ({{4}}) को {{2}} की आपकी बुकिंग मंज़ूर हो गई है। मालिक: {{5}}, फ़ोन {{6}}। स्टार्ट कोड: {{7}}। वाहन आने पर ही कोड बताएँ।
```

### lsport_rejected

Blanks in order: name, vehicle, date, time.

`en`

```
Namaste {{1}}. Your booking for {{2}} on {{3}} ({{4}}) could not be accepted. Please choose another vehicle in LS Port or call the office.
```

`te`

```
నమస్తే {{1}}. {{3}} ({{4}}) న {{2}} కోసం మీ బుకింగ్ ఒప్పుకోలేదు. LS Port లో వేరే వాహనం ఎంచుకోండి లేదా ఆఫీస్‌కు కాల్ చేయండి.
```

`hi`

```
नमस्ते {{1}}। {{3}} ({{4}}) को {{2}} की आपकी बुकिंग मंज़ूर नहीं हुई। LS Port में दूसरा वाहन चुनें या ऑफ़िस को फ़ोन करें।
```

### lsport_cancelled

Blanks in order: name, vehicle, date, time.

`en`

```
Namaste {{1}}. The booking for {{2}} on {{3}} ({{4}}) has been cancelled. Please open LS Port for details.
```

`te`

```
నమస్తే {{1}}. {{3}} ({{4}}) న {{2}} బుకింగ్ రద్దయింది. వివరాలకు LS Port తెరవండి.
```

`hi`

```
नमस्ते {{1}}। {{3}} ({{4}}) की {{2}} की बुकिंग रद्द हो गई है। जानकारी के लिए LS Port खोलें।
```

### lsport_completed

Blanks in order: name, vehicle, date, amount.

`en`

```
Namaste {{1}}. The work of your {{2}} booking on {{3}} is completed. Amount: Rs {{4}}. Please pay the owner by cash or UPI. Thank you.
```

`te`

```
నమస్తే {{1}}. {{3}} న మీ {{2}} బుకింగ్ పని పూర్తయింది. మొత్తం: రూ. {{4}}. యజమానికి నగదు లేదా UPI ద్వారా చెల్లించండి. ధన్యవాదాలు.
```

`hi`

```
नमस्ते {{1}}। {{3}} की आपकी {{2}} बुकिंग का काम पूरा हो गया है। रकम: रु. {{4}}। मालिक को नकद या UPI से भुगतान करें। धन्यवाद।
```
