import praw
import pandas as pd
from openai import OpenAI
import datetime

# ================= SETTINGS =================

# Reddit API Credentials
REDDIT_CONFIG = {
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "user_agent": "GTM_Intent_Bot_v1.0 by /u/YOUR_USERNAME"
}

# OpenAI Credentials
client = OpenAI(api_key="sk-your-key-here")

# Monitoring Parameters
TARGET_SUBREDDITS = "ecommerce+supplychain+logistics+shopify" # Use + to combine
KEYWORDS = ["recommendation", "looking for", "alternative to", "problem with inventory"]

# Your Product Context for the AI
PRODUCT_CONTEXT = """
Our product is 'StockFlow', an AI-driven inventory automation tool. 
It solves stockouts and overstock issues for e-commerce brands.
Main benefit: It predicts demand with 95% accuracy.
"""

# ================= FUNCTIONS =================

def check_intent_with_ai(post_title, post_text):
    """
    Uses AI to determine if the post is actually a high-intent lead.
    """
    system_prompt = "You are a GTM Lead Scouter. Analyze if a social media post is a potential sales lead."
    
    user_prompt = f"""
    Our Product Context: {PRODUCT_CONTEXT}
    
    Reddit Post Title: {post_title}
    Reddit Post Body: {post_text}
    
    Tasks:
    1. Is this person looking for a solution we provide? (Yes/No)
    2. If Yes, draft a helpful, non-spammy comment (max 3 sentences). 
    3. The comment should provide value first, then mention our product naturally.
    
    Return your response in this format:
    Intent: [Yes/No]
    Confidence: [0-100]
    Draft: [Your suggested comment]
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI Error: {e}"

# ================= MAIN RUNNER =================

def run_monitor():
    reddit = praw.Reddit(**REDDIT_CONFIG)
    subreddit = reddit.subreddit(TARGET_SUBREDDITS)
    
    print(f"Monitoring {TARGET_SUBREDDITS} for keywords: {KEYWORDS}...")
    
    found_leads = []

    # Stream new posts in real-time
    for submission in subreddit.stream.submissions(skip_existing=True):
        content_to_check = (submission.title + " " + submission.selftext).lower()
        
        # Keyword trigger
        if any(keyword in content_to_check for keyword in KEYWORDS):
            print(f"\n[!] Potential Match Found: {submission.title}")
            
            # AI Verification & Draft Generation
            analysis = check_intent_with_ai(submission.title, submission.selftext)
            
            if "Intent: Yes" in analysis:
                lead_data = {
                    "Timestamp": datetime.datetime.now(),
                    "Title": submission.title,
                    "URL": f"https://reddit.com{submission.permalink}",
                    "AI_Analysis": analysis
                }
                found_leads.append(lead_data)
                
                print(f"MATCH CONFIRMED BY AI.")
                print(f"Link: {lead_data['URL']}")
                print("-" * 30)
                
                # Save to CSV immediately in case of crash
                pd.DataFrame(found_leads).to_csv("intent_leads.csv", index=False)

if __name__ == "__main__":
    run_monitor()
