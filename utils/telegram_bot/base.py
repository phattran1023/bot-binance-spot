"""
Base utilities for the Telegram bot functionality
"""
import logging
import threading
import queue
import datetime

logger = logging.getLogger(__name__)

def format_timestamp():
    """
    Returns a formatted timestamp string for messages
    """
    return datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")

class MessageWorker:
    """
    Worker class to handle message queue and sending
    """
    def __init__(self, bot, chat_ids):
        self.bot = bot
        self.chat_ids = chat_ids
        self.message_queue = queue.Queue()
        self.worker_thread = None
        self.stop_event = threading.Event()
        
    def start(self):
        """Start the worker thread"""
        self.worker_thread = threading.Thread(target=self._process_messages, daemon=True)
        self.worker_thread.start()
        
    def stop(self):
        """Stop the worker thread"""
        if self.worker_thread and self.worker_thread.is_alive():
            self.stop_event.set()
            self.worker_thread.join(timeout=5.0)
            
    def queue_message(self, message, chat_id=None):
        """Add a message to the queue"""
        self.message_queue.put((message, chat_id))
        return True
        
    def _process_messages(self):
        """Worker thread to process message queue"""
        while not self.stop_event.is_set():
            try:
                # Get message from queue with timeout
                message, chat_id = self.message_queue.get(timeout=1.0)
                
                # Send message to specific chat ID or all registered chat IDs
                if chat_id:
                    # Send to specific chat ID
                    try:
                        self.bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                    except Exception as e:
                        logger.error(f"Error sending Telegram message to {chat_id}: {e}")
                else:
                    # Send to all registered chat IDs
                    for cid in self.chat_ids():  # Using a function to always get the latest chat IDs
                        try:
                            self.bot.send_message(chat_id=cid, text=message, parse_mode='HTML')
                        except Exception as e:
                            logger.error(f"Error sending Telegram message to {cid}: {e}")
                
                # Mark task as completed
                self.message_queue.task_done()
            except queue.Empty:
                # Timeout expired, continue loop
                continue
            except Exception as e:
                logger.error(f"Error in Telegram message worker: {e}")