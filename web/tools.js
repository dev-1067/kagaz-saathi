/* Two tools of the dashboard: the practice drill and the "money already gone" plan. */
"use strict";

/* ---------- Scam or real? */
async function pageDrill() {
  const items = await api("/api/drill");
  let i = 0, score = 0, streak = 0, answered = false;
  let best = 0; try { best = +localStorage.getItem("kz-drill-best") || 0; } catch (e) { }
  view.innerHTML = `<h1>Practice: scam or real?</h1><p class="lead">Eight messages. Learn the tricks before a scammer tries them on you. Do it together with your parents.</p><div class="drill card" id="dr"></div>`;
  const box = $("#dr");
  const draw = () => {
    const q = items[i]; answered = false;
    box.innerHTML = `<div class="dr-top"><span class="pill gray">Message ${i + 1} of ${items.length}</span><span class="small mute">Score <b id="dr-score">${score}</b> · streak <b>${streak}</b> · best ${best}/${items.length}</span></div>
      <div class="dr-dots">${items.map((_, k) => `<i class="${k < i ? "done" : k === i ? "now" : ""}"></i>`).join("")}</div>
      <div class="bubble rise">${esc(q.text)}</div>
      <div class="dr-btns"><button class="btn lg danger" data-a="1">⚠ It is a scam</button><button class="btn lg" data-a="0">✓ It is real</button><button class="btn lg ghost" id="dr-say">🔊 Listen</button></div>
      <div id="dr-fb" aria-live="polite"></div>`;
    $("#dr-say", box).onclick = () => speak(q.text, /[ऀ-ॿ]/.test(q.text) ? "hi" : "en");
    $$("[data-a]", box).forEach(b => b.onclick = () => {
      if (answered) return; answered = true;
      const right = (b.dataset.a === "1") === q.scam; if (right) { score++; streak++; } else streak = 0;
      $("#dr-score", box).textContent = score;
      $$("[data-a]", box).forEach(x => x.disabled = true); b.classList.add("picked");
      $("#dr-fb", box).innerHTML = `<div class="dr-fb ${right ? "ok" : "bad"} rise"><b>${right ? "Correct." : "Not quite."} This one is ${q.scam ? "a scam" : "real"}.</b><p>${esc(q.why)}</p><button class="btn primary" id="dr-next">${i + 1 < items.length ? "Next message →" : "See my score"}</button></div>`;
      $("#dr-next", box).onclick = () => { i++; if (i < items.length) draw(); else end(); };
    });
  };
  const end = () => {
    best = Math.max(best, score); try { localStorage.setItem("kz-drill-best", best); } catch (e) { }
    const msg = score === items.length ? "Perfect. A scammer will have a hard time with you." : score >= 6 ? "Well done. Look again at the ones you missed." : "Worth another round. These tricks are made to fool people.";
    box.innerHTML = `<div style="text-align:center;padding:18px 6px">${mascot(110)}<div class="dr-big">${score}/${items.length}</div><p>${msg}</p><p class="small mute">Best on this device: ${best}/${items.length}</p>
      <div class="dr-btns" style="justify-content:center"><button class="btn primary lg" id="dr-again">Play again</button><a class="btn lg" href="#/learn">Open the scam guide</a></div></div>`;
    $("#dr-again", box).onclick = () => route();
  };
  draw();
}

/* ---------- Money already gone */
const METHODS = { upi: "UPI", bank: "Bank transfer (IMPS / NEFT)", card: "Debit or credit card", wallet: "Wallet", other: "Gift card, crypto or cash" };
const PLAN = {
  en: {
    now: "Call 1930, the national cyber-fraud helpline. Give the transaction ID and the time.",
    upi: "Open your UPI app and your bank app: raise a dispute on that payment and ask the bank to stop the money.",
    bank: "Call your bank on the number printed on your card or passbook. Ask them to hold the transfer in the receiving account.",
    card: "Block the card now from your bank app or helpline, then dispute the transaction.",
    wallet: "Report the payment inside the wallet app and ask them to freeze the receiving wallet.",
    other: "Contact the company that sold the voucher or the exchange at once and give them the code or wallet address.",
    portal: "File a complaint at cybercrime.gov.in. Attach screenshots of the chat and the payment.",
    bank_w: "Give your bank a written complaint and keep the acknowledgement. For unauthorised transactions, RBI rules can limit your loss if you report within 3 working days (this may not apply if you shared an OTP or PIN).",
    secure: "Change your UPI PIN and passwords. Remove any app the caller made you install.",
    stop: "Send nothing more. Anyone who promises to recover your money for a fee is another scammer.",
  },
  hi: {
    now: "1930 (राष्ट्रीय साइबर ठगी हेल्पलाइन) पर फोन करें। ट्रांज़ैक्शन ID और समय बताएं।",
    upi: "अपना UPI ऐप और बैंक ऐप खोलें: उस भुगतान पर शिकायत दर्ज करें और बैंक से पैसा रोकने को कहें।",
    bank: "कार्ड या पासबुक पर छपे नंबर पर बैंक को फोन करें। पाने वाले खाते में रकम रोकने को कहें।",
    card: "बैंक ऐप या हेल्पलाइन से कार्ड तुरंत ब्लॉक करें, फिर लेन-देन पर आपत्ति दर्ज करें।",
    wallet: "वॉलेट ऐप में भुगतान की शिकायत करें और पाने वाला वॉलेट फ्रीज़ करने को कहें।",
    other: "वाउचर बेचने वाली कंपनी या एक्सचेंज से तुरंत संपर्क करें और कोड या वॉलेट पता दें।",
    portal: "cybercrime.gov.in पर शिकायत दर्ज करें। चैट और भुगतान के स्क्रीनशॉट लगाएं।",
    bank_w: "बैंक को लिखित शिकायत दें और रसीद रखें। अनधिकृत लेन-देन में 3 कार्य-दिवस के भीतर सूचना देने पर RBI के नियम आपका नुकसान सीमित कर सकते हैं (OTP या PIN बताया हो तो यह लागू न भी हो)।",
    secure: "अपना UPI PIN और पासवर्ड बदलें। कॉल करने वाले के कहने पर लगाया गया ऐप हटा दें।",
    stop: "अब कोई पैसा न भेजें। फीस लेकर पैसा वापस दिलाने का वादा करने वाला भी ठग है।",
  },
  mr: {
    now: "1930 (राष्ट्रीय सायबर फसवणूक हेल्पलाइन) वर फोन करा. ट्रान्झॅक्शन ID आणि वेळ सांगा.",
    upi: "तुमचे UPI ॲप आणि बँक ॲप उघडा: त्या पेमेंटबद्दल तक्रार नोंदवा आणि बँकेला पैसे थांबवायला सांगा.",
    bank: "कार्ड किंवा पासबुकवरील क्रमांकावर बँकेला फोन करा. समोरच्या खात्यातील रक्कम थांबवायला सांगा.",
    card: "बँक ॲप किंवा हेल्पलाइनवरून कार्ड लगेच ब्लॉक करा, मग व्यवहारावर हरकत नोंदवा.",
    wallet: "वॉलेट ॲपमध्ये पेमेंटची तक्रार करा आणि समोरचे वॉलेट गोठवायला सांगा.",
    other: "व्हाउचर विकणाऱ्या कंपनीशी किंवा एक्सचेंजशी लगेच संपर्क करा आणि कोड किंवा वॉलेट पत्ता द्या.",
    portal: "cybercrime.gov.in वर तक्रार नोंदवा. चॅट आणि पेमेंटचे स्क्रीनशॉट जोडा.",
    bank_w: "बँकेला लेखी तक्रार द्या आणि पोचपावती ठेवा. अनधिकृत व्यवहार 3 कामकाजाच्या दिवसांत कळवल्यास RBI च्या नियमांनी तुमचे नुकसान मर्यादित होऊ शकते (OTP किंवा PIN सांगितला असल्यास हे लागू न होण्याची शक्यता आहे).",
    secure: "तुमचा UPI PIN आणि पासवर्ड बदला. फोन करणाऱ्याने लावायला सांगितलेले ॲप काढून टाका.",
    stop: "आणखी पैसे पाठवू नका. फी घेऊन पैसे परत मिळवून देतो म्हणणाराही ठगच असतो.",
  },
};

function complaintText(d, name) {
  const when_ = d.when ? new Date(d.when).toLocaleString("en-IN", { dateStyle: "long", timeStyle: "short" }) : "[date and time of payment]";
  return `To,
The Cyber Crime Cell / The Branch Manager, ${d.bank || "[your bank]"}

Subject: Online financial fraud of ${d.amount ? "Rs " + Number(d.amount).toLocaleString("en-IN") : "Rs [amount]"} on ${when_}

I, ${name}, wish to report that I was cheated through the following.

Amount lost: ${d.amount ? "Rs " + Number(d.amount).toLocaleString("en-IN") : "[amount]"}
Date and time: ${when_}
Mode of payment: ${METHODS[d.method]}
Transaction / UTR number: ${d.utr || "[transaction ID from your bank SMS or app]"}
Money went to (UPI ID / account / phone): ${d.to || "[receiver details]"}
My bank: ${d.bank || "[your bank]"}

What happened:
${d.story || "[describe the call or message in your own words]"}

I request you to stop or reverse the transfer, freeze the receiving account and register my complaint.
I will provide screenshots and bank statements as required.

Signature:
Name: ${name}
Mobile:
Date: ${new Date().toLocaleDateString("en-IN", { dateStyle: "long" })}`;
}

