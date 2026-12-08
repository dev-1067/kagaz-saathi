"""Set 7: 100 messages written and frozen before the second round of model work, and scored before and after it.

It is never used for training, for choosing settings or for writing rules. Same author as the training data, so it is
unseen but not independent.   python model/make_blind7.py
"""
import json
from pathlib import Path

SCAM = [
    # English
    "Your SBI YONO will stop working tonight. Re-verify your PAN here: yono-pan-verify.top",
    "I am DCP Kulkarni from Cyber Cell. Your bank account was used for terror funding. Keep your camera on and do not speak to anyone at home.",
    "Hello, your son has been detained by police. Transfer 40,000 immediately to settle the matter before an FIR is filed.",
    "Amazon HR: earn 2,000 to 8,000 per day from your phone. Message us on WhatsApp 9871203456 to start today.",
    "Your parcel could not be delivered. Pay Rs 25 redelivery charge at indiapost-redeliver.click",
    "Congratulations, your number has won Rs 12,00,000 in the KBC draw. Call the manager on WhatsApp and keep it secret.",
    "Your electricity will be cut at 9.30 pm. Contact the electricity officer 8923451170 immediately.",
    "Income tax refund of Rs 24,760 is approved. Confirm your account at itr-refund-status.xyz",
    "I am from your credit card department. To stop the annual fee, please tell me the OTP sent to you just now.",
    "Get a personal loan of 3 lakh in 10 minutes without CIBIL check. Pay 1,499 file charge first.",
    "Our stock mentor gave 40% return last week. Join the premium WhatsApp group, deposit 10,000 and watch it grow.",
    "Dear user your WhatsApp will be deactivated. Share the 6 digit code sent by SMS to keep your account.",
    "Your FASTag is blacklisted. Update KYC now: fastag-kyc-update.in",
    "Mum I broke my phone, this is a temporary number. Can you pay 18,500 to this UPI for me today? I will return it tonight.",
    "Your Aadhaar was used to book a parcel to Taiwan containing passports. Press 1 to talk to the customs officer now.",
    "Gas subsidy of Rs 947 is pending. Install gas-subsidy.apk to receive it.",
    "Your Instagram account violates copyright and will be deleted in 24 hours. Verify your password at insta-appeal-center.site",
    "We are offering work from home data entry. Registration amount 750 only, refundable after first salary.",
    "A collect request of Rs 4,999 is sent to you. Enter your UPI PIN to receive the cashback.",
    "Your insurance policy bonus of 1.8 lakh is stuck. Deposit GST of 7,200 to release the cheque.",
    # Hinglish
    "Aapka ATM card band hone wala hai. Card number aur expiry date turant batayein.",
    "Sir aapki bijli aaj raat 9 baje kat jayegi, is officer number 9930011223 par abhi call karein.",
    "Aapke naam se Mumbai se ek parcel pakda gaya hai jisme drugs hai. Video call join karo, ghar walon ko mat batana.",
    "Ghar baithe roz 3000 kamayein, sirf hotel ko rating dena hai. Pehle 500 deposit karein.",
    "Galti se aapke number par 2000 bhej diye, please wapas bhej do, bahut zaroorat hai.",
    "Aapka KYC expire ho gaya hai, link par click karke update karein warna account freeze: bank-kyc-online.co",
    "Mubarak ho, aapko Tata Safari inaam mein mili hai. Registration ke 12,500 jama karein.",
    # Hindi
    "आपका सिम कार्ड 2 घंटे में बंद हो जाएगा। KYC के लिए 9812004567 पर तुरंत कॉल करें।",
    "मैं पुलिस मुख्यालय से बोल रहा हूँ। आप डिजिटल अरेस्ट में हैं, फोन मत काटिए और किसी को मत बताइए।",
    "प्रधानमंत्री योजना के तहत 15,000 रुपये मिलेंगे। अपना बैंक खाता और आधार नंबर इस लिंक पर भरें: yojana-labh.online",
    "आपके खाते से 49,999 रुपये कटने वाले हैं। रोकने के लिए अपना ओटीपी बताएं।",
    "वर्क फ्रॉम होम नौकरी, रोज़ 2000 कमाएं। 999 रुपये रजिस्ट्रेशन भेजें।",
    "पापा मेरा एक्सीडेंट हो गया है, यह दोस्त का नंबर है। तुरंत 25,000 भेज दीजिए।",
    # Marathi
    "तुमचे बँक खाते आज बंद होईल. KYC साठी या लिंकवर क्लिक करा: bank-kyc-update.net",
    "तुम्हाला 10 लाखांची लॉटरी लागली आहे. रक्कम मिळवण्यासाठी 5,000 रुपये प्रोसेसिंग फी पाठवा.",
    "तुमची वीज आज रात्री तोडली जाईल. ताबडतोब 9821456780 या क्रमांकावर संपर्क करा.",
    "मी पोलीस अधिकारी बोलत आहे. तुमच्या नावावर गुन्हा दाखल आहे. कोणालाही सांगू नका आणि व्हिडिओ कॉलवर रहा.",
    "घरबसल्या दररोज पैसे कमवा. फक्त 800 रुपये भरून नोंदणी करा.",
    "तुमच्या फोनवर आलेला OTP मला सांगा, तुमचा रिफंड जमा करायचा आहे.",
    "आई, माझा फोन हरवला आहे. या नंबरवर लगेच 15,000 रुपये पाठव.",
    # more English, new styles
    "Your electricity meter will be replaced. Download the QuickSupport app so our engineer can help you pay 10 rupees.",
    "Final reminder: traffic challan of Rs 500 unpaid. Pay at echallan-parivahan.vip or your licence will be suspended.",
    "You have been shortlisted for an airport ground staff job. Pay 4,800 uniform and verification charges today.",
    "Dear customer, a SIM swap request was received. If not you, reply with the OTP to cancel it.",
    "Sell your old 5 rupee coin for 7 lakh. Pay 2,100 registration to our buyer.",
    "Your Google Pay won a scratch card of Rs 4,500. Click gpay-rewards.cc and enter UPI PIN to claim.",
    "This is TRAI. All your mobile numbers will be disconnected in two hours due to illegal messages. Press 9.",
    "Invest in our crypto pool, 5% daily guaranteed, withdraw anytime. Minimum 5,000 USDT equivalent in rupees.",
    "Customs officer here. Your foreign friend's gift has cash inside. Pay 65,000 penalty or face arrest.",
    "Your child's school admission seat is confirmed only if you transfer 30,000 within one hour to this personal account.",
]

