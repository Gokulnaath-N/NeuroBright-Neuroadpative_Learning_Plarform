import { GoogleGenerativeAI } from "@google/generative-ai";
import dotenv from 'dotenv';
dotenv.config();

async function listModels() {
    const apiKey = process.env.GEMINI_API_KEY || process.env.VITE_API_KEY;
    if (!apiKey) {
        console.error("Please set GEMINI_API_KEY or VITE_API_KEY in .env");
        return;
    }
    const genAI = new GoogleGenerativeAI(apiKey);

    try {
        // Unfortunately GoogleGenerativeAI SDK doesn't have a simple listModels yet 
        // in all versions, let's use the REST API to be sure.
        const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models?key=${apiKey}`);
        const data = await response.json();
        if (data.models) {
            console.log("Available models:");
            data.models.forEach(m => console.log(`- ${m.name}`));
        } else {
            console.log("No models found:", data);
        }
    } catch (error) {
        console.log('Error:', error.message);
    }
}

listModels();
