"""
============================================================
  CosmaShop WhatsApp Chatbot — Python Backend
  Uses: Flask + Twilio WhatsApp API
============================================================

  SETUP STEPS:
  1. pip install flask twilio python-dotenv
  2. Create a .env file with your Twilio credentials
  3. Run: python cosmabot.py
  4. Expose with: ngrok http 5000
  5. Set ngrok URL as Twilio WhatsApp webhook
============================================================
"""

from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from dotenv import load_dotenv
import os
import logging

load_dotenv()

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

# ─── SHOP CONFIG ────────────────────────────────────────────
SHOP = {
    "name":     "CosmaShop",
    "hours":    "Mon–Sat: 9am – 7pm | Sun: 10am – 5pm",
    "location": "123 Beauty Lane, City Center",
    "phone":    "+1 555 0123",
    "currency": "$",
}

# ─── PRODUCT CATALOG ────────────────────────────────────────
PRODUCTS = {
    "skincare": [
        {"id": "sk1", "name": "Glow Serum",       "price": 28, "desc": "Vitamin C brightening serum for all skin types."},
        {"id": "sk2", "name": "Hydra Cream",       "price": 22, "desc": "Deep moisture cream with hyaluronic acid."},
        {"id": "sk3", "name": "SPF 50 Sunscreen",  "price": 18, "desc": "Lightweight daily sun protection, no white cast."},
    ],
    "makeup": [
        {"id": "mk1", "name": "Velvet Lipstick",      "price": 14, "desc": "Long-lasting matte finish in 12 shades."},
        {"id": "mk2", "name": "Flawless Foundation",  "price": 32, "desc": "Buildable coverage, 20 shades available."},
        {"id": "mk3", "name": "Mascara Pro",           "price": 16, "desc": "Volumising & lengthening, smudge-proof."},
    ],
    "haircare": [
        {"id": "hc1", "name": "Argan Oil Shampoo", "price": 19, "desc": "Nourishing shampoo for dry & damaged hair."},
        {"id": "hc2", "name": "Repair Mask",        "price": 24, "desc": "Deep conditioning treatment, 5-min miracle mask."},
        {"id": "hc3", "name": "Hair Serum Shine",   "price": 21, "desc": "Frizz control & glossy finish serum."},
    ],
}

PROMOTIONS = [
    "🌸 Buy 2 skincare items, get 15% OFF!",
    "💄 New makeup bundle: Lipstick + Foundation for $40 (save $6)!",
    "🌿 FREE Hair Serum with any haircare purchase over $35!",
    "⭐ Loyalty members get 10% off every order — ask us how to join!",
]

# ─── IN-MEMORY SESSION STORAGE ──────────────────────────────
# For production replace with Redis or a database (e.g. SQLite, PostgreSQL)
sessions = {}  # { phone: { "cart": {} } }

def get_session(phone):
    if phone not in sessions:
        sessions[phone] = {"cart": {}}
    return sessions[phone]

# ─── HELPER FUNCTIONS ────────────────────────────────────────
def all_products():
    return [p for items in PRODUCTS.values() for p in items]

def main_menu(prefix=""):
    return (
        f"{prefix}"
        f"👋 *Welcome to {SHOP['name']}!* 💄\n\n"
        f"How can I help you?\n\n"
        f"*1️⃣* Browse Products\n"
        f"*2️⃣* Current Promotions\n"
        f"*3️⃣* How to Order\n"
        f"*4️⃣* Shop Info (hours & location)\n"
        f"*5️⃣* View My Cart\n\n"
        f"Reply with a number or just type your question!"
    )

def cart_summary(cart):
    items = list(cart.values())
    if not items:
        return "🛒 Your cart is *empty*.\n\nBrowse products by typing *skincare*, *makeup*, or *haircare*!"
    lines = "\n".join(f"• {i['name']} x{i['qty']} — {SHOP['currency']}{i['price'] * i['qty']:.2f}" for i in items)
    total = sum(i["price"] * i["qty"] for i in items)
    return (
        f"🛒 *Your Cart:*\n\n{lines}\n\n"
        f"💰 *Total: {SHOP['currency']}{total:.2f}*\n\n"
        f"Type *checkout* to confirm your order!\n"
        f"Type *remove [product name]* to remove an item."
    )

