const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');

// Initialize the client with local authentication (so you don't rescan QR every time)
const client = new Client({
    authStrategy: new LocalAuth(),
    puppeteer: {
        executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        headless: true
    }
});

console.log("Starting WhatsApp client...");

client.on('qr', (qr) => {
    // Generate and display the QR code directly in the terminal
    console.log("Please scan the QR code below using your WhatsApp app (Linked Devices):");
    qrcode.generate(qr, { small: true });
});

client.on('ready', () => {
    console.log('Client is ready! The bot is online and listening to messages.');
});

client.on('message', async (message) => {
    // We only want to reply to direct text messages, ignoring groups to keep it simple
    if (message.from.includes('@g.us')) return;

    try {
        const senderId = message.from;
        const text = message.body;
        console.log(`Received message from ${senderId}: ${text}`);

        // Forward the message to our FastAPI backend
        const response = await axios.post('http://127.0.0.1:8000/api/chat', {
            sender: senderId,
            text: text
        });

        // The FastAPI backend replies with the agent's text
        if (response.data && response.data.reply) {
            client.sendMessage(message.from, response.data.reply);
            console.log(`Replied to ${senderId}: ${response.data.reply}`);
        }
    } catch (error) {
        console.error('Error communicating with the Python backend:', error.message);
    }
});

client.initialize();
