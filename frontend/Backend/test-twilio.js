import twilio from 'twilio';
import dotenv from 'dotenv';
dotenv.config();

const accountSid = process.env.TWILIO_ACCOUNT_SID;
const authToken = process.env.TWILIO_AUTH_TOKEN;

if (!accountSid || !authToken) {
    console.error("Please configure TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in .env");
    process.exit(1);
}

const client = twilio(accountSid, authToken);

async function test() {
    try {
        console.log("Sending...");
        const msg = await client.messages.create({
            body: 'Test msg',
            from: process.env.TWILIO_WHATSAPP_NUMBER || 'whatsapp:+14155238886',
            to: process.env.TEST_WHATSAPP_TO || 'whatsapp:+918807715828'
        });
        console.log("Success: " + msg.sid);
    } catch (e) {
        console.log("Error code:", e.code);
        console.log("Error message:", e.message);
        console.log("Error details:", e.details);
    }
}
test();
