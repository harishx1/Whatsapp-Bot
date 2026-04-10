#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════╗
║        Goodwill India – WhatsApp Bot                     ║
║        Meta WhatsApp Cloud API  |  Flask Webhook         ║
╚══════════════════════════════════════════════════════════╝

SETUP
─────
1.  pip install flask requests

2.  Set environment variables (never hard-code tokens):
        export WHATSAPP_TOKEN="<your_permanent_or_temporary_access_token>"
        export PHONE_NUMBER_ID="<your_phone_number_id>"
        export VERIFY_TOKEN="<any_secret_string_you_choose>"

3.  Expose this server publicly (ngrok for testing, or a VPS):
        ngrok http 5000

4.  In Meta Developer Console → WhatsApp → Configuration:
        Webhook URL     :  https://<your-domain>/webhook
        Verify Token    :  <same value as VERIFY_TOKEN above>
        Subscribe to    :  messages

5.  Run:
        python goodwill_bot.py

FLOW OVERVIEW
─────────────
Any unknown message
    └─ INTRO (bilingual welcome + language buttons)
         ├─ MARATHI → Marathi menu (list)
         │    ├─ COLL   → item-size buttons
         │    │    ├─ SMALL  → drop-point buttons
         │    │    │    ├─ BOXES   → 20 box locations (text)
         │    │    │    ├─ CAMPS   → 5 camp locations  (text)
         │    │    │    └─ CENTERS → 6 center locations (text)
         │    │    └─ BIG    → home-pickup contact info (text)
         │    ├─ KANYA  → marriage-aid scheme info (text)
         │    ├─ MEAL   → meal programs info (text)
         │    ├─ WOMEN  → women-empowerment info (text)
         │    ├─ DONATE → bank details (text)
         │    └─ INFO   → YouTube + Drive links (text)
         └─ ENGLISH → English menu (list)
              ├─ ECOLL   → item-size buttons
              │    ├─ ESMALL  → drop-point buttons
              │    │    ├─ EBOXES   → 20 box locations (text)
              │    │    ├─ ECAMPS   → 5 camp locations  (text)
              │    │    └─ ECENTERS → 7 center locations (text)
              │    └─ EBIG    → home-pickup contact info (text)
              ├─ EKANYA  → marriage-aid scheme info (text)
              ├─ EMEAL   → meal programs info (text)
              ├─ EWOMEN  → women-empowerment info (text)
              ├─ EDONATE → bank details (text)
              └─ INFO    → YouTube + Drive links (text)
