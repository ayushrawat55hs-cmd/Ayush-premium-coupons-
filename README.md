# Ayush Premium Coupons — starter bot

This is a safe starter project for a Telegram coupon catalogue.

## Important limitations
- Checkout is intentionally **not enabled**. Do not accept money until a legally eligible adult/guardian has arranged a merchant account and the payment provider's verified server-side webhook is implemented.
- Do not use personal UPI screenshots as payment verification.
- Automatic coupon collection requires permitted affiliate/API feeds or written permission from each source. This starter does not scrape shopping apps or invent coupon codes.
- Only list coupons that the seller is authorised to distribute/resell and clearly show expiry, eligibility, minimum order and refund terms.

## Run locally
1. Install Python 3.11 or newer.
2. Create a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`.
5. Add your BotFather token and your numeric Telegram user ID to `.env`.
6. Run: `python bot.py`

Never upload `.env`, your bot token, payment keys, or database to GitHub.

## Admin command
After the bot is running, the configured admin can add a listing:

`/addcoupon Blinkit | Sample offer | SAMPLE10 | 10 | Example only; verify eligibility and expiry`

This is a sample listing format, not a real coupon. Do not sell sample or unverified codes.

## Next production steps
1. Obtain permitted coupon feeds / affiliate access.
2. Build a feed importer with source-specific validation and expiry handling.
3. Set up a guardian-managed merchant account with the payment provider.
4. Implement checkout creation and signature-verified webhooks on a secure HTTPS server.
5. Deliver the code only after the provider confirms payment server-side.
6. Add refund, support, privacy and seller-authorisation policies.
