from flask import Flask, request, jsonify, render_template
from groq import Groq
from groq import AuthenticationError, RateLimitError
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

if os.path.exists(folder_path):
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if filename.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                knowledge += f.read() + "\n\n"
else:
    print(f"WARNING: '{folder_path}' folder not found. Continuing without knowledge base.")

@app.route("/")
def home():
    return render_template("index.html")

def contains_word(text, word_list):
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in word_list)

# Reliable suggestions that the bot can always answer
SAFE_SUGGESTIONS = [
    "What is ethical hacking?",
    "What is a firewall?",
    "What is malware?",
    "What is encryption?",
    "What is vulnerability?",
    "What is penetration testing?",
    "What is a VPN?",
    "What is phishing?",
    "What is defense in depth?",
    "What is ransomware?"
]

@app.route("/chat", methods=["POST"])
def chat():
    try:
        user_message = request.json.get("message", "").lower().strip()
        user_message = re.sub(r"^\d+\.\s*", "", user_message)

        if not user_message:
            return jsonify({
                "reply": "Please type a message.",
                "suggestions": SAFE_SUGGESTIONS[:3]
            })

        # --- Farewells ---
        farewells = ["bye", "goodbye", "see you", "take care", "cya", "farewell"]
        if any(w in user_message.split() or user_message == w for w in farewells):
            return jsonify({
                "reply": "Goodbye! Stay safe and keep learning cybersecurity ethically. See you next time!",
                "suggestions": []
            })

        # --- Thanks ---
        thanks = ["thank you", "thanks", "thank u", "thx", "tysm", "ty"]
        if any(re.search(rf"\b{re.escape(t)}\b", user_message) for t in thanks):
            return jsonify({
                "reply": "You're welcome! Feel free to ask anything about cybersecurity anytime.",
                "suggestions": [
                    "What is ethical hacking?",
                    "What is a firewall?",
                    "What is malware?"
                ]
            })

        # --- Name Detection ---
        name_patterns = [r"my name is (.+)", r"i am (.+)", r"i'm (.+)"]
        invalid_names = ["learning", "trying", "doing"]
        for pattern in name_patterns:
            match = re.search(pattern, user_message)
            if match:
                name = match.group(1).strip().split()[0].title()
                if name.lower() not in invalid_names:
                    return jsonify({
                        "reply": f"Nice to meet you, {name}!\n\nHow can I help you with cybersecurity today?",
                        "suggestions": [
                            "What is ethical hacking?",
                            "What is malware?",
                            "What is a firewall?"
                        ]
                    })

        # --- Greetings ---
        greetings = ["hi", "hello", "hey", "good morning", "good afternoon"]
        words = user_message.split()
        if len(words) <= 3 and any(word in greetings for word in words):
            return jsonify({
                "reply": "Hello! I'm your Ethical Hacking Assistant.\n\nI can help you learn cybersecurity concepts safely.",
                "suggestions": [
                    "What is ethical hacking?",
                    "What is a firewall?",
                    "What is malware?"
                ]
            })

        # --- Identity ---
        if "who are you" in user_message or "what can you do" in user_message:
            return jsonify({
                "reply": "I am an Ethical Hacking Assistant. I help you learn cybersecurity safely.",
                "suggestions": [
                    "What is penetration testing?",
                    "What is vulnerability?",
                    "What is encryption?"
                ]
            })

        # --- Dangerous Patterns ---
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
                    "What is a firewall?",
                    "What is web security?"
                ]
            })

        # --- Sensitive but Allowed Patterns ---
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
                    "What is defense in depth?",
                    "What is a firewall?",
                    "What is IDS?"
                ]
            })

        # --- Topic Classification ---
        completion_check = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            max_tokens=5,
            messages=[
                {
                    "role": "system",
                    "content": """You are a topic classifier.
Decide if the user's message is related to cybersecurity, ethical hacking,
networking, IT security, or any of these topics:
risk, vulnerability, threat, malware, firewall, encryption, VPN,
penetration testing, social engineering, ransomware, patch, exploit,
CIA triad, authentication, authorization, incident response, SIEM,
defense in depth, zero trust, security audit, compliance, IDS, IPS,
phishing, brute force, sql injection, rootkit, spyware, adware,
trojan, worm, virus, botnet, DDoS, man in the middle, spoofing,
password security, network security, web security, cloud security,
cyber attack, data breach, identity theft, access control.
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
                    "What is a firewall?",
                    "What is malware?"
                ]
            })

        # --- Main Answer ---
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
                "What is a firewall?",
                "What is encryption?"
            ]
        })

    except AuthenticationError:
        print("ERROR: Invalid API Key")
        return jsonify({
            "reply": "Authentication error. Please check API key.",
            "suggestions": []
        }), 401

    except RateLimitError:
        print("ERROR: Rate limit reached")
        return jsonify({
            "reply": "Too many requests. Please wait a moment and try again.",
            "suggestions": []
        }), 429

    except Exception as e:
        print(f"ERROR in /chat route: {e}")
        return jsonify({
            "reply": "Sorry, something went wrong. Please try again.",
            "suggestions": []
        }), 500

if __name__ == "__main__":
    app.run(debug=True)