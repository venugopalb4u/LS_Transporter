"""The wording of each WhatsApp message. The same text must be approved in Meta as a template
named lsport_<event>, in each language (docs/WHATSAPP.md). A value may not start or end a message."""

TEMPLATES = {
    # to the owner: name, vehicle, date, time, pickup place
    "request": {
        "en": "Namaste {1}. There is a new booking request for your {2} on {3} ({4}). Place: {5}. Please open LS Port to accept or reject it.",
        "te": "నమస్తే {1}. మీ {2} కు {3} ({4}) న కొత్త బుకింగ్ అభ్యర్థన వచ్చింది. స్థలం: {5}. ఒప్పుకోవడానికి లేదా వద్దనడానికి LS Port తెరవండి.",
        "hi": "नमस्ते {1}। आपके {2} के लिए {3} ({4}) की नई बुकिंग आई है। जगह: {5}। मंज़ूर या मना करने के लिए LS Port खोलें।",
    },
    # to a caller whose booking the office entered: name, vehicle, date, time, pickup place
    "booked": {
        "en": "Namaste {1}. We have sent your booking request for {2} on {3} ({4}), place: {5}. We will tell you when the owner accepts it.",
        "te": "నమస్తే {1}. {2} కోసం {3} ({4}) న మీ బుకింగ్ అభ్యర్థన పంపాము. స్థలం: {5}. యజమాని ఒప్పుకోగానే మీకు తెలియజేస్తాము.",
        "hi": "नमस्ते {1}। {2} के लिए {3} ({4}) का आपका बुकिंग अनुरोध भेज दिया है। जगह: {5}। मालिक के मंज़ूर करते ही हम बताएँगे।",
    },
    # to the customer: name, vehicle, date, time, owner, owner mobile, start code
    "accepted": {
        "en": "Namaste {1}. Your booking for {2} on {3} ({4}) is accepted. Owner: {5}, phone {6}. Start code: {7}. Tell the code only when the vehicle arrives.",
        "te": "నమస్తే {1}. {3} ({4}) న {2} కోసం మీ బుకింగ్ ఒప్పుకున్నారు. యజమాని: {5}, ఫోన్ {6}. స్టార్ట్ కోడ్: {7}. వాహనం వచ్చిన తర్వాతే కోడ్ చెప్పండి.",
        "hi": "नमस्ते {1}। {3} ({4}) को {2} की आपकी बुकिंग मंज़ूर हो गई है। मालिक: {5}, फ़ोन {6}। स्टार्ट कोड: {7}। वाहन आने पर ही कोड बताएँ।",
    },
    # to the customer: name, vehicle, date, time
    "rejected": {
        "en": "Namaste {1}. Your booking for {2} on {3} ({4}) could not be accepted. Please choose another vehicle in LS Port or call the office.",
        "te": "నమస్తే {1}. {3} ({4}) న {2} కోసం మీ బుకింగ్ ఒప్పుకోలేదు. LS Port లో వేరే వాహనం ఎంచుకోండి లేదా ఆఫీస్‌కు కాల్ చేయండి.",
        "hi": "नमस्ते {1}। {3} ({4}) को {2} की आपकी बुकिंग मंज़ूर नहीं हुई। LS Port में दूसरा वाहन चुनें या ऑफ़िस को फ़ोन करें।",
    },
    # to the other side: name, vehicle, date, time
    "cancelled": {
        "en": "Namaste {1}. The booking for {2} on {3} ({4}) has been cancelled. Please open LS Port for details.",
        "te": "నమస్తే {1}. {3} ({4}) న {2} బుకింగ్ రద్దయింది. వివరాలకు LS Port తెరవండి.",
        "hi": "नमस्ते {1}। {3} ({4}) की {2} की बुकिंग रद्द हो गई है। जानकारी के लिए LS Port खोलें।",
    },
    # to the customer: name, vehicle, date, amount in rupees
    "completed": {
        "en": "Namaste {1}. The work of your {2} booking on {3} is completed. Amount: Rs {4}. Please pay the owner by cash or UPI. Thank you.",
        "te": "నమస్తే {1}. {3} న మీ {2} బుకింగ్ పని పూర్తయింది. మొత్తం: రూ. {4}. యజమానికి నగదు లేదా UPI ద్వారా చెల్లించండి. ధన్యవాదాలు.",
        "hi": "नमस्ते {1}। {3} की आपकी {2} बुकिंग का काम पूरा हो गया है। रकम: रु. {4}। मालिक को नकद या UPI से भुगतान करें। धन्यवाद।",
    },
}

SLOT_NAMES = {
    "en": {"morning": "morning", "afternoon": "afternoon", "evening": "evening", "full": "full day"},
    "te": {"morning": "ఉదయం", "afternoon": "మధ్యాహ్నం", "evening": "సాయంత్రం", "full": "రోజంతా"},
    "hi": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम", "full": "पूरा दिन"},
}
