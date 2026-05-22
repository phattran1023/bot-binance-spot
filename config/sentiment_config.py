"""Sentiment Configuration — News, Twitter, Reddit API keys"""

import os
from dotenv import load_dotenv
from config.base_config import BaseConfig

load_dotenv()


class SentimentConfig(BaseConfig):
    # News API
    NEWS_API_KEY = os.getenv('NEWS_API_KEY')

    # Twitter API
    TWITTER_API_KEY = os.getenv('TWITTER_API_KEY')
    TWITTER_API_SECRET = os.getenv('TWITTER_API_SECRET')
    TWITTER_ACCESS_TOKEN = os.getenv('TWITTER_ACCESS_TOKEN')
    TWITTER_ACCESS_SECRET = os.getenv('TWITTER_ACCESS_SECRET')

    # Reddit API
    REDDIT_CLIENT_ID = os.getenv('REDDIT_CLIENT_ID')
    REDDIT_CLIENT_SECRET = os.getenv('REDDIT_CLIENT_SECRET')
    REDDIT_USER_AGENT = os.getenv('REDDIT_USER_AGENT', 'bottrading-sentiment:v1.0')