"""

import os
import logging
import requests
from flask import Flask, request, jsonify

# ── App & logging ─────────────────────────────────────────────────────────────
app = Flask(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Credentials (loaded from environment) ─────────────────────────────────────
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "goodwill_bot")
API_URL = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"


# ══════════════════════════════════════════════════════════════════════════════
#  MESSAGE CONTENT
# ══════════════════════════════════════════════════════════════════════════════

MSG: dict[str, str] = {

    # ── Welcome (bilingual) ───────────────────────────────────────────────────
    "INTRO": (
        "नमस्कार 🙏 *गुडविल इंडिया* मध्ये आपले स्वागत आहे!\n\n"
        "जर आपणास आपले वापरलेले / नको असलेले परंतु चांगल्या स्थितीतील वस्तू "
        "गुडविल इंडियाला दान करायचे असल्यास संपर्क साधा.\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Hello 👋 Welcome to *Goodwill India*!\n\n"
        "If you want to donate your used / unwanted but good-condition items "
        "to Goodwill India, please get in touch.\n\n"
        "कृपया आपली भाषा निवडा / Please select your language 👇"
    ),

    # ── Marathi main menu ─────────────────────────────────────────────────────
    "MARATHI": (
        "नमस्कार 🙏 *गुडविल इंडिया* ही संस्था गेली *11 वर्षे* सामाजिक "
        "कार्यात कार्यरत आहे.\n\n"
        "आमच्या सामाजिक उपक्रमांची यादी:\n\n"
        "1️⃣  *संकलन* – वापरलेल्या वस्तूंचे संकलन व वितरण\n"
        "2️⃣  *कन्यारत्न* – विवाह मदत योजना\n"
        "3️⃣  *भोजन* – गरिबांना जेवण\n"
        "4️⃣  *महिला* – स्त्री सक्षमीकरण\n"
        "5️⃣  *देणगी* – आर्थिक सहाय्य\n"
        "6️⃣  *माहिती* – सर्व उपक्रमांबद्दल\n\n"
        "कृपया खालीलपैकी एक उपक्रम निवडा 👇"
    ),

    # ── English main menu ─────────────────────────────────────────────────────
    "ENGLISH": (
        "Hello 👋 *Goodwill India* is an NGO working in social service "
        "for the last *11 years*.\n\n"
        "Our social activities:\n\n"
        "1️⃣  *Collection* – Collecting & distributing donated items\n"
        "2️⃣  *Kanyaratna* – Marriage assistance scheme\n"
        "3️⃣  *Meal* – Food for the needy\n"
        "4️⃣  *Women* – Women empowerment\n"
        "5️⃣  *Donate* – Financial support\n"
        "6️⃣  *Info* – About all Goodwill activities\n\n"
        "Please select one activity 👇"
    ),

    # ── Collection – Marathi ──────────────────────────────────────────────────
    "COLL": (
        "गुडविल इंडिया गेली *11 वर्षे* नको असलेले कपडे, खेळणी, बूट-चप्पल, "
        "ई-वेस्ट इ. वस्तूंचे संकलन करून ती गरजू, मुलांचे आश्रम, "
        "वृद्धाश्रम, आपत्तीग्रस्त, आदिवासी इ. ठिकाणी देत असते.\n\n"
        "📊 आतापर्यंत *40 लाख+* कपडे वाटण्यात आली.\n"
        "🏆 *गिनीज बुक ऑफ वर्ल्ड रेकॉर्ड* – "
        "एकाचवेळी 2,93,623 कपडे संकलनाची विक्रम नोंद!\n\n"
        "आपण कोणत्या प्रकारच्या वस्तू दान करू इच्छिता? 👇"
    ),

    "ECOLL": (
        "Goodwill India has been operating for *11 years*, collecting and "
        "distributing unwanted clothes, toys, shoes, e-waste etc. to the needy, "
        "children's ashrams, old age homes, disaster victims, and tribals.\n\n"
        "📊 *40 lakh+* clothes distributed so far.\n"
        "🏆 *Guinness World Record* – 2,93,623 clothes collected at one time!\n\n"
        "What type of items would you like to donate? 👇"
    ),

    # ── Small donations – Marathi ─────────────────────────────────────────────
    "SMALL": (
        "गुडविल इंडियाने पुणे व पिंपरी चिंचवड येथे संकलन सोयी उभारल्या आहेत:\n\n"
        "📦 *20 कलेक्शन बॉक्सेस*\n"
        "⛺ *5 कलेक्शन कॅम्प्स*\n"
        "🏠 *6 सेंटर्स*\n\n"
        "जवळील ठिकाणी जाऊन दान करता येणाऱ्या वस्तू:\n"
        "• कपडे, खेळणी, पादत्राणे\n"
        "• प्लास्टिक / ई-वेस्ट\n"
        "• धान्य, लहान घरगुती वस्तू\n\n"
        "आपल्याजवळील संकलन ठिकाण निवडा 👇"
    ),

    "ESMALL": (
        "Goodwill India has set up collection points across Pune & Pimpri Chinchwad:\n\n"
        "📦 *20 Collection Boxes*\n"
        "⛺ *5 Collection Camps*\n"
        "🏠 *6 Centers*\n\n"
        "Items you can drop off at the nearest location:\n"
        "• Clothes, toys, footwear\n"
        "• Plastic / e-waste\n"
        "• Grains, small household items\n\n"
        "Select your nearest collection point 👇"
    ),

    # ── Collection Boxes – Marathi ────────────────────────────────────────────
    "BOXES": (
        "📦 *कलेक्शन बॉक्सेस – ठिकाण* (पुणे व पिंपरी-चिंचवड)\n\n"
        "*1. मोरे पेट्रोलियम, शिवणे*\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "*2. शिंदे पेट्रोलियम, चांदणी चौक*\n"
        "https://maps.app.goo.gl/oG6Z8jhqti4whLDP6\n\n"
        "*3. लडकत ब्रदर्स पेट्रोल पंप, भवानी पेठ*\n"
        "https://maps.app.goo.gl/sQ7mVA73HEVheKKc8\n\n"
        "*4. शितल पेट्रोलियम, कोंढवा*\n"
        "https://maps.app.goo.gl/aKsjewSWo8qkHmwr7\n\n"
        "*5. ए.इ.सी. कार केअर पेट्रोल पंप, पुणे कॅम्प*\n"
        "https://maps.app.goo.gl/DgeCZ7CC4VHFM9eh9\n\n"
        "*6. पंडित पेट्रोलियम, डांगे चौक*\n"
        "https://maps.app.goo.gl/1NZMTJX1TLcyeuqL6\n\n"
        "*7. माऊली पेट्रोलियम, बाणेर*\n"
        "https://maps.app.goo.gl/xkgUK4HRR7pSiPTf8\n\n"
        "*8. कांकरिया पेट्रोलियम, नगर रोड*\n"
        "https://maps.app.goo.gl/s7TS3fLa7nATcUUz5\n\n"
        "*9. साई सयाजी पंप, पौड रोड*\n"
        "https://maps.app.goo.gl/EftZ96woLktAcVbP8\n\n"
        "*10. आम्रपाली सर्विस स्टेशन, बिबवेवाडी*\n"
        "https://maps.app.goo.gl/voQyHx5adA2Ycpha8\n\n"
        "*11. वैभव थिएटर, हडपसर*\n"
        "https://maps.app.goo.gl/1jYq76AvUBLYjWJs7\n\n"
        "*12. कमला नेहरू पार्क, प्रभात रोड*\n"
        "https://maps.app.goo.gl/vh8ByiNnoLZ1kJxe6\n\n"
        "*13. बी.यु. भंडारी सर्विस स्टेशन, डेक्कन*\n"
        "https://maps.app.goo.gl/87igC8S9FvRpBHzn8\n\n"
        "*14. चौधरी पेट्रोल पंप, वारजे*\n"
        "https://maps.app.goo.gl/HT8d5Fp4mMPpLf7\n\n"
        "*15. हिरवाई गार्डन, कॅनॉल रोड, प्रभात रोड*\n"
        "https://maps.app.goo.gl/KaHDnnEcs51ZT4oL6\n\n"
        "*16. हिरवाई गार्डन, MMCC गेट समोर*\n"
        "https://maps.app.goo.gl/hg7iR7x85iYZvH886\n\n"
        "*17. बी.एम.सी.सी. कॉलेज*\n"
        "https://maps.app.goo.gl/sYacSNKGBLcNqgAG9\n\n"
        "*18. रिलायन्स सुपरस्टोर, हिंजवडी*\n"
        "https://maps.app.goo.gl/quTxhykfSTaGHfxHA\n\n"
        "*19. ग्राहक पेठ, टिळक रोड*\n"
        "https://maps.app.goo.gl/5n3LswvaPPszfuM1A\n\n"
        "*20. साधना बँक, अमनोरा, मगरपट्टा*\n"
        "https://maps.app.goo.gl/7fA2raSk247U8R9i9\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Collection Boxes – English ────────────────────────────────────────────
    "EBOXES": (
        "📦 *Collection Boxes – Locations* (Pune & Pimpri-Chinchwad)\n\n"
        "*1. More Petroleum, Shivane*\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "*2. Shinde Petroleum, Chandni Chowk*\n"
        "https://maps.app.goo.gl/oG6Z8jhqti4whLDP6\n\n"
        "*3. Ladkat Brothers Petrol Pump, Bhawani Peth*\n"
        "https://maps.app.goo.gl/sQ7mVA73HEVheKKc8\n\n"
        "*4. Sheetal Petroleum, Kondhwa*\n"
        "https://maps.app.goo.gl/aKsjewSWo8qkHmwr7\n\n"
        "*5. AEC Car Care Petrol Pump, Pune Camp*\n"
        "https://maps.app.goo.gl/DgeCZ7CC4VHFM9eh9\n\n"
        "*6. Pandit Petroleum, Dange Chowk*\n"
        "https://maps.app.goo.gl/1NZMTJX1TLcyeuqL6\n\n"
        "*7. Mauli Petroleum, Baner*\n"
        "https://maps.app.goo.gl/xkgUK4HRR7pSiPTf8\n\n"
        "*8. Kankaria Petroleum, Nagar Road*\n"
        "https://maps.app.goo.gl/s7TS3fLa7nATcUUz5\n\n"
        "*9. Sai Sayaji Pump, Paud Road*\n"
        "https://maps.app.goo.gl/EftZ96woLktAcVbP8\n\n"
        "*10. Amrapali Service Station, Bibwewadi*\n"
        "https://maps.app.goo.gl/voQyHx5adA2Ycpha8\n\n"
        "*11. Vaibhav Theatre, Hadapsar*\n"
        "https://maps.app.goo.gl/1jYq76AvUBLYjWJs7\n\n"
        "*12. Kamala Nehru Park, Prabhat Road*\n"
        "https://maps.app.goo.gl/vh8ByiNnoLZ1kJxe6\n\n"
        "*13. B.U. Bhandari Service Station, Deccan*\n"
        "https://maps.app.goo.gl/87igC8S9FvRpBHzn8\n\n"
        "*14. Choudhury Petrol Pump, Warje*\n"
        "https://maps.app.goo.gl/HT8d5Fp4mMPpLf7\n\n"
        "*15. Hirwai Garden, Canal Road, Prabhat Road*\n"
        "https://maps.app.goo.gl/KaHDnnEcs51ZT4oL6\n\n"
        "*16. Hirwai Garden, Opposite MMCC Gate*\n"
        "https://maps.app.goo.gl/hg7iR7x85iYZvH886\n\n"
        "*17. B.M.C.C. College*\n"
        "https://maps.app.goo.gl/sYacSNKGBLcNqgAG9\n\n"
        "*18. Reliance Superstore, Hinjawadi*\n"
        "https://maps.app.goo.gl/quTxhykfSTaGHfxHA\n\n"
        "*19. Grahak Peth, Tilak Road*\n"
        "https://maps.app.goo.gl/5n3LswvaPPszfuM1A\n\n"
        "*20. Sadhana Bank, Amanora, Magarpatta*\n"
        "https://maps.app.goo.gl/7fA2raSk247U8R9i9\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Collection Camps – Marathi ────────────────────────────────────────────
    "CAMPS": (
        "⛺ *कलेक्शन कॅम्प्स – ठिकाण:*\n\n"
        "*1. कर्वे रोड*\n"
        "एस.एन.डी.टी. कॉलेज गेटवर – दर रविवारी सकाळी 11 ते सायंकाळी 5\n"
        "https://maps.app.goo.gl/EZygjSb2v7Vf6Tw5A\n\n"
        "*2. कोथरूड*\n"
        "यशवंतराव चव्हाण नाट्यगृह गेटवर – दर रविवारी 11 ते 5\n"
        "https://maps.app.goo.gl/T9V2gXjxurCToq7x5\n\n"
        "*3. सिंहगड रोड*\n"
        "विठ्ठल मंदिराच्या कमानीखाली, विठ्ठलवाडी – दर रविवारी 11 ते 5\n"
        "https://maps.app.goo.gl/6YjQhRppL1QFugRA9\n\n"
        "*4. पिंपळे सौदागर*\n"
        "रिलायन्स मॉल शेजारी, कोकणे चौक रहाटणी – दर रविवारी दुपारी 1 ते 5\n"
        "https://maps.app.goo.gl/69rBz5vddu7eEhhS7\n\n"
        "*5. शिवणे*\n"
        "मोरे पेट्रोलियम, एन.डी.ए. रोड – दररोज 11 ते 5\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Collection Camps – English ────────────────────────────────────────────
    "ECAMPS": (
        "⛺ *Collection Camps – Locations:*\n\n"
        "*1. Karve Road*\n"
        "SNDT College Gate – Every Sunday, 11am to 5pm\n"
        "https://maps.app.goo.gl/EZygjSb2v7Vf6Tw5A\n\n"
        "*2. Kothrud*\n"
        "Yashwantrao Chavan Auditorium Gate – Every Sunday, 11am to 5pm\n"
        "https://maps.app.goo.gl/T9V2gXjxurCToq7x5\n\n"
        "*3. Sinhagad Road*\n"
        "Under Vitthal Mandir arch, Vitthalwadi – Every Sunday, 11am to 5pm\n"
        "https://maps.app.goo.gl/6YjQhRppL1QFugRA9\n\n"
        "*4. Pimple Saudagar*\n"
        "Beside Reliance Mall, Konkane Chowk, Rahatani – Every Sunday, 1pm to 5pm\n"
        "https://maps.app.goo.gl/69rBz5vddu7eEhhS7\n\n"
        "*5. Shivane*\n"
        "More Petroleum, NDA Road – Daily, 11am to 5pm\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Collection Centers – Marathi ──────────────────────────────────────────
    "CENTERS": (
        "🏠 *सेंटर्स – ठिकाण:*\n\n"
        "*1. शिंदे पूल*\n"
        "दांगट इंडस्ट्रियल इस्टेट रोड, दांगट पाटील नगर\n"
        "रविवार ते शुक्रवार (11 ते 5)\n"
        "https://maps.app.goo.gl/P2ekA5JaLQNWZ3AJA\n\n"
        "*2. वारजे*\n"
        "29/4, इंद्रायणी कॉम्प्लेक्स, बोरीकर हॉस्पिटल समोर\n"
        "रविवार ते शुक्रवार (11 ते 5)\n"
        "https://maps.app.goo.gl/hvAWcEWzRME79jV39\n\n"
        "*3. कर्वे नगर*\n"
        "भुजबळ बंगला रोड, कामना वसाहत\n"
        "रविवार ते शुक्रवार (11 ते 5)\n"
        "https://maps.app.goo.gl/QCwsyr2aiTFqxCCB8\n\n"
        "*4. धायरी*\n"
        "लेन नं 24A जवळ, मणेरे यांच्या ऑफिस शेजारी\n"
        "रविवार ते शुक्रवार (11 ते 5)\n"
        "https://maps.app.goo.gl/PKk9GJz8zq7oxXrTA\n\n"
        "*5. शिवणे*\n"
        "मोरे पेट्रोलियम, एनडीए रोड – दररोज 11 ते 5\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "*6. डोणजे*\n"
        "पानशेत रोड, डोणजे फाटा\n"
        "रविवार ते शुक्रवार (11 ते 5)\n"
        "https://maps.app.goo.gl/Mze9umcNSd1zHdmt9\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Collection Centers – English ──────────────────────────────────────────
    "ECENTERS": (
        "🏠 *Centers – Locations:*\n\n"
        "*1. Shinde Pool*\n"
        "Dangat Industrial Estate Road, Dangat Patil Nagar\n"
        "Sunday to Friday (11am to 5pm)\n"
        "https://maps.app.goo.gl/P2ekA5JaLQNWZ3AJA\n\n"
        "*2. Warje*\n"
        "29/4, Indrayani Complex, Opp. Borikar Hospital\n"
        "Sunday to Friday (11am to 5pm)\n"
        "https://maps.app.goo.gl/hvAWcEWzRME79jV39\n\n"
        "*3. Karve Nagar*\n"
        "Bhujbal Bungalow Road, Kamna Colony\n"
        "Sunday to Friday (11am to 5pm)\n"
        "https://maps.app.goo.gl/QCwsyr2aiTFqxCCB8\n\n"
        "*4. Dhayari*\n"
        "Near Lane No 24A, Beside Manere's Office\n"
        "Sunday to Friday (11am to 5pm)\n"
        "https://maps.app.goo.gl/PKk9GJz8zq7oxXrTA\n\n"
        "*5. Shivane*\n"
        "More Petroleum, NDA Road – Daily (11am to 5pm)\n"
        "https://maps.app.goo.gl/nX2JsHAEFNYk9ids7\n\n"
        "*6. Donje*\n"
        "Panshet Road, Donje Phata\n"
        "Sunday to Friday (11am to 5pm)\n"
        "https://maps.app.goo.gl/Mze9umcNSd1zHdmt9\n\n"
        "*7. Pirangut*\n"
        "Temghar-Lavasa Rd, Ghotawade Phata\n"
        "Sunday to Friday (1pm to 6pm)\n"
        "https://maps.app.goo.gl/Mze9umcNSd1zHdmt9\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Large / Home-pickup donation – Marathi ────────────────────────────────
    "BIG": (
        "🚚 *मोठ्या वस्तू – घरपोच संकलन*\n\n"
        "खालील वस्तू दान करायच्या असल्यास गुडविल इंडियाला संपर्क करा "
        "– *आमची गाडी येऊन नेईल:*\n\n"
        "• जुने फर्निचर, भांडी\n"
        "• मोठे इलेक्ट्रॉनिक उपकरणे\n"
        "• 10+ बॅग भरून कपडे\n"
        "• सोसायटी / मंडळ / कंपनीच्या CSR वस्तू\n\n"
        "📲 *खालील माहिती व फोटो व्हाट्सअँप करा:*\n"
        "• आपले पूर्ण नाव\n"
        "• संपूर्ण पत्ता\n"
        "• Google Maps लोकेशन लिंक\n"
        "• दान करण्याच्या वस्तूंचे फोटो\n\n"
        "📞 *90110 13330*"
    ),

    # ── Large / Home-pickup donation – English ────────────────────────────────
    "EBIG": (
        "🚚 *Large Items – Free Home Collection*\n\n"
        "Contact Goodwill India to donate the following – "
        "*we will send our vehicle to collect:*\n\n"
        "• Old furniture, utensils\n"
        "• Large electronic devices\n"
        "• 10+ bags of clothes\n"
        "• Society / organization / company CSR donations\n\n"
        "📲 *Please WhatsApp the following details to 90110 13330:*\n"
        "• Your full name\n"
        "• Complete address\n"
        "• Google Maps location link\n"
        "• Photos of the items you are donating\n\n"
        "📞 *90110 13330*"
    ),

    # ── Kanyaratna – Marathi ──────────────────────────────────────────────────
    "KANYA": (
        "👰 *कन्यारत्न विवाह मदत योजना*\n\n"
        "समाजातील ज्या मुलींची आर्थिक परिस्थिती नाजूक आहे, जे कुटुंब "
        "मोल-मजुरी करते, ज्यांना आई किंवा वडील नाहीत – अशा अनाथ, अंध, "
        "निराधार मुलींच्या विवाहप्रसंगी *भांड्याचा संच मोफत* दिला जातो.\n\n"
        "✅ भांडी देण्यापूर्वी मुलीची संपूर्ण परिस्थिती तपासली जाते.\n"
        "🎁 आतापर्यंत *~750 मुलींना* भांड्याचा संच दिला गेला.\n"
        "🎯 लवकरच हा आकडा *1000* पार होईल!\n\n"
        "💛 *आपण मदत करू शकता:*\n"
        "एका मुलीसाठी *₹10,000* गुडविलला द्या. "
        "महत्वाचे म्हणजे *आपण स्वतः नववधुला भांडी देता.*\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Kanyaratna – English ──────────────────────────────────────────────────
    "EKANYA": (
        "👰 *Kanyaratna Marriage Assistance Scheme*\n\n"
        "Girls in society whose economic condition is weak, who earn daily wages "
        "to support their family, and who have lost a parent – orphans, blind, "
        "and destitute girls – receive a *free set of utensils* on their wedding day.\n\n"
        "✅ The girl's complete background is verified before giving the utensils.\n"
        "🎁 Around *~750 girls* have received utensil sets so far.\n"
        "🎯 Confident this number will cross *1000* very soon!\n\n"
        "💛 *You can help:*\n"
        "Donate *₹10,000 per girl* to Goodwill India. "
        "Importantly, *you personally hand over the utensils to the bride.*\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Meal – Marathi ────────────────────────────────────────────────────────
    "MEAL": (
        "🍱 *भोजन उपक्रम*\n\n"
        "━━ *मोफत जेवण* ━━\n"
        "झोपडपट्टीतील अंध, अपंग, अत्यंत गरीब ज्यांना एक वेळचे जेवण "
        "नशिबी नसते, तसेच मतिमंद मुलांना कुपोषण होऊ नये म्हणून "
        "*500 जणांना* मोफत जेवण दिले जाते.\n\n"
        "━━ *गुडविल थाळी – फक्त ₹30* ━━\n"
        "परगावाहून शिक्षणासाठी आलेले विद्यार्थी, नोकरदार, ज्येष्ठ नागरिकांना "
        "घरगुती, स्वच्छ व सकस जेवण अवघ्या *₹30* मध्ये.\n"
        "• भाकरी/चपाती, पिठलं, रस्सा, भात, कांद्याची चटणी\n"
        "• रंग किंवा बेकिंग सोडा नाही\n"
        "• दररोज *500+ लोक* लाभ घेतात\n\n"
        "━━ *शालेय मध्यान्ह आहार* ━━\n"
        "महाराष्ट्र राज्य सरकारच्या योजनेनुसार पुणे जिल्ह्यातील "
        "*4 जिल्हा परिषद शाळांमधील 1,500+ विद्यार्थ्यांना* गरम जेवण दिले जाते. "
        "आठवड्यातून एकदा गुडविलकडून गोड पदार्थही दिला जातो.\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Meal – English ────────────────────────────────────────────────────────
    "EMEAL": (
        "🍱 *Meal Programs*\n\n"
        "━━ *Free Meal* ━━\n"
        "500 free meals are provided to extremely poor people (blind, disabled "
        "in slums) who cannot afford even a single meal, and to malnourished "
        "mentally challenged children. One company provides financial support "
        "under CSR and Goodwill manages the entire operation.\n\n"
        "━━ *Goodwill Thali – Only ₹30* ━━\n"
        "Students, working class, professionals and senior citizens are provided "
        "healthy, home-style food at just *₹30*.\n"
        "• Bhakari/Chapati, Pithala, Gravy, Rice, Onion Chutney\n"
        "• No artificial colors or baking soda\n"
        "• *500+ people* benefit every day\n\n"
        "━━ *Mid Day Meal* ━━\n"
        "Under Maharashtra Government's Midday Meal Scheme, Goodwill India "
        "provides hot meals to *1,500+ students* in 4 Zilla Parishad Schools "
        "in Pune district. Sweets are also given to students once a week.\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Women – Marathi ───────────────────────────────────────────────────────
    "WOMEN": (
        "👩 *स्त्री सक्षमीकरण – शिलाई युनिट*\n\n"
        "गुडविल इंडियाने शिवणे उत्तम नगर भागातील *100 गरजू स्त्रियांना* "
        "रोजगार उपलब्ध करून दिला आहे.\n\n"
        "🏭 *शिलाई युनिट:*\n"
        "• *50 अत्याधुनिक मशीन्स*\n"
        "• शिवणकाम प्रशिक्षण दिले जाते\n"
        "• 50 पेट्रोल पंपांच्या कर्मचाऱ्यांचे गणवेश *ना नफा ना तोटा* "
        "तत्त्वावर शिवले जातात\n\n"
        "🎯 या युनिटमधील महिलांचा आकडा *60 वरून 600* पर्यंत वाढणार!\n\n"
        "💬 _स्त्री सुखी झाली की तिचे पूर्ण कुटुंब सुखी होते – "
        "आणि समाजही प्रगतिशील होतो._\n\n"
        "आर्थिक देणगीसाठी *DONATE* टाईप करा."
    ),

    # ── Women – English ───────────────────────────────────────────────────────
    "EWOMEN": (
        "👩 *Women Empowerment – Sewing Unit*\n\n"
        "Goodwill India has provided employment to *100 disadvantaged women* "
        "in Shivane Uttam Nagar area.\n\n"
        "🏭 *Sewing Unit:*\n"
        "• *50 advanced machines*\n"
        "• Tailoring and sewing training provided\n"
        "• Uniforms of 50 petrol pump employees stitched on a "
        "*no-profit no-loss* basis\n\n"
        "🎯 Working women in this unit will grow from *60 to 600* soon!\n\n"
        "💬 _When a woman is happy, her entire family thrives – "
        "and society becomes progressive._\n\n"
        "Type *EDONATE* to make a donation to the organization."
    ),

    # ── Donate – Marathi ──────────────────────────────────────────────────────
    "DONATE": (
        "🤝 *या, आमच्यासोबत सामाजिक कार्यात सहभागी व्हा!*\n\n"
        "तुमची मदत समाजात सकारात्मक बदल घडवू शकते. "
        "एकत्रितपणे आपण उज्ज्वल भविष्य घडवू शकतो.\n\n"
        "💰 *बँक खाते तपशील:*\n\n"
        "खाते नाव  : *More Welfare Trust*\n"
        "खाते क्र.  : *061320110000793*\n"
        "IFSC      : *BKID0000613*\n"
        "बँक       : *Bank of India*\n"
        "शाखा      : *Uttamnagar, Pune*\n"
        "खाते प्रकार: *Current Account*\n\n"
        "✅ आपली आर्थिक देणगी *80G अंतर्गत करमुक्त* आहे."
    ),

    # ── Donate – English ──────────────────────────────────────────────────────
    "EDONATE": (
        "🤝 *Come... join us in making a difference!*\n\n"
        "Your financial support can empower positive change in the community. "
        "Together, we can create a brighter future for all.\n\n"
        "💰 *Bank Details:*\n\n"
        "Account Name : *More Welfare Trust*\n"
        "Account No.  : *061320110000793*\n"
        "IFSC         : *BKID0000613*\n"
        "Bank         : *Bank of India*\n"
        "Branch       : *Uttamnagar, Pune*\n"
        "Account Type : *Current Account*\n\n"
        "✅ Your financial donation is *exempted under 80G*."
    ),

    # ── Info (bilingual) ──────────────────────────────────────────────────────
    "INFO": (
        "📱 *गुडविल इंडिया – अधिक माहिती / More Info*\n\n"
        "आमच्या सर्व उपक्रमांबद्दल अधिक जाणून घेण्यासाठी:\n"
        "To know more about all our activities:\n\n"
        "🎥 *YouTube:*\n"
        "https://youtube.com/watch?v=v7doNbTJ36E&feature=share\n\n"
        "📁 *Google Drive (फोटो व कागदपत्रे / Photos & Documents):*\n"
        "https://drive.google.com/drive/folders/"
        "1PX1G6edXSFFxUtlChhrST91pRXK2xt-R?usp=sharing"
    ),
}


# ══════════════════════════════════════════════════════════════════════════════
#  WHATSAPP API HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _post(payload: dict) -> dict:
    """Low-level POST to the WhatsApp Cloud API with error logging."""
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        r = requests.post(API_URL, headers=headers, json=payload, timeout=15)
        if not r.ok:
            log.error("API error %s: %s", r.status_code, r.text[:300])
        return r.json()
    except requests.RequestException as exc:
        log.error("API request failed: %s", exc)
        return {}


def send_text(to: str, body: str) -> dict:
    """Send a plain text message (no link previews)."""
    return _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body, "preview_url": False},
    })


def send_buttons(to: str, body: str, buttons: list[tuple[str, str]]) -> dict:
    """
    Send an interactive quick-reply button message.

    Parameters
    ----------
    to      : recipient phone number (E.164, no '+')
    body    : message body text (max 1024 chars)
    buttons : list of (id, title) tuples – max 3 buttons; title max 20 chars
    """
    return _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": bid, "title": title[:20]}}
                    for bid, title in buttons[:3]          # hard API limit = 3
                ]
            },
        },
    })


def send_list(
    to: str,
    body: str,
    cta_label: str,
    rows: list[tuple[str, str, str]],
) -> dict:
    """
    Send an interactive list message (tap-to-select menu).

    Parameters
    ----------
    to        : recipient phone number
    body      : message body text
    cta_label : label on the CTA button that opens the list (max 20 chars)
    rows      : list of (id, title, description) tuples
                  title max 24 chars, description max 72 chars
    """
    return _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": body},
            "action": {
                "button": cta_label[:20],
                "sections": [{
                    "title": "पर्याय / Options",
                    "rows": [
                        {
                            "id": rid,
                            "title": title[:24],
                            "description": desc[:72],
                        }
                        for rid, title, desc in rows
                    ],
                }],
            },
        },
    })


def mark_read(msg_id: str) -> None:
    """Send a read receipt for a message."""
    _post({
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": msg_id,
    })


# ══════════════════════════════════════════════════════════════════════════════
#  CONVERSATION ROUTER
# ══════════════════════════════════════════════════════════════════════════════

def handle(phone: str, keyword: str) -> None:
    """
    Map an incoming keyword / button-ID to the correct response.
    Keywords are matched case-insensitively.
    """
    kw = keyword.strip().upper()
    log.info("Routing  phone=%s  keyword=%r", phone, kw)

    # ── Language entry ────────────────────────────────────────────────────────
    if kw == "MARATHI":
        send_list(
            phone, MSG["MARATHI"], "उपक्रम पहा",
            [
                ("COLL",   "1. संकलन",    "वस्तू संकलन व वितरण"),
                ("KANYA",  "2. कन्यारत्न", "विवाह मदत योजना"),
                ("MEAL",   "3. भोजन",     "गरिबांना जेवण"),
                ("WOMEN",  "4. महिला",    "स्त्री सक्षमीकरण"),
                ("DONATE", "5. देणगी",    "आर्थिक सहाय्य"),
                ("INFO",   "6. माहिती",   "सर्व उपक्रमांबद्दल"),
            ],
        )

    elif kw == "ENGLISH":
        send_list(
            phone, MSG["ENGLISH"], "View Activities",
            [
                ("ECOLL",   "1. Collection",  "Collect & distribute items"),
                ("EKANYA",  "2. Kanyaratna",  "Marriage assistance scheme"),
                ("EMEAL",   "3. Meal",        "Food for the needy"),
                ("EWOMEN",  "4. Women",       "Women empowerment"),
                ("EDONATE", "5. Donate",      "Financial support"),
                ("INFO",    "6. Info",        "About all activities"),
            ],
        )

    # ── Collection – Marathi ──────────────────────────────────────────────────
    elif kw == "COLL":
        send_buttons(
            phone, MSG["COLL"],
            [("SMALL", "छोट्या वस्तू"), ("BIG", "मोठ्या वस्तू")],
        )

    elif kw == "SMALL":
        send_buttons(
            phone, MSG["SMALL"],
            [("BOXES", "📦 बॉक्सेस"), ("CAMPS", "⛺ कॅम्प्स"), ("CENTERS", "🏠 सेंटर्स")],
        )

    elif kw == "BOXES":
        send_text(phone, MSG["BOXES"])

    elif kw == "CAMPS":
        send_text(phone, MSG["CAMPS"])

    elif kw == "CENTERS":
        send_text(phone, MSG["CENTERS"])

    elif kw == "BIG":
        send_text(phone, MSG["BIG"])

    # ── Collection – English ──────────────────────────────────────────────────
    elif kw == "ECOLL":
        send_buttons(
            phone, MSG["ECOLL"],
            [("ESMALL", "Small Items"), ("EBIG", "Large Items")],
        )

    elif kw == "ESMALL":
        send_buttons(
            phone, MSG["ESMALL"],
            [("EBOXES", "📦 Boxes"), ("ECAMPS", "⛺ Camps"), ("ECENTERS", "🏠 Centers")],
        )

    elif kw == "EBOXES":
        send_text(phone, MSG["EBOXES"])

    elif kw == "ECAMPS":
        send_text(phone, MSG["ECAMPS"])

    elif kw == "ECENTERS":
        send_text(phone, MSG["ECENTERS"])

    elif kw == "EBIG":
        send_text(phone, MSG["EBIG"])

    # ── Other programs – Marathi ──────────────────────────────────────────────
    elif kw == "KANYA":
        send_text(phone, MSG["KANYA"])

    elif kw == "MEAL":
        send_text(phone, MSG["MEAL"])

    elif kw == "WOMEN":
        send_text(phone, MSG["WOMEN"])

    elif kw == "DONATE":
        send_text(phone, MSG["DONATE"])

    # ── Other programs – English ──────────────────────────────────────────────
    elif kw == "EKANYA":
        send_text(phone, MSG["EKANYA"])

    elif kw == "EMEAL":
        send_text(phone, MSG["EMEAL"])

    elif kw == "EWOMEN":
        send_text(phone, MSG["EWOMEN"])

    elif kw == "EDONATE":
        send_text(phone, MSG["EDONATE"])

    # ── Info (shared by both languages) ──────────────────────────────────────
    elif kw == "INFO":
        send_text(phone, MSG["INFO"])

    # ── Default: show bilingual welcome + language selector ───────────────────
    else:
        send_buttons(
            phone, MSG["INTRO"],
            [("MARATHI", "मराठी 🔵"), ("ENGLISH", "English 🟢")],
        )


# ══════════════════════════════════════════════════════════════════════════════
#  FLASK WEBHOOK
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/webhook")
def verify_webhook():
    """
    WhatsApp webhook verification (GET).
    Meta sends hub.mode, hub.verify_token, hub.challenge during setup.
    """
    mode      = request.args.get("hub.mode")
    token     = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        log.info("Webhook verified ✓")
        return challenge, 200

    log.warning("Webhook verification failed – token mismatch or wrong mode.")
    return "Forbidden", 403


@app.post("/webhook")
def receive_webhook():
    """
    Receive incoming WhatsApp messages (POST).
    Always returns HTTP 200 so Meta doesn't retry / disable the webhook.
    """
    data = request.get_json(silent=True) or {}

    try:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})

                # Silently ignore status updates (sent / delivered / read)
                if "statuses" in value:
                    continue

                for msg in value.get("messages", []):
                    msg_id   = msg.get("id", "")
                    phone    = msg.get("from", "")
                    msg_type = msg.get("type", "")

                    # Mark the incoming message as read (shows double blue tick)
                    if msg_id:
                        mark_read(msg_id)

                    # ── Extract the keyword / selection ────────────────────
                    keyword = ""

                    if msg_type == "text":
                        # Plain typed text – e.g. "MARATHI" or "DONATE"
                        keyword = msg.get("text", {}).get("body", "").strip()

                    elif msg_type == "interactive":
                        inter = msg.get("interactive", {})
                        itype = inter.get("type", "")

                        if itype == "button_reply":
                            # User tapped one of the quick-reply buttons
                            keyword = inter.get("button_reply", {}).get("id", "")

                        elif itype == "list_reply":
                            # User selected a row from an interactive list
                            keyword = inter.get("list_reply", {}).get("id", "")

                    # ── Route if we have a valid phone + keyword ────────────
                    if phone and keyword:
                        handle(phone, keyword)
                    elif phone and msg_type not in ("text", "interactive"):
                        # User sent an image, audio, sticker etc. → show welcome
                        log.info("Non-text message type=%r from %s → sending intro", msg_type, phone)
                        handle(phone, "")

    except Exception:
        log.exception("Unhandled exception while processing webhook payload")

    # Always acknowledge receipt to Meta
    return jsonify({"status": "ok"}), 200


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    missing = [v for v in ("WHATSAPP_TOKEN", "PHONE_NUMBER_ID") if not os.environ.get(v)]
    if missing:
        log.warning(
            "⚠️  The following environment variables are NOT set: %s\n"
            "   Outgoing messages will fail until they are configured.",
            ", ".join(missing),
        )

    port = int(os.environ.get("PORT", 5000))
    log.info("🚀 Goodwill India WhatsApp Bot starting on port %d …", port)
    # debug=False is required in production; use a WSGI server (gunicorn) on VPS
    app.run(host="0.0.0.0", port=port, debug=False)