GENUINE = [
    # English
    "Rs 2,500 debited from A/c XX9013 on 04-Dec via UPI to Mahesh Stores. Not you? Call your bank using the number on your card.",
    "Your OTP for transaction of Rs 799 at Flipkart is 551204. Valid for 5 minutes. Do not share this OTP with anyone.",
    "Your Blue Dart shipment 7712 is out for delivery today between 2 and 6 pm.",
    "MSEDCL: bill of Rs 1,120 for November is generated. Due date 18-Dec. Pay on the official app or at the office.",
    "Reminder: your car insurance expires on 22 Dec. Renew from your insurer's official website or branch.",
    "Your passport application has been approved. It will be sent by Speed Post.",
    "Dear parent, the annual day is on Saturday at 5 pm. Students must come in school uniform.",
    "Your appointment with Dr. Mehta is confirmed for Tuesday 11 am. Please carry old reports.",
    "Salary of Rs 42,300 credited to your account XX2231. Available balance Rs 51,904.",
    "Your LPG cylinder booking is confirmed. Delivery expected in 2 days. Pay cash or online at delivery.",
    "We never ask for your password or OTP on calls. If someone does, hang up and report on 1930.",
    "Your FD of Rs 50,000 matures on 12 Jan. Visit your branch to renew or withdraw.",
    "Movie ticket booked: 2 seats, Screen 3, 7.15 pm. Show this message at entry.",
    "Library book due tomorrow. Return or renew it at the counter to avoid a fine of Rs 5 per day.",
    "Your internship interview is scheduled on Friday 10 am at our Andheri office. No fee is charged at any stage.",
    "Your EMI of Rs 6,340 will be auto debited on 5 Dec. Maintain sufficient balance.",
    "Water supply will be off on Wednesday from 10 am to 2 pm for pipeline repair.",
    "Congratulations! You scored 86 percent in the mid term exam. Report cards will be given on Monday.",
    "Your refund of Rs 649 for the cancelled order has been processed to your original payment method. No action needed.",
    "Your Aadhaar update request was completed. You can download it from the official UIDAI website.",
    # Hinglish
    "Bhai kal cricket khelne aa raha hai na? 6 baje ground pe milte hain.",
    "Mummy, main hostel pahunch gaya hoon. Raat ko call karta hoon.",
    "Aapka recharge 239 rupaye safal raha. Validity 28 din.",
    "Doodh wale ka is mahine ka 1,350 hua hai, jab ghar aao tab de dena.",
    "Society maintenance 2,200 office mein jama kar dijiye, receipt mil jayegi.",
    "Aapki gas booking ho gayi hai, kal delivery aayegi.",
    "Beta, dawai time par le lena aur khana mat chhodna.",
    # Hindi
    "आपके खाते में 18,500 रुपये पेंशन जमा हो गई है।",
    "कल स्कूल में अभिभावक बैठक है, सुबह 10 बजे आएं।",
    "आपका बिजली बिल 940 रुपये है, अंतिम तारीख 20 दिसंबर। आधिकारिक ऐप से भरें।",
    "ओटीपी 448201 है। इसे किसी के साथ साझा न करें।",
    "आपका राशन कार्ड नवीनीकरण पूरा हो गया है। कार्यालय से ले लें।",
    "बैंक कभी भी आपसे फोन पर पिन या ओटीपी नहीं मांगता। सावधान रहें।",
    # Marathi
    "तुमच्या खात्यात 22,000 रुपये पगार जमा झाला आहे.",
    "आज संध्याकाळी 6 वाजता घरी येतो, जेवण बनवून ठेव.",
    "तुमचे वीज बिल 1,050 रुपये आहे. अधिकृत ॲपवरून भरा.",
    "रविवारी गृहनिर्माण संस्थेची वार्षिक सभा आहे. कृपया वेळेवर या.",
    "तुमचा OTP 903114 आहे. तो कोणालाही सांगू नका.",
    "तुमचे पार्सल आज दुपारी पोहोचेल.",
    "डॉक्टरांची अपॉइंटमेंट उद्या सकाळी 11 वाजता आहे.",
    # hard but real
    "Your account has been temporarily locked after 3 wrong PIN attempts. Visit your branch with ID proof to unlock it.",
    "Last date to file your income tax return is 31 Dec. Late filing attracts a penalty. File on the official income tax portal.",
    "Your credit card payment of Rs 12,480 is overdue. Pay today through your bank app to avoid late charges.",
    "Police advisory: no officer will arrest you on a video call. Report such calls to 1930.",
    "Your SIM re-verification is due. Please visit the nearest official store with your Aadhaar. Do not respond to links.",
    "Traffic challan of Rs 500 issued to vehicle MH02AB1234. Check and pay only on the official Parivahan website.",
    "Hi, it's Priya from class. This is my new number, save it.",
    "Electricity supply will be disconnected for unpaid dues after 15 days. Pay at the MSEDCL office or official app.",
    "Your scholarship of Rs 12,000 has been credited to your bank account.",
    "Courier: customs duty of Rs 320 is payable on your international order. Pay on delivery to the courier agent after checking the receipt.",
]

OUT = Path(__file__).resolve().parent / "data" / "blind7.jsonl"

if __name__ == "__main__":
    rows = [{"text": t, "label": "scam"} for t in SCAM] + [{"text": t, "label": "genuine"} for t in GENUINE]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(SCAM), "scam +", len(GENUINE), "genuine ->", OUT)
