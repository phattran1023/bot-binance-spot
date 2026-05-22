import requests
from datetime import datetime, timedelta
import pandas as pd
from utils.logger import logger
from config.settings import Config

try:
    import nltk
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logger.warning("nltk khong duoc cai dat. Phan tich sentiment se bi gioi han.")

try:
    import tweepy
    TWEEPY_AVAILABLE = True
except ImportError:
    TWEEPY_AVAILABLE = False

try:
    import praw
    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False

class SentimentAnalyzer:
    """Phân tích cảm xúc thị trường từ nhiều nguồn dữ liệu"""
    
    def __init__(self):
        # Khởi tạo VADER sentiment analyzer
        nltk.download('vader_lexicon', quiet=True)
        self.sid = SentimentIntensityAnalyzer()
        self.last_update = None
        self.sentiment_cache = {}
        
        # Khởi tạo các API clients
        self._init_twitter_client()
        self._init_reddit_client()
        self._init_news_client()
    
    def _init_twitter_client(self):
        """Khởi tạo Twitter API client"""
        try:
            if hasattr(Config, 'TWITTER_API_KEY') and Config.TWITTER_API_KEY:
                auth = tweepy.OAuth1UserHandler(
                    Config.TWITTER_API_KEY, 
                    Config.TWITTER_API_SECRET,
                    Config.TWITTER_ACCESS_TOKEN, 
                    Config.TWITTER_ACCESS_SECRET
                )
                self.twitter_client = tweepy.API(auth)
                logger.info("Twitter API client đã được khởi tạo")
            else:
                self.twitter_client = None
                logger.warning("Twitter API chưa được cấu hình")
        except Exception as e:
            logger.error(f"Lỗi khởi tạo Twitter client: {e}")
            self.twitter_client = None
    
    def _init_reddit_client(self):
        """Khởi tạo Reddit API client"""
        try:
            if hasattr(Config, 'REDDIT_CLIENT_ID') and Config.REDDIT_CLIENT_ID:
                self.reddit_client = praw.Reddit(
                    client_id=Config.REDDIT_CLIENT_ID,
                    client_secret=Config.REDDIT_CLIENT_SECRET,
                    user_agent=Config.REDDIT_USER_AGENT
                )
                logger.info("Reddit API client đã được khởi tạo")
            else:
                self.reddit_client = None
                logger.warning("Reddit API chưa được cấu hình")
        except Exception as e:
            logger.error(f"Lỗi khởi tạo Reddit client: {e}")
            self.reddit_client = None
    
    def _init_news_client(self):
        """Khởi tạo News API client"""
        try:
            self.news_api_key = Config.NEWS_API_KEY if hasattr(Config, 'NEWS_API_KEY') else None
            if self.news_api_key:
                logger.info("News API client đã được khởi tạo")
            else:
                logger.warning("News API chưa được cấu hình")
        except Exception as e:
            logger.error(f"Lỗi khởi tạo News API client: {e}")
            self.news_api_key = None
            
    def _get_coin_name(self, symbol):
        """Ánh xạ mã tiền thành tên đầy đủ"""
        coin_names = {
            "BTC": "Bitcoin",
            "ETH": "Ethereum",
            "BNB": "Binance Coin",
            "SOL": "Solana",
            "ADA": "Cardano",
            "XRP": "Ripple",
            "DOT": "Polkadot",
            "DOGE": "Dogecoin",
            "SHIB": "Shiba Inu",
            "AVAX": "Avalanche",
            "MATIC": "Polygon",
            "LINK": "Chainlink",
            "UNI": "Uniswap",
            "ATOM": "Cosmos"
        }
        return coin_names.get(symbol, symbol)

    def analyze_twitter(self, symbol, lookback_hours=24):
        """Phân tích sentiment từ Twitter/X"""
        if not self.twitter_client:
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
            
        try:
            # Tạo từ khóa tìm kiếm
            search_query = f"#{symbol} OR ${symbol}"
            
            # Tìm kiếm tweets
            tweets = tweepy.Cursor(
                self.twitter_client.search_tweets,
                q=search_query,
                lang="en",
                result_type="recent",
                count=100,
                tweet_mode="extended"
            ).items(100)  # Giới hạn 100 tweets
            
            sentiment_scores = []
            
            for tweet in tweets:
                # Kiểm tra thời gian đăng
                tweet_time = tweet.created_at
                if datetime.now() - tweet_time > timedelta(hours=lookback_hours):
                    continue
                    
                # Phân tích văn bản tweet
                text = tweet.full_text
                sentiment = self.sid.polarity_scores(text)
                sentiment_scores.append(sentiment['compound'])
            
            # Tổng hợp kết quả
            if sentiment_scores:
                avg_score = sum(sentiment_scores) / len(sentiment_scores)
                positive = sum(1 for score in sentiment_scores if score > 0.05)
                negative = sum(1 for score in sentiment_scores if score < -0.05)
                neutral = sum(1 for score in sentiment_scores if -0.05 <= score <= 0.05)
                
                return {
                    'score': avg_score,
                    'count': len(sentiment_scores),
                    'positive': positive,
                    'negative': negative,
                    'neutral': neutral
                }
            else:
                logger.warning(f"Không tìm thấy tweets cho {symbol} trong {lookback_hours} giờ qua")
                return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích Twitter sentiment cho {symbol}: {e}")
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}

    def analyze_reddit(self, symbol, lookback_hours=24):
        """Phân tích sentiment từ Reddit"""
        if not self.reddit_client:
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
                        
        try:
            # Các subreddits liên quan đến tiền điện tử
            crypto_subreddits = [
                'CryptoCurrency', 'CryptoMarkets', 'Bitcoin',
                'SatoshiStreetBets', 'CryptoMoonShots'
            ]
            
            sentiment_scores = []
            now = datetime.now()
            
            for subreddit_name in crypto_subreddits:
                subreddit = self.reddit_client.subreddit(subreddit_name)
                
                # Tìm kiếm bài đăng
                search_results = subreddit.search(
                    f"{symbol}", 
                    sort="new", 
                    time_filter="day"
                )
                
                for post in search_results:
                    # Kiểm tra thời gian đăng
                    post_time = datetime.fromtimestamp(post.created_utc)
                    if now - post_time > timedelta(hours=lookback_hours):
                        continue
                    
                    # Phân tích tiêu đề
                    title_sentiment = self.sid.polarity_scores(post.title)
                    sentiment_scores.append(title_sentiment['compound'])
                    
                    # Phân tích nội dung
                    if post.selftext:
                        text_sentiment = self.sid.polarity_scores(post.selftext)
                        sentiment_scores.append(text_sentiment['compound'])
                    
                    # Lấy các bình luận hàng đầu
                    post.comments.replace_more(limit=0)  # Không lấy bình luận con
                    for comment in post.comments.list()[:20]:  # Lấy tối đa 20 bình luận
                        comment_sentiment = self.sid.polarity_scores(comment.body)
                        sentiment_scores.append(comment_sentiment['compound'])
            
            # Tổng hợp kết quả
            if sentiment_scores:
                avg_score = sum(sentiment_scores) / len(sentiment_scores)
                positive = sum(1 for score in sentiment_scores if score > 0.05)
                negative = sum(1 for score in sentiment_scores if score < -0.05)
                neutral = sum(1 for score in sentiment_scores if -0.05 <= score <= 0.05)
                
                return {
                    'score': avg_score,
                    'count': len(sentiment_scores),
                    'positive': positive,
                    'negative': negative,
                    'neutral': neutral
                }
            else:
                logger.warning(f"Không tìm thấy bài đăng Reddit cho {symbol} trong {lookback_hours} giờ qua")
                return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích Reddit sentiment cho {symbol}: {e}")
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}

    def analyze_news(self, symbol, lookback_hours=24):
        """Phân tích sentiment từ các trang tin tức"""
        if not self.news_api_key:
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
            
        try:
            # Tìm kiếm tin tức
            search_terms = f"{symbol} OR {self._get_coin_name(symbol)} cryptocurrency"
            from_date = (datetime.now() - timedelta(hours=lookback_hours)).strftime('%Y-%m-%d')
            
            # Sử dụng News API
            url = f"https://newsapi.org/v2/everything?q={search_terms}&from={from_date}&sortBy=publishedAt&apiKey={self.news_api_key}&language=en"
            
            response = requests.get(url)
            news_data = response.json()
            
            sentiment_scores = []
            
            if news_data.get('status') == 'ok':
                articles = news_data.get('articles', [])
                
                for article in articles:
                    # Phân tích tiêu đề
                    if article.get('title'):
                        title_sentiment = self.sid.polarity_scores(article['title'])
                        sentiment_scores.append(title_sentiment['compound'])
                    
                    # Phân tích mô tả
                    if article.get('description'):
                        desc_sentiment = self.sid.polarity_scores(article['description'])
                        sentiment_scores.append(desc_sentiment['compound'])
                    
                    # Phân tích nội dung
                    if article.get('content'):
                        content_sentiment = self.sid.polarity_scores(article['content'])
                        sentiment_scores.append(content_sentiment['compound'])
            
            # Tổng hợp kết quả
            if sentiment_scores:
                avg_score = sum(sentiment_scores) / len(sentiment_scores)
                positive = sum(1 for score in sentiment_scores if score > 0.05)
                negative = sum(1 for score in sentiment_scores if score < -0.05)
                neutral = sum(1 for score in sentiment_scores if -0.05 <= score <= 0.05)
                
                return {
                    'score': avg_score,
                    'count': len(sentiment_scores),
                    'positive': positive,
                    'negative': negative,
                    'neutral': neutral,
                    'articles_count': len(articles) if 'articles' in news_data else 0
                }
            else:
                logger.warning(f"Không tìm thấy tin tức cho {symbol} trong {lookback_hours} giờ qua")
                return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích News sentiment cho {symbol}: {e}")
            return {'score': 0, 'count': 0, 'positive': 0, 'negative': 0, 'neutral': 0}

    def get_symbol_sentiment(self, symbol, lookback_hours=24):
        """Lấy phân tích sentiment tổng hợp cho một mã tiền"""
        # Kiểm tra cache
        cache_key = f"{symbol}_{lookback_hours}"
        if cache_key in self.sentiment_cache:
            if datetime.now() - self.sentiment_cache[cache_key]['timestamp'] < timedelta(hours=1):
                return self.sentiment_cache[cache_key]['data']
        
        try:
            # Phân tích từ các nguồn khác nhau
            twitter_sentiment = self.analyze_twitter(symbol, lookback_hours)
            reddit_sentiment = self.analyze_reddit(symbol, lookback_hours)
            news_sentiment = self.analyze_news(symbol, lookback_hours)
            
            # Tổng hợp điểm sentiment từ tất cả nguồn
            total_count = (twitter_sentiment['count'] + reddit_sentiment['count'] + news_sentiment['count'])
            
            if total_count == 0:
                logger.warning(f"Không có dữ liệu sentiment cho {symbol}")
                return {
                    'score': 0,
                    'magnitude': 0,
                    'classification': 'neutral',
                    'source_count': 0,
                    'sources': {
                        'twitter': twitter_sentiment,
                        'reddit': reddit_sentiment,
                        'news': news_sentiment
                    }
                }
            
            # Tính trung bình có trọng số
            weighted_score = (
                twitter_sentiment['score'] * twitter_sentiment['count'] * 1.0 + 
                reddit_sentiment['score'] * reddit_sentiment['count'] * 1.2 +  # Reddit quan trọng hơn
                news_sentiment['score'] * news_sentiment['count'] * 1.5        # Tin tức quan trọng nhất
            ) / (
                twitter_sentiment['count'] * 1.0 + 
                reddit_sentiment['count'] * 1.2 + 
                news_sentiment['count'] * 1.5
            ) if total_count > 0 else 0
            
            # Tính độ lớn (magnitude)
            magnitude = abs(weighted_score) * min(1.0, total_count / 100)
            
            # Phân loại sentiment
            if weighted_score > 0.15:
                classification = 'positive'
            elif weighted_score < -0.15:
                classification = 'negative'
            else:
                classification = 'neutral'
            
            # Kết quả tổng hợp
            result = {
                'score': round(weighted_score, 4),
                'magnitude': round(magnitude, 4),
                'classification': classification,
                'source_count': total_count,
                'sources': {
                    'twitter': twitter_sentiment,
                    'reddit': reddit_sentiment,
                    'news': news_sentiment
                },
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Cập nhật cache
            self.sentiment_cache[cache_key] = {
                'timestamp': datetime.now(),
                'data': result
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Lỗi phân tích sentiment cho {symbol}: {e}")
            return {
                'score': 0,
                'magnitude': 0,
                'classification': 'neutral',
                'source_count': 0,
                'error': str(e)
            }