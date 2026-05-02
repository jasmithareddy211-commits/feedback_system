from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient
from textblob import TextBlob
from datetime import datetime
import re

import os

app = Flask(__name__)

# MongoDB Setup
# Use MONGO_URI environment variable for production (e.g., MongoDB Atlas)
# Default to local MongoDB for development
mongo_uri = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(mongo_uri)
db = client['eduinsight_db']
feedback_col = db['feedback']
issues_col = db['issues']

def analyze_feedback(text):
    blob = TextBlob(text)
    sentiment_score = blob.sentiment.polarity
    
    # Sentiment Classification
    if sentiment_score > 0.1:
        sentiment = "Positive"
        emoji = "😃"
    elif sentiment_score < -0.1:
        sentiment = "Negative"
        emoji = "😡"
    else:
        sentiment = "Neutral"
        emoji = "😐"
    
    # Keyword Extraction (Simple implementation)
    words = re.findall(r'\w+', text.lower())
    common_keywords = ["food", "hostel", "teaching", "transport", "labs", "curriculum", "infrastructure", "library", "hygiene"]
    detected_keywords = [word for word in words if word in common_keywords]
    
    # Issue Detection
    is_issue = sentiment == "Negative" or any(k in ["food", "transport", "hygiene"] for k in detected_keywords)
    
    # Recommendations
    recommendation = "Maintain current standards."
    if sentiment == "Negative":
        if "teaching" in detected_keywords:
            recommendation = "Consider providing recorded lectures or slow down explanation pace."
        elif "food" in detected_keywords:
            recommendation = "Review canteen hygiene and menu quality."
        elif "transport" in detected_keywords:
            recommendation = "Check bus schedules and frequency."
        else:
            recommendation = "Immediate administrative review required."
            
    return {
        "sentiment": sentiment,
        "emoji": emoji,
        "score": sentiment_score,
        "keywords": list(set(detected_keywords)),
        "is_issue": is_issue,
        "recommendation": recommendation
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    data = request.json
    analysis = analyze_feedback(data.get('feedback_text', ''))
    
    feedback_entry = {
        "stakeholder": data.get('stakeholder'),
        "category": data.get('category'),
        "target": data.get('target'),
        "text": data.get('feedback_text'),
        "rating": data.get('rating'),
        "sentiment": analysis['sentiment'],
        "emoji": analysis['emoji'],
        "keywords": analysis['keywords'],
        "recommendation": analysis['recommendation'],
        "timestamp": datetime.now(),
        "resolved": False
    }
    
    feedback_col.insert_one(feedback_entry)
    
    return jsonify({"status": "success", "analysis": analysis})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    # Basic aggregation for dashboard
    total = feedback_col.count_documents({})
    positive = feedback_col.count_documents({"sentiment": "Positive"})
    negative = feedback_col.count_documents({"sentiment": "Negative"})
    neutral = feedback_col.count_documents({"sentiment": "Neutral"})
    
    # Category wise distribution
    categories = feedback_col.distinct("category")
    cat_stats = []
    for cat in categories:
        count = feedback_col.count_documents({"category": cat})
        cat_stats.append({"category": cat, "count": count})
        
    # Recent feedback
    recent = list(feedback_col.find().sort("timestamp", -1).limit(5))
    for r in recent:
        r['_id'] = str(r['_id'])
        
    return jsonify({
        "total": total,
        "sentiment": {"Positive": positive, "Negative": negative, "Neutral": neutral},
        "categories": cat_stats,
        "recent": recent
    })

@app.route('/api/admin/feedback', methods=['GET'])
def get_all_feedback():
    feedbacks = list(feedback_col.find().sort("timestamp", -1))
    for f in feedbacks:
        f['_id'] = str(f['_id'])
    return jsonify(feedbacks)

@app.route('/api/report-issue', methods=['POST'])
def report_issue():
    data = request.json
    issue = {
        "description": data.get('description'),
        "priority": data.get('priority'),
        "category": data.get('category'),
        "timestamp": datetime.now(),
        "status": "Open"
    }
    issues_col.insert_one(issue)
    return jsonify({"status": "success"})

if __name__ == '__main__':
    # Use PORT environment variable if available, default to 5000
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