# ─── BOT LOGIC ──────────────────────────────────────────────
def get_bot_reply(user_msg, phone):
    session = get_session(phone)
    cart = session["cart"]
    msg = user_msg.strip().lower()

    # ── Greeting ──
    if any(msg.startswith(w) for w in ["hi", "hello", "hey", "hola", "start"]):
        return main_menu()

    # ── Menu options ──
    if msg == "1" or any(w in msg for w in ["browse", "products", "catalog", "what do you sell"]):
        return (
            "🛍️ *Our Product Categories:*\n\n"
            "✨ Type *skincare* – Serums, creams, sunscreen\n"
            "💄 Type *makeup* – Lipstick, foundation, mascara\n"
            "💇 Type *haircare* – Shampoo, masks, serums\n\n"
            "Or type *menu* to go back."
        )

    if msg == "2" or any(w in msg for w in ["promo", "deal", "discount", "offer", "sale"]):
        promos = "\n\n".join(PROMOTIONS)
        return f"🎉 *Current Promotions at {SHOP['name']}:*\n\n{promos}\n\nType a product name to order, or *menu* to go back."

    if msg == "3" or any(w in msg for w in ["order", "buy", "purchase"]):
        return (
            "🛒 *How to Order:*\n\n"
            "1. Browse: type *skincare*, *makeup*, or *haircare*\n"
            "2. Add item: type *add [product name]*\n"
            "   Example: _add Glow Serum_\n"
            "3. View cart: type *cart*\n"
            "4. Confirm: type *checkout*\n\n"
            "What are you looking for? 😊"
        )

    if msg == "4" or any(w in msg for w in ["info", "hours", "location", "address", "open", "where", "when"]):
        return (
            f"📍 *{SHOP['name']} Info:*\n\n"
            f"🕐 *Hours:* {SHOP['hours']}\n"
            f"📌 *Address:* {SHOP['location']}\n"
            f"📞 *Phone:* {SHOP['phone']}\n\n"
            f"We'd love to see you! 🌸 Type *menu* to go back."
        )

    if msg == "5" or any(w in msg for w in ["cart", "my order", "basket", "view cart"]):
        return cart_summary(cart)

    # ── Category browsing ──
    emoji_map = {"skincare": "✨", "makeup": "💄", "haircare": "💇"}
    for cat, items in PRODUCTS.items():
        if msg == cat or msg.startswith(cat):
            emoji = emoji_map[cat]
            lines = "\n\n".join(f"{emoji} *{p['name']}* — {SHOP['currency']}{p['price']}\n   _{p['desc']}_" for p in items)
            return (
                f"{emoji} *{cat.capitalize()} Products:*\n\n{lines}\n\n"
                f"Type *add [product name]* to order!\n"
                f"Example: _add {items[0]['name']}_"
            )

    # ── Add to cart ──
    if msg.startswith("add "):
        query = msg[4:].strip()
        found = next((p for p in all_products() if query in p["name"].lower()), None)
        if found:
            pid = found["id"]
            if pid in cart:
                cart[pid]["qty"] += 1
            else:
                cart[pid] = {**found, "qty": 1}
            total = sum(i["price"] * i["qty"] for i in cart.values())
            return (
                f"✅ *{found['name']}* added to your cart!\n\n"
                f"🛒 Cart total: {SHOP['currency']}{total:.2f}\n\n"
                f"Type *cart* to view, or keep browsing!"
            )
        return (
            f"❌ Sorry, I couldn't find \"*{msg[4:]}*\".\n\n"
            f"Try:\n• Type *skincare*, *makeup*, or *haircare* to browse\n"
            f"• Then type *add [exact product name]*"
        )

    # ── Remove from cart ──
    if msg.startswith("remove "):
        query = msg[7:].strip()
        found_key = next((k for k, v in cart.items() if query in v["name"].lower()), None)
        if found_key:
            name = cart[found_key]["name"]
            del cart[found_key]
            return f"🗑️ *{name}* removed from cart.\n\nType *cart* to view your updated order."
        return "❌ Item not found in cart. Type *cart* to see your items."

    # ── Checkout ──
    if any(w in msg for w in ["checkout", "confirm", "place order", "complete order"]):
        items = list(cart.values())
        if not items:
            return "🛒 Your cart is *empty*!\n\nStart shopping by typing *skincare*, *makeup*, or *haircare*."
        lines = "\n".join(f"• {i['name']} x{i['qty']} — {SHOP['currency']}{i['price'] * i['qty']:.2f}" for i in items)
        total = sum(i["price"] * i["qty"] for i in items)

        # 🔔 Add your order notification here (email, DB, Slack, etc.)
        logging.info(f"📦 New order from {phone}: {items} | Total: ${total:.2f}")

        session["cart"] = {}  # Clear cart
        return (
            f"✅ *Order Confirmed!*\n\n{lines}\n\n"
            f"💰 *Total: {SHOP['currency']}{total:.2f}*\n\n"
            f"🎉 Thank you for shopping at *{SHOP['name']}*!\n\n"
            f"Our team will contact you at {phone} to arrange payment & delivery.\n\n"
            f"💬 Type *menu* to start a new order!"
        )

    # ── Menu keyword ──
    if any(w in msg for w in ["menu", "back", "main", "home"]):
        return main_menu()

    # ── Product name search fallback ──
    found = next((p for p in all_products() if p["name"].lower() in msg), None)
    if found:
        return (
            f"✨ *{found['name']}*\n"
            f"💰 Price: {SHOP['currency']}{found['price']}\n"
            f"📝 {found['desc']}\n\n"
            f"Type *add {found['name']}* to order!"
        )

    # ── Default fallback ──
    return main_menu("🤔 I didn't quite catch that. Here's what I can help with:\n\n")


# ─── WEBHOOK ENDPOINT ────────────────────────────────────────
@app.route("/webhook", methods=["POST"])
def webhook():
    incoming_msg = request.form.get("Body", "").strip()
    sender_phone = request.form.get("From", "unknown")

    logging.info(f"📩 Message from {sender_phone}: {incoming_msg}")

    reply_text = get_bot_reply(incoming_msg, sender_phone)

    resp = MessagingResponse()
    resp.message(reply_text)
    return str(resp)


# ─── HEALTH CHECK ────────────────────────────────────────────
@app.route("/", methods=["GET"])
def health():
    return "✅ CosmaShop WhatsApp Bot is running!"


# ─── START SERVER ─────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"\n🚀 CosmaShop Bot running on http://localhost:{port}")
    print(f"📱 Webhook URL: http://localhost:{port}/webhook")
    print(f"\n📋 Next steps:")
    print(f"  1. Run: ngrok http {port}")
    print(f"  2. Copy the https://xxxx.ngrok.io URL")
    print(f"  3. In Twilio Console → WhatsApp Sandbox → set webhook to:")
    print(f"     https://YOUR-NGROK-URL.ngrok.io/webhook\n")
    app.run(debug=False, port=port)