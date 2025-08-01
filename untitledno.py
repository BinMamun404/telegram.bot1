import requests, time, firebase_admin
from firebase_admin import credentials, db

# Firebase Service Account JSON
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://user-36b92-default-rtdb.firebaseio.com/'
})
ref = db.reference("users")

# Bot Tokens
PUBLIC_URL = "https://api.telegram.org/bot8481292967:AAFScdhliNb275incCE6u1D6Ec"
ADMIN_URL = "https://api.telegram.org/bot8197855695:AAEKgNAsDbQ2XJaKRVA-4NjoXvOkLTloh_8"

user_state = {}

def get_updates(url, offset=None):
    u = f"{url}/getUpdates?timeout=20"
    if offset: u += f"&offset={offset}"
    return requests.get(u).json()

def send(url, chat, txt, markup=None):
    data = {"chat_id": chat, "text": txt, "parse_mode": "HTML"}
    if markup: data["reply_markup"] = markup
    requests.post(f"{url}/sendMessage", json=data)

def run_public():
    last = None
    while True:
        res = get_updates(PUBLIC_URL, last)
        for upd in res.get("result", []):
            last = upd["update_id"] + 1
            msg = upd.get("message")
            if not msg: continue
            cid = msg["chat"]["id"]
            txt = msg.get("text","")

            if txt == "/start":
                kb = {"keyboard":[[{"text":"/signup"},{"text":"/signin"}]],"resize_keyboard":True}
                send(PUBLIC_URL, cid,
                     "👋 স্বাগতম!\nপ্রথমে Sign-Up অথবা Sign-In করুন।", markup=kb)

            elif txt == "/signup":
                send(PUBLIC_URL, cid, "✍️ একটি Username লিখুন:")
                user_state[cid] = {"step":"su_usr"}

            elif txt == "/signin":
                send(PUBLIC_URL, cid, "👤 আপনার Username লিখুন:")
                user_state[cid] = {"step":"si_usr"}

            elif cid in user_state:
                st = user_state[cid]
                if st["step"] == "su_usr":
                    st["usr"] = txt
                    send(PUBLIC_URL, cid, "🔑 পাসওয়ার্ড দিন:")
                    st["step"] = "su_pwd"
                elif st["step"] == "su_pwd":
                    ref.child(st["usr"]).set({
                        "password": txt,
                        "join_date": time.strftime("%Y-%m-%d"),
                        "balance": 0,
                        "services_used": 0
                    })
                    send(PUBLIC_URL, cid, "✅ সাইনআপ সফল হয়েছে!")
                    user_state.pop(cid, None)
                elif st["step"] == "si_usr":
                    st["usr"] = txt
                    send(PUBLIC_URL, cid, "🔑 পাসওয়ার্ড দিন:")
                    st["step"] = "si_pwd"
                elif st["step"] == "si_pwd":
                    u = ref.child(st["usr"]).get()
                    if u and u.get("password") == txt:
                        send(PUBLIC_URL, cid, "✅ Login Successful!")
                    else:
                        send(PUBLIC_URL, cid, "❌ Username বা Password ভুল!")
                    user_state.pop(cid, None)
        time.sleep(1)

def run_admin():
    last = None
    while True:
        res = get_updates(ADMIN_URL, last)
        for upd in res.get("result", []):
            last = upd["update_id"] + 1
            msg = upd.get("message")
            if not msg: continue
            cid = msg["chat"]["id"]
            txt = msg.get("text","")

            if txt.startswith("/alluser"):
                us = ref.get() or {}
                txt2 = "📋 সব ইউজার:\n"
                for k,v in us.items():
                    txt2 += f"{k} | 💰{v.get('balance',0)} | JD:{v.get('join_date','')}\n"
                send(ADMIN_URL, cid, txt2)

            elif txt.startswith("/user "):
                uname = txt.split(" ",1)[1]
                u = ref.child(uname).get()
                if u:
                    send(ADMIN_URL, cid,
                         f"👤 {uname}\n📅 {u.get('join_date')}\n💰 {u.get('balance')}\n🛠 {u.get('services_used')}")
                else:
                    send(ADMIN_URL, cid, "❌ ইউজার পাওয়া যায়নি!")

            elif txt.startswith("/ban "):
                u = txt.split(" ",1)[1]
                ref.child(u).update({"banned":True})
                send(ADMIN_URL, cid, f"🚫 {u} Ban হয়েছে!")

            elif txt.startswith("/unban "):
                u = txt.split(" ",1)[1]
                ref.child(u).update({"banned":False})
                send(ADMIN_URL, cid, f"✅ {u} Unban হয়েছে!")
        time.sleep(1)

import threading
threading.Thread(target=run_public).start()
threading.Thread(target=run_admin).start()