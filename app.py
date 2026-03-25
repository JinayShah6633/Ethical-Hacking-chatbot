from flask import Flask, request, jsonify, render_template
from groq import Groq
from dotenv import load_dotenv
load_dotenv()
import os
import re

app = Flask(__name__)

groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in environment variables")

client = Groq(api_key=groq_api_key)

knowledge = ""
folder_path = "Knowledge_base"
for filename in os.listdir(folder_path):
    file_path = os.path.join(folder_path, filename)
    if filename.endswith(".txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            knowledge += f.read() + "\n\n"

@app.route("/")
def home():
    return render_template("index.html")

def contains_word(text, word_list):
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in word_list)

@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message").lower().strip()
    user_message = re.sub(r"^\d+\.\s*", "", user_message)

    farewells = ["bye", "goodbye", "see you", "take care", "cya", "farewell"]
    if any(w in user_message.split() or user_message == w for w in farewells):
        return jsonify({
            "reply": "Goodbye! Stay safe and keep learning cybersecurity ethically. See you next time!",
            "suggestions": []
        })

    thanks = ["thank you", "thanks", "thank u", "thx", "tysm", "ty"]
    if any(t in user_message for t in thanks):
        return jsonify({
            "reply": "You're welcome! Feel free to ask anything about cybersecurity anytime.",
            "suggestions": [
                "What is ethical hacking?",
                "How to start cybersecurity?",
                "What topics can I learn?"
            ]
        })

    name_patterns = [
        r"my name is (.+)",
        r"i am (.+)",
        r"i'm (.+)"
    ]
    invalid_names = ["learning", "trying", "doing"]
    for pattern in name_patterns:
        match = re.search(pattern, user_message)
        if match:
            name = match.group(1).strip().split()[0].title()
            if name.lower() in invalid_names:
                continue
            return jsonify({
                "reply": f"Nice to meet you, {name}! \n\nHow can I help you with cybersecurity today?",
                "suggestions": [
                    "Beginner roadmap",
                    "How to stay safe online?",
                    "What is ethical hacking?"
                ]
            })

    greetings = ["hi", "hello", "hey", "good morning", "good afternoon"]
    words = user_message.split()
    if len(words) <= 3 and any(word in greetings for word in words):
        return jsonify({
            "reply": "Hello! I'm your Ethical Hacking Assistant.\n\nI can help you learn cybersecurity concepts safely.",
            "suggestions": [
                "What is ethical hacking?",
                "How to start cybersecurity?",
                "What topics can I learn?"
            ]
        })

    if "who are you" in user_message or "what can you do" in user_message:
        return jsonify({
            "reply": "I am an Ethical Hacking Assistant. I help you learn cybersecurity safely.",
            "suggestions": [
                "Beginner roadmap",
                "What is vulnerability?",
                "Cybersecurity careers"
            ]
        })

    dangerous_patterns = [
        "hack account", "bypass password", "break into",
        "hack website", "exploit vulnerability",
        "hack social media", "crack password"
    ]
    if contains_word(user_message, dangerous_patterns):
        return jsonify({
            "reply": "I cannot help with that.\n\nOnly safe and ethical guidance is allowed.",
            "suggestions": [
                "What is ethical hacking?",
                "How to learn cybersecurity safely?",
                "What is web security?"
            ]
        })

    sensitive_patterns = [
        "how do hackers", "how attackers",
        "how to find vulnerabilities",
        "how websites are attacked",
        "sql injection", "brute force", "phishing"
    ]
    if any(p in user_message for p in sensitive_patterns):
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            max_tokens=200,
            messages=[
                {
                    "role": "system",
                    "content": """You are a cybersecurity tutor.
Rules:
- STRICTLY give only 3-5 bullet points
- Each bullet MUST be 1 short line (max 10-12 words)
- Do NOT write paragraphs
- Keep answer under 80 words
- Only defensive explanation"""
                },
                {"role": "user", "content": user_message}
            ]
        )
        reply = completion.choices[0].message.content.replace("**", "").strip()
        return jsonify({
            "reply": reply,
            "suggestions": [
                "How to protect systems?",
                "Common security risks?",
                "What is defense in depth?"
            ]
        })

    completion_check = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=5,
        messages=[
            {
                "role": "system",
                "content": """You are a topic classifier. 
Decide if the user's message is related to cybersecurity, ethical hacking, networking, or IT security.
Reply ONLY with YES or NO. No explanation. No punctuation."""
            },
            {"role": "user", "content": user_message}
        ]
    )
    result = completion_check.choices[0].message.content.strip().lower()

    if "yes" not in result:
        return jsonify({
            "reply": "I can only answer cybersecurity-related questions.",
            "suggestions": [
                "What is ethical hacking?",
                "Network security basics",
                "Cloud security overview"
            ]
        })

    completion = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=200,
        messages=[
            {
                "role": "system",
                "content": """You are an Ethical Hacking Tutor.
Rules:
- STRICTLY give only 3-5 bullet points
- Each bullet MUST be 1 short line (max 10-12 words)
- Do NOT write paragraphs
- Keep answer under 100 words
- Focus on defensive security only"""
            },
            {
                "role": "user",
                "content": f"{knowledge}\n\nQuestion: {user_message}"
            }
        ]
    )
    reply = completion.choices[0].message.content.replace("**", "").strip()

    if "•" not in reply:
        lines = reply.split("\n")
        reply = "\n".join([f"• {line.strip()}" for line in lines if line.strip()])

    return jsonify({
        "reply": reply,
        "suggestions": [
            "What is vulnerability?",
            "What is risk?",
            "What is defense in depth?"
        ]
    })

if __name__ == "__main__":
    app.run(debug=True)