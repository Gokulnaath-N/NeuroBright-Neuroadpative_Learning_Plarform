import { GoogleGenerativeAI } from "@google/generative-ai";
import dotenv from 'dotenv';
dotenv.config();

async function testModels() {
    const apiKey = process.env.GEMINI_API_KEY || process.env.VITE_API_KEY;
    if (!apiKey) {
        console.error("Please set GEMINI_API_KEY or VITE_API_KEY in .env");
        return;
    }
    console.log('Testing API key:', apiKey.substring(0, 10) + '...');

    const genAI = new GoogleGenerativeAI(apiKey);

    // Testing available models
    const modelNames = ['gemini-2.0-flash', 'gemini-pro-latest', 'gemini-flash-latest'];

    for (const modelName of modelNames) {
        try {
            console.log(`\nTesting: ${modelName}`);
            const model = genAI.getGenerativeModel({ model: modelName });

            const result = await model.generateContent("Respond with just 'OK' to confirm you're working.");
            const response = await result.response;
            const text = response.text();

            console.log(`✓ SUCCESS - ${modelName}`);
            console.log(`Response: ${text}`);
            return; // Exit on first success
        } catch (error) {
            console.log(`✗ FAILED - ${modelName}`);
            console.log(`Error: ${error.message}`);
        }
    }
}

testModels();