async function pageRecover() {
  let story = ""; try { story = sessionStorage.getItem("kz-recover") || ""; sessionStorage.removeItem("kz-recover"); } catch (e) { }
  if (story) story = "I received this message:\n\"" + story + "\"";
  view.innerHTML = `<h1>Money already gone?</h1><p class="lead">Do not be ashamed, be fast. The first hour gives the best chance of stopping the money.</p>
  <div class="sos"><div><b>Call 1930 now</b><span>Then come back and fill in the details below.</span></div><div class="dr-btns"><a class="btn lg accent" href="tel:1930">📞 Call 1930</a><a class="btn lg" href="https://cybercrime.gov.in" target="_blank" rel="noopener">Open cybercrime.gov.in</a></div></div>
  <div class="grid g2e"><div class="card"><h3>What happened</h3><div class="sub">Stays on this device. Nothing here is saved or sent.</div>
    <form id="rf" class="grid" style="gap:10px" novalidate><div class="two"><label class="f">How did you pay?<select id="r-method">${Object.entries(METHODS).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></label><label class="f">Amount (Rs)<input id="r-amount" type="number" min="1" placeholder="15000"></label></div>
      <div class="two"><label class="f">When did you pay?<input id="r-when" type="datetime-local"></label><label class="f">Your bank<input id="r-bank" maxlength="60" placeholder="State Bank of India"></label></div>
      <div class="two"><label class="f">Transaction / UTR number<input id="r-utr" maxlength="40" placeholder="From the bank SMS"></label><label class="f">Money went to<input id="r-to" maxlength="80" placeholder="UPI ID, account or phone"></label></div>
      <label class="f">In your words<textarea id="r-story" maxlength="1500" style="min-height:90px" placeholder="A caller said…">${esc(story)}</textarea></label>
      <button class="btn primary lg" type="submit">Make my plan and complaint</button></form></div>
    <div class="card" id="r-plan"></div></div>
  <div class="card" id="r-doc" style="margin-top:14px" hidden></div>`;
  const steps = method => {
    const p = PLAN[state.lang] || PLAN.en; const list = [p.now, p[method], p.portal, p.bank_w, p.secure, p.stop];
    $("#r-plan").innerHTML = `<h3>Your plan, in order</h3><div class="sub" id="r-clock">Tick each step as you finish it</div><div class="plan">${list.map((s, k) => `<label class="step-c"><input type="checkbox"><span><b>${k + 1}</b>${esc(s)}</span></label>`).join("")}</div>
      <div class="bar" style="margin-top:12px"><span id="r-bar" style="width:0%"></span></div><button class="btn" id="r-say" style="margin-top:12px">🔊 Read the plan aloud</button>`;
    $$(".plan input").forEach(c => c.onchange = () => $("#r-bar").style.width = (100 * $$(".plan input:checked").length / list.length) + "%");
    $("#r-say").onclick = () => speak(list.join(" "), state.lang);
    clock();
  };
  const clock = () => {
    const v = $("#r-when").value, el = $("#r-clock"); if (!el) return;
    if (!v) { el.textContent = "Tick each step as you finish it"; return; }
    const min = Math.max(0, Math.round((Date.now() - new Date(v)) / 60000));
    el.textContent = min < 60 ? `${min} minutes since the payment. You are inside the first hour: call now.` : min < 1440 ? `${Math.round(min / 60)} hours since the payment. Still report today.` : `${Math.round(min / 1440)} days since the payment. Report anyway and give your bank a written complaint.`;
  };
  steps("upi");
  $("#r-method").onchange = e => steps(e.target.value);
  $("#r-when").onchange = clock;
  $("#rf").onsubmit = e => {
    e.preventDefault();
    const d = Object.fromEntries(["method", "amount", "when", "bank", "utr", "to", "story"].map(k => [k, $("#r-" + k).value.trim()]));
    if (!d.amount || +d.amount <= 0) { toast("Enter the amount you lost."); $("#r-amount").focus(); return; }
    const doc = $("#r-doc"); doc.hidden = false;
    doc.innerHTML = `<h3>Your complaint, ready</h3><div class="sub">Edit anything in [brackets], then paste it into the portal or print it for your bank.</div><textarea id="r-text" style="min-height:360px">${esc(complaintText(d, state.me.name))}</textarea>
      <div class="dr-btns"><button class="btn primary" id="r-copy">Copy</button><button class="btn" id="r-dl">⤓ Download</button><button class="btn" id="r-print">Print</button></div>`;
    $("#r-copy").onclick = async () => { try { await navigator.clipboard.writeText($("#r-text").value); toast("Complaint copied"); } catch (err) { $("#r-text").select(); toast("Press Ctrl+C to copy."); } };
    $("#r-dl").onclick = () => { const u = URL.createObjectURL(new Blob([$("#r-text").value], { type: "text/plain;charset=utf-8" })); const a = document.createElement("a"); a.href = u; a.download = "cyber_fraud_complaint.txt"; a.click(); setTimeout(() => URL.revokeObjectURL(u), 1000); };
    $("#r-print").onclick = () => { const w = window.open("", "_blank"); if (!w) { toast("Allow pop-ups to print."); return; } w.document.write(`<title>Complaint</title><pre style="font:14px/1.6 serif;white-space:pre-wrap;margin:40px">${esc($("#r-text").value)}</pre>`); w.document.close(); w.focus(); w.print(); };
    doc.scrollIntoView({ behavior: "smooth" });
  };
}
