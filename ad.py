import os
import asyncio
import random
import string
import re
import json
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from bson.objectid import ObjectId

# ---- Third-party imports ----
import pymongo
from pymongo.errors import ConnectionFailure, OperationFailure
from cryptography.fernet import Fernet

from telethon import TelegramClient, functions, types
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError,
    FloodWaitError,
    UpdateAppToLoginError,
    PhoneNumberInvalidError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    SessionExpiredError,
    PasswordHashInvalidError
)

from pyrogram import Client as PyroClient, filters, idle
from pyrogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    InputMediaPhoto, ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from pyrogram.errors import UserNotParticipant, PeerIdInvalid, ChatWriteForbidden, FloodWait, MessageNotModified
from pyrogram.enums import ParseMode, ChatType


# ============================================================
#  CONFIGURATION (from config.py)
# ============================================================

# Telegram API Credentials
API_ID = 29090497              # <-- Set your API ID (int)
API_HASH = "febc7fd316c03acf02e6e8ed48f70b4c"          # <-- Set your API hash
BOT_TOKEN = "9288885732:AAF7cSJ884M_6miK_ARz2wG6viAhVwJaEFk"         # <-- Your bot token
LOGGER_BOT_TOKEN = "9178086471:AAFKJGFIUP7H1Mg0BfkmjoYWat8VSlX33UM"  # <-- Logger bot token
BOT_USERNAME = "lnxadbot"
BOT_NAME = "Lnx Ads"
LOGGER_BOT_USERNAME = "lnxlogbot"

# Admin Settings
ADMIN_ID = 8881258136
ADMIN_USERNAME = "swooply"
ADMIN_IDS = [8881258136]

# Image URLs (change these)
START_IMAGE = "https://i.ibb.co/s9jqcJnz/IMG-20260728-093824-239.jpg"
BROADCAST_IMAGE = "https://i.ibb.co/s9jqcJnz/IMG-20260728-093824-239.jpg"
FORCE_JOIN_IMAGE = "https://i.ibb.co/s9jqcJnz/IMG-20260728-093824-239.jpg"

# Force Join Settings
ENABLE_FORCE_JOIN = True
MUST_JOIN_CHANNEL_ID = -1003803842795
MUSTJOIN_GROUP_ID = -1003891266121
MUST_JOIN_CHANNEL_URL = "https://t.me/teamlnx05"
MUSTJOIN_GROUP_URL = "https://t.me/lnxchatz"

# Channel and Group IDs
SETUP_GROUP_ID = -1002945751584
TECH_LOG_CHANNEL_ID = -1002945751584
GROUP_ID = -1002221607042

# External Links
PRIVACY_POLICY_URL = "https://t.me/teamlnx05"
SUPPORT_GROUP_URL = "https://t.me/lnxchatz"
UPDATES_CHANNEL_URL = "https://t.me/teamlnx05"
GUIDE_URL = "https://t.me/teamlnx05"
PRIVATE_CHANNEL_INVITE = "https://t.me/teamlnx09"

# Encryption Key (keep this or let the bot generate one)
ENCRYPTION_KEY = "RnVa0xtPfK1pm3qu_POAvFI9qkSyISKFShE37_JSQ2w="

# Database Configuration
MONGO_URI = "mongodb+srv://novaportalcpr_db_user:CkcxfyAYnp8jiCMP@cluster0.55xainl.mongodb.net/"  # <-- Put your MongoDB URI here!
DB_NAME = "luisdb"

# Broadcast Settings
DEFAULT_DELAY = 600
MIN_DELAY = 60
MAX_DELAY = 86400

# OTP Settings
OTP_LENGTH = 5
OTP_EXPIRY = 300

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FILE = "logs/lnxAds.log"

# Feature Toggles
ENABLE_FORCE_JOIN = True
ENABLE_OTP_VERIFICATION = True
ENABLE_BROADCASTING = True
ENABLE_ANALYTICS = True

# Success/Error Messages
SUCCESS_MESSAGES = {
    "account_added": "Account added successfully!",
    "otp_sent": "OTP sent to your phone number!",
    "broadcast_started": "Broadcast started successfully!",
    "broadcast_completed": "Broadcast completed successfully!",
    "accounts_deleted": "All accounts deleted successfully!"
}
ERROR_MESSAGES = {
    "account_limit": "You've reached your account limit of 5! Get higher limit contact @ceobitco",
    "invalid_phone": "Invalid phone number format! Use +1234567890",
    "otp_expired": "OTP has expired. Please restart hosting.",
    "invalid_otp": "Invalid OTP. Please try again.",
    "login_failed": "Failed to login to Telegram account!",
    "no_groups": "No groups found in your account!",
    "no_messages": "No messages found in Saved Messages!",
    "broadcast_limit": "Daily broadcast limit reached! Get higher limit contact @ceobitco",
    "unauthorized": "You are not authorized to perform this action!",
    "force_join_required": "Join required channels to access this feature!"
}

SESSION_STORAGE_PATH = "sessions/"


# ============================================================
#  LOGGING SETUP
# ============================================================

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/lnxAds.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
#  UTILITY FUNCTIONS (from utils.py)
# ============================================================

def validate_phone_number(phone: str) -> bool:
    """Validate phone number format"""
    cleaned = re.sub(r'[^\d+]', '', phone)
    pattern = r'^\+\d{10,15}$'
    return bool(re.match(pattern, cleaned))

def generate_progress_bar(completed: int, total: int, length: int = 10) -> str:
    """Generate visual progress bar"""
    if total == 0:
        return "▓" * length + " 0%"
    percentage = (completed / total) * 100
    filled = int((completed / total) * length)
    bar = "▓" * filled + "░" * (length - filled)
    return f"{bar} {percentage:.1f}%"

def format_duration(td: timedelta) -> str:
    """Format timedelta to human readable string"""
    total_seconds = int(td.total_seconds())
    if total_seconds < 60:
        return f"{total_seconds}s"
    elif total_seconds < 3600:
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes}m {seconds}s"
    else:
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}h {minutes}m"

def validate_delay(delay_str: str) -> tuple:
    try:
        delay = int(delay_str)
        if delay < 10 or delay > 600:
            return False, 0
        return True, delay
    except ValueError:
        return False, 0

def calculate_success_rate(sent: int, failed: int) -> float:
    total = sent + failed
    if total == 0:
        return 0.0
    return (sent / total) * 100

def format_broadcast_summary(sent: int, failed: int, duration: timedelta) -> str:
    total = sent + failed
    success_rate = (sent / total * 100) if total > 0 else 0
    return (
        f"📊 <blockquote><b>BROADCAST SUMMARY</b></blockquote>\n\n"
        f"<blockquote>✅ <b>Sent:</b> {sent:,}</blockquote>\n"
        f"<blockquote>❌ <b>Failed:</b> {failed:,}</blockquote>\n"
        f"<blockquote>📈 <b>Success Rate:</b> {success_rate:.1f}%</blockquote>\n"
        f"<blockquote>⏰ <b>Duration:</b> {format_duration(duration)}</blockquote>\n"
        f"<blockquote>🎯 <b>Performance:</b> {generate_progress_bar(sent, total)}</blockquote>"
    )

def create_analytics_summary(analytics: Dict) -> str:
    total_sent = analytics.get('total_sent', 0)
    total_failed = analytics.get('total_failed', 0)
    success_rate = calculate_success_rate(total_sent, total_failed)
    return (
        f"📊 <blockquote><b>PERFORMANCE ANALYTICS</b></blockquote>\n\n"
        f"<blockquote>📈 <b>Broadcasts:</b> {analytics.get('total_broadcasts', 0):,}</blockquote>\n"
        f"<blockquote>✅ <b>Sent:</b> {total_sent:,}</blockquote>\n"
        f"<blockquote>❌ <b>Failed:</b> {total_failed:,}</blockquote>\n"
        f"<blockquote>🎯 <b>Success Rate:</b> {success_rate:.1f}%</blockquote>\n"
        f"<blockquote>📱 <b>Accounts:</b> {analytics.get('total_accounts', 0)}</blockquote>"
    )

def format_error_message(error_type: str, context: str = "") -> str:
    base_message = ERROR_MESSAGES.get(error_type, "❌ An error occurred")
    if context:
        return f"{base_message}\n\n<blockquote>🔍 <b>Context:</b> {context}</blockquote>"
    return base_message

def format_success_message(success_type: str, context: str = "") -> str:
    base_message = SUCCESS_MESSAGES.get(success_type, "✅ Operation successful")
    if context:
        return f"{base_message}\n\n<blockquote>📋 <b>Details:</b> {context}</blockquote>"
    return base_message

def kb(buttons: List[List[Any]]) -> InlineKeyboardMarkup:
    """Create inline keyboard from button list (supports dict or button objects)"""
    keyboard = []
    for row in buttons:
        row_buttons = []
        for button in row:
            if isinstance(button, dict):
                if 'url' in button:
                    row_buttons.append(InlineKeyboardButton(button['text'], url=button['url']))
                else:
                    row_buttons.append(InlineKeyboardButton(button['text'], callback_data=button['callback_data']))
            else:
                row_buttons.append(button)
        keyboard.append(row_buttons)
    return InlineKeyboardMarkup(keyboard)


# ============================================================
#  DATABASE CLASS (from database.py)
# ============================================================

class EnhancedDatabaseManager:
    def __init__(self):
        self.client = None
        self.db = None
        self._init_db()
        self._load_persistent_globals()

    def _init_db(self):
        max_retries = 3
        retry_delay = 1
        for attempt in range(max_retries):
            try:
                self.client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
                self.client.admin.command('ping')
                self.db = self.client[DB_NAME]
                logger.info("MongoDB initialized successfully")

                def ensure_index(collection, key, **kwargs):
                    index_key = key if isinstance(key, list) else [(key, pymongo.ASCENDING)]
                    index_name = "_".join(f"{k}_{v}" for k, v in index_key)
                    index_retry_delay = 1
                    for index_attempt in range(3):
                        try:
                            existing_indexes = collection.index_information()
                            if index_name in existing_indexes:
                                existing_unique = existing_indexes[index_name].get('unique', False)
                                desired_unique = kwargs.get('unique', False)
                                if existing_unique != desired_unique:
                                    collection.drop_index(index_name)
                                    logger.info(f"Dropped conflicting index {index_name} on {collection.name}")
                                else:
                                    logger.info(f"Index {index_name} on {collection.name} already exists with correct specs")
                                    return
                            collection.create_index(key, name=index_name, **kwargs)
                            logger.info(f"Created index {index_name} on {collection.name}")
                            return
                        except OperationFailure as e:
                            logger.error(f"Failed to create index {index_name} on {collection.name} (attempt {index_attempt + 1}): {e}")
                            if index_attempt < 2:
                                time.sleep(index_retry_delay)
                                index_retry_delay *= 2
                            else:
                                raise

                ensure_index(self.db.users, "user_id", unique=True)
                ensure_index(self.db.accounts, [("user_id", pymongo.ASCENDING), ("phone_number", pymongo.ASCENDING)])
                ensure_index(self.db.ad_messages, "user_id")
                ensure_index(self.db.ad_delays, "user_id", unique=True)
                ensure_index(self.db.broadcast_states, "user_id", unique=True)
                ensure_index(self.db.target_groups, [("user_id", pymongo.ASCENDING), ("group_id", pymongo.ASCENDING)])
                ensure_index(self.db.analytics, "user_id", unique=True)
                ensure_index(self.db.broadcast_logs, "user_id")
                ensure_index(self.db.broadcast_activity, "user_id")
                ensure_index(self.db.temp_data, [("user_id", pymongo.ASCENDING), ("key", pymongo.ASCENDING)], unique=True)
                ensure_index(self.db.logger_status, "user_id", unique=True)
                ensure_index(self.db.logger_failures, "user_id")
                return
            except ConnectionFailure as e:
                logger.error(f"MongoDB connection attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    logger.error(f"Max retries reached for MongoDB connection. Check MONGO_URI in config.py.")
                    raise
            except OperationFailure as e:
                logger.error(f"Failed to initialize MongoDB: {e}. Ensure MONGO_URI credentials and database name are correct.")
                raise
            except Exception as e:
                logger.error(f"Unexpected error during MongoDB init: {e}")
                raise

    def _load_persistent_globals(self):
        try:
            ad_msgs = self.db.ad_messages.find({}, {"user_id": 1, "message": 1})
            for doc in ad_msgs:
                logger.info(f"Loaded ad msg for {doc['user_id']}")
            delays = self.db.ad_delays.find({}, {"user_id": 1, "delay": 1})
            for doc in delays:
                logger.info(f"Loaded delay {doc['delay']}s for {doc['user_id']}")
            states = self.db.broadcast_states.find({}, {"user_id": 1, "paused": 1, "running": 1})
            for doc in states:
                logger.info(f"Loaded broadcast state for {doc['user_id']}: running={doc.get('running', False)}")
            logger_statuses = self.db.logger_status.find({}, {"user_id": 1, "is_active": 1})
            for doc in logger_statuses:
                logger.info(f"Loaded logger status for {doc['user_id']}: is_active={doc.get('is_active', False)}")
        except Exception as e:
            logger.error(f"Failed to load persistent globals: {e}")

    def create_user(self, user_id, username, first_name):
        try:
            self.db.users.update_one(
                {"user_id": user_id},
                {
                    "$set": {
                        "username": username or "Unknown",
                        "first_name": first_name or "User",
                        "last_interaction": datetime.now()
                    },
                    "$setOnInsert": {
                        "created_at": datetime.now(),
                        "accounts_limit": 5,
                        "has_joined_vouch": False,
                        "state": "",
                        "user_id": user_id
                    }
                },
                upsert=True
            )
            logger.info(f"User created/updated: {user_id}")
        except Exception as e:
            logger.error(f"Failed to create user {user_id}: {e}")
            raise

    def get_user(self, user_id):
        try:
            return self.db.users.find_one({"user_id": user_id})
        except Exception as e:
            logger.error(f"Failed to get user {user_id}: {e}")
            return None

    def update_user_last_interaction(self, user_id):
        try:
            self.db.users.update_one(
                {"user_id": user_id},
                {"$set": {"last_interaction": datetime.now()}}
            )
        except Exception as e:
            logger.error(f"Failed to update last interaction for {user_id}: {e}")
            raise

    def has_vouch_sent(self, user_id):
        try:
            user = self.db.users.find_one({"user_id": user_id}, {"has_joined_vouch": 1})
            return user.get("has_joined_vouch", False) if user else False
        except Exception as e:
            logger.error(f"Failed to check vouch status for {user_id}: {e}")
            return False

    def set_vouch_sent(self, user_id):
        try:
            self.db.users.update_one(
                {"user_id": user_id},
                {"$set": {"has_joined_vouch": True}}
            )
            logger.info(f"Vouch marked as sent for {user_id}")
        except Exception as e:
            logger.error(f"Failed to set vouch sent for {user_id}: {e}")
            raise

    def get_user_accounts(self, user_id):
        try:
            return list(self.db.accounts.find({"user_id": user_id}))
        except Exception as e:
            logger.error(f"Failed to get accounts for {user_id}: {e}")
            return []

    def get_user_accounts_count(self, user_id):
        try:
            return self.db.accounts.count_documents({"user_id": user_id})
        except Exception as e:
            logger.error(f"Failed to count accounts for {user_id}: {e}")
            return 0

    def add_user_account(self, user_id, phone_number, session_string, **kwargs):
        try:
            user = self.get_user(user_id)
            if not user:
                logger.warning(f"User {user_id} not found")
                return False
            accounts_count = self.get_user_accounts_count(user_id)
            limit = user.get("accounts_limit", 5)
            if isinstance(limit, str) and limit.lower() == "unlimited":
                limit = 999
            else:
                try:
                    limit = int(limit)
                except (TypeError, ValueError):
                    logger.error(f"Invalid accounts_limit for user {user_id}: {limit}. Defaulting to 5")
                    limit = 5
            if accounts_count >= limit:
                logger.warning(f"Account limit exceeded for {user_id}: {accounts_count}/{limit}")
                return False
            first_name = kwargs.get('first_name', '')
            last_name = kwargs.get('last_name', '')
            self.db.accounts.insert_one({
                "user_id": user_id,
                "phone_number": phone_number,
                "session_string": session_string,
                "first_name": first_name,
                "last_name": last_name,
                "is_active": True,
                "created_at": datetime.now()
            })
            logger.info(f"Account added for user {user_id}: {phone_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to add account for {user_id}: {e}")
            return False

    def delete_user_account(self, user_id, account_id):
        try:
            result = self.db.accounts.delete_one({"user_id": user_id, "_id": ObjectId(account_id)})
            if result.deleted_count > 0:
                logger.info(f"Account {account_id} deleted for user {user_id}")
                return True
            else:
                logger.warning(f"No account found with ID {account_id} for user {user_id}")
                return False
        except Exception as e:
            logger.error(f"Failed to delete account {account_id} for user {user_id}: {e}")
            raise

    def delete_all_user_accounts(self, user_id):
        try:
            result = self.db.accounts.delete_many({"user_id": user_id})
            deleted_count = result.deleted_count
            logger.info(f"Deleted {deleted_count} accounts for user {user_id}")
            return deleted_count
        except Exception as e:
            logger.error(f"Failed to delete all accounts for {user_id}: {e}")
            raise

    def deactivate_account(self, account_id):
        try:
            self.db.accounts.update_one(
                {"_id": ObjectId(account_id)},
                {"$set": {"is_active": False, "updated_at": datetime.now()}}
            )
            logger.info(f"Deactivated account {account_id}")
        except Exception as e:
            logger.error(f"Failed to deactivate account {account_id}: {e}")
            raise

    def get_user_ad_messages(self, user_id):
        try:
            return list(self.db.ad_messages.find({"user_id": user_id}, sort=[("created_at", -1)]))
        except Exception as e:
            logger.error(f"Failed to get ad messages for {user_id}: {e}")
            return []

    def add_user_ad_message(self, user_id, message, created_at):
        try:
            self.db.ad_messages.update_one(
                {"user_id": user_id},
                {"$set": {"message": message, "created_at": created_at, "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Ad message added for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to add ad message for {user_id}: {e}")
            raise

    def get_user_ad_delay(self, user_id):
        try:
            doc = self.db.ad_delays.find_one({"user_id": user_id}, {"delay": 1})
            return doc.get("delay", 300) if doc else 300
        except Exception as e:
            logger.error(f"Failed to get ad delay for {user_id}: {e}")
            return 300

    def set_user_ad_delay(self, user_id, delay):
        try:
            self.db.ad_delays.update_one(
                {"user_id": user_id},
                {"$set": {"delay": delay, "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Ad delay set for {user_id}: {delay}s")
        except Exception as e:
            logger.error(f"Failed to set ad delay for {user_id}: {e}")
            raise

    def get_broadcast_state(self, user_id):
        try:
            doc = self.db.broadcast_states.find_one({"user_id": user_id}, {"running": 1, "paused": 1})
            return doc if doc else {"running": False, "paused": False}
        except Exception as e:
            logger.error(f"Failed to get broadcast state for {user_id}: {e}")
            return {"running": False, "paused": False}

    def set_broadcast_state(self, user_id, running=False, paused=False):
        try:
            self.db.broadcast_states.update_one(
                {"user_id": user_id},
                {"$set": {"running": running, "paused": paused, "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Broadcast state updated for {user_id}: running={running}, paused={paused}")
        except Exception as e:
            logger.error(f"Failed to set broadcast state for {user_id}: {e}")
            raise

    def increment_broadcast_cycle(self, user_id):
        try:
            self.db.analytics.update_one(
                {"user_id": user_id},
                {
                    "$inc": {"total_cycles": 1},
                    "$set": {"updated_at": datetime.now()}
                },
                upsert=True
            )
            logger.info(f"Incremented broadcast cycle for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to increment broadcast cycle for {user_id}: {e}")
            raise

    def get_target_groups(self, user_id):
        try:
            return list(self.db.target_groups.find({"user_id": user_id}))
        except Exception as e:
            logger.error(f"Failed to get target groups for {user_id}: {e}")
            return []

    def add_target_group(self, user_id, group_id, group_name):
        try:
            self.db.target_groups.update_one(
                {"user_id": user_id, "group_id": group_id},
                {
                    "$set": {
                        "group_name": group_name,
                        "created_at": datetime.now(),
                        "updated_at": datetime.now()
                    }
                },
                upsert=True
            )
            logger.info(f"Target group {group_name} added for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to add target group for {user_id}: {e}")
            raise

    def get_user_analytics(self, user_id):
        try:
            stats = self.db.analytics.find_one({"user_id": user_id})
            return stats if stats else {
                "total_broadcasts": 0,
                "total_sent": 0,
                "total_failed": 0,
                "total_cycles": 0,
                "vouch_successes": 0,
                "vouch_failures": 0
            }
        except Exception as e:
            logger.error(f"Failed to get analytics for {user_id}: {e}")
            return {
                "total_broadcasts": 0,
                "total_sent": 0,
                "total_failed": 0,
                "total_cycles": 0,
                "vouch_successes": 0,
                "vouch_failures": 0
            }

    def increment_broadcast_stats(self, user_id, success, group_id=None, account_id=None):
        try:
            update = {
                "$inc": {
                    "total_sent" if success else "total_failed": 1,
                    "total_broadcasts": 1
                },
                "$set": {"updated_at": datetime.now()}
            }
            if group_id:
                update["$inc"][f"groups.{group_id}.sent" if success else f"groups.{group_id}.failed"] = 1
            if account_id:
                update["$inc"][f"accounts.{account_id}.sent" if success else f"accounts.{account_id}.failed"] = 1
            self.db.analytics.update_one(
                {"user_id": user_id},
                update,
                upsert=True
            )
            logger.info(f"Updated broadcast stats for user {user_id}: {'success' if success else 'failure'}")
        except Exception as e:
            logger.error(f"Failed to update broadcast stats for {user_id}: {e}")
            raise

    def increment_vouch_success(self, channel_id):
        try:
            self.db.analytics.update_one(
                {"channel_id": channel_id},
                {
                    "$inc": {"vouch_successes": 1},
                    "$set": {"updated_at": datetime.now()}
                },
                upsert=True
            )
            logger.info(f"Incremented vouch success for channel {channel_id}")
        except Exception as e:
            logger.error(f"Failed to increment vouch success for {channel_id}: {e}")
            raise

    def increment_vouch_failure(self, channel_id, error):
        try:
            self.db.analytics.update_one(
                {"channel_id": channel_id},
                {
                    "$inc": {"vouch_failures": 1},
                    "$set": {"updated_at": datetime.now(), "last_error": str(error)}
                },
                upsert=True
            )
            logger.info(f"Incremented vouch failure for channel {channel_id}: {error}")
        except Exception as e:
            logger.error(f"Failed to increment vouch failure for {channel_id}: {e}")
            raise

    def log_broadcast(self, user_id, message, accounts_count, groups_count, sent_count, failed_count, status):
        try:
            self.db.broadcast_logs.insert_one({
                "user_id": user_id,
                "message": message,
                "accounts_count": accounts_count,
                "groups_count": groups_count,
                "sent_count": sent_count,
                "failed_count": failed_count,
                "status": status,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            })
            logger.info(f"Broadcast logged for user {user_id}: {status}")
        except Exception as e:
            logger.error(f"Failed to log broadcast for {user_id}: {e}")
            raise

    def update_broadcast_log(self, user_id, sent_count, failed_count, status):
        try:
            self.db.broadcast_logs.update_one(
                {"user_id": user_id, "status": "running"},
                {
                    "$set": {
                        "sent_count": sent_count,
                        "failed_count": failed_count,
                        "status": status,
                        "updated_at": datetime.now()
                    }
                }
            )
            logger.info(f"Broadcast log updated for user {user_id}: {status}")
        except Exception as e:
            logger.error(f"Failed to update broadcast log for {user_id}: {e}")
            raise

    def log_broadcast_activity(self, user_id, sent_count, failed_count):
        try:
            self.db.broadcast_activity.insert_one({
                "user_id": user_id,
                "sent_count": sent_count,
                "failed_count": failed_count,
                "timestamp": datetime.now()
            })
            logger.info(f"Broadcast activity logged for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to log broadcast activity for {user_id}: {e}")
            raise

    def get_all_users(self, page=0, limit=0):
        try:
            if limit == 0:
                return list(self.db.users.find({}))
            skip = page * limit
            return list(self.db.users.find({}).skip(skip).limit(limit))
        except Exception as e:
            logger.error(f"Failed to get all users: {e}")
            return []

    def get_admin_stats(self):
        try:
            total_users = self.db.users.count_documents({})
            logger.info(f"Total users fetched: {total_users}")
            total_accounts = self.db.accounts.count_documents({})
            logger.info(f"Total accounts fetched: {total_accounts}")

            analytics_pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_sent": {"$sum": "$total_sent"},
                        "total_failed": {"$sum": "$total_failed"},
                        "total_broadcasts": {"$sum": "$total_broadcasts"}
                    }
                }
            ]
            analytics_result = list(self.db.analytics.aggregate(analytics_pipeline))
            analytics_stats = analytics_result[0] if analytics_result else {
                "total_sent": 0,
                "total_failed": 0,
                "total_broadcasts": 0
            }
            logger.info(f"Analytics stats: {analytics_stats}")

            vouch_pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "vouch_successes": {"$sum": "$vouch_successes"},
                        "vouch_failures": {"$sum": "$vouch_failures"}
                    }
                }
            ]
            vouch_result = list(self.db.analytics.aggregate(vouch_pipeline))
            vouch_stats = vouch_result[0] if vouch_result else {
                "vouch_successes": 0,
                "vouch_failures": 0
            }
            logger.info(f"Vouch stats: {vouch_stats}")

            active_logger_users = self.db.logger_status.count_documents({"is_active": True})
            logger.info(f"Active logger users: {active_logger_users}")

            return {
                "total_users": total_users,
                "total_forwards": analytics_stats["total_sent"],
                "total_accounts": total_accounts,
                "active_logger_users": active_logger_users,
                "vouch_successes": vouch_stats["vouch_successes"],
                "vouch_failures": vouch_stats["vouch_failures"],
                "total_broadcasts": analytics_stats["total_broadcasts"],
                "total_failed": analytics_stats["total_failed"]
            }
        except Exception as e:
            logger.error(f"Failed to get admin stats: {e}")
            return {
                "total_users": 0,
                "total_forwards": 0,
                "total_accounts": 0,
                "active_logger_users": 0,
                "vouch_successes": 0,
                "vouch_failures": 0,
                "total_broadcasts": 0,
                "total_failed": 0
            }

    def set_user_state(self, user_id, state):
        try:
            self.db.users.update_one(
                {"user_id": user_id},
                {"$set": {"state": state, "updated_at": datetime.now()}}
            )
            logger.info(f"Set user state for {user_id}: {state}")
        except Exception as e:
            logger.error(f"Failed to set user state for {user_id}: {e}")
            raise

    def get_user_state(self, user_id):
        try:
            user = self.db.users.find_one({"user_id": user_id}, {"state": 1})
            return user.get("state", "") if user else ""
        except Exception as e:
            logger.error(f"Failed to get user state for {user_id}: {e}")
            return ""

    def set_temp_data(self, user_id, data):
        try:
            self.db.temp_data.update_one(
                {"user_id": user_id, "key": "session"},
                {"$set": {"value": data, "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Set temp data for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to set temp data for user {user_id}: {e}")
            raise

    def get_temp_data(self, user_id):
        try:
            doc = self.db.temp_data.find_one({"user_id": user_id, "key": "session"}, {"value": 1})
            return doc.get("value") if doc else None
        except Exception as e:
            logger.error(f"Failed to get temp data for user {user_id}: {e}")
            return None

    def set_user_temp_data(self, user_id, key, value):
        try:
            self.db.temp_data.update_one(
                {"user_id": user_id, "key": key},
                {"$set": {"value": json.dumps(value), "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Set temp data for user {user_id}, key: {key}")
        except Exception as e:
            logger.error(f"Failed to set temp data for user {user_id}, key: {key}: {e}")
            raise

    def get_user_temp_data(self, user_id, key):
        try:
            doc = self.db.temp_data.find_one({"user_id": user_id, "key": key}, {"value": 1})
            return json.loads(doc.get("value")) if doc and doc.get("value") else None
        except Exception as e:
            logger.error(f"Failed to get temp data for user {user_id}, key: {key}: {e}")
            return None

    def set_logger_status(self, user_id, is_active=True):
        try:
            self.db.logger_status.update_one(
                {"user_id": user_id},
                {"$set": {"is_active": is_active, "updated_at": datetime.now()}},
                upsert=True
            )
            logger.info(f"Logger status set for {user_id}: is_active={is_active}")
        except Exception as e:
            logger.error(f"Failed to set logger status for {user_id}: {e}")
            raise

    def get_logger_status(self, user_id):
        try:
            doc = self.db.logger_status.find_one({"user_id": user_id}, {"is_active": 1})
            return doc.get("is_active", False) if doc else False
        except Exception as e:
            logger.error(f"Failed to get logger status for {user_id}: {e}")
            return False

    def log_logger_failure(self, user_id, error):
        try:
            self.db.logger_failures.insert_one({
                "user_id": user_id,
                "error": str(error),
                "timestamp": datetime.now()
            })
            logger.info(f"Logged logger failure for user {user_id}: {error}")
        except Exception as e:
            logger.error(f"Failed to log logger failure for {user_id}: {e}")
            raise

    def get_logger_failures(self, user_id):
        try:
            return list(self.db.logger_failures.find({"user_id": user_id}))
        except Exception as e:
            logger.error(f"Failed to get logger failures for {user_id}: {e}")
            return []

    def close(self):
        try:
            if self.client:
                self.client.close()
                logger.info("MongoDB connection closed")
        except Exception as e:
            logger.error(f"Failed to close MongoDB connection: {e}")
            raise


# ============================================================
#  MAIN BOT CODE (from main.py)
# ============================================================

print("Lɴx Aᴅs Bᴏᴛ Sᴛᴀʀᴛᴇᴅ . 🚀")

DESIRED_BIO = "Aᴜᴛᴏᴍᴀᴛᴇᴅ Aᴅs Vɪᴀ @lnxadbot | Pᴏᴡᴇʀᴇᴅ Bʏ: @teamlnx05 | @lnxchatz"
NAME_SUFFIX = "•via @lnxadbot"

# Encryption key handling
KEY_FILE = 'encryption.key'
if not ENCRYPTION_KEY:
    logger.warning("No ENCRYPTION_KEY in config. Loading or generating from file.")
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, 'r') as f:
            ENCRYPTION_KEY = f.read().strip()
    else:
        ENCRYPTION_KEY = Fernet.generate_key().decode()
        with open(KEY_FILE, 'w') as f:
            f.write(ENCRYPTION_KEY)
        logger.info("Generated and saved new encryption key to encryption.key")
else:
    with open(KEY_FILE, 'w') as f:
        f.write(ENCRYPTION_KEY)
    logger.info("Using ENCRYPTION_KEY from config and saved to file.")

cipher_suite = Fernet(ENCRYPTION_KEY.encode())

# Initialize database
try:
    db = EnhancedDatabaseManager()
except Exception as e:
    logger.error(f"Failed to initialize database: {e}. Exiting.")
    print("Bot failed to start due to database error. Check logs/lnxAds.log for details.")
    exit(1)

# Admin check
ALLOWED_BD_IDS = [ADMIN_ID]

def is_owner(uid):
    return uid in ALLOWED_BD_IDS

# Initialize Pyrogram clients
pyro = PyroClient("lnxad", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
logger_client = PyroClient("logger_bot", api_id=API_ID, api_hash=API_HASH, bot_token=LOGGER_BOT_TOKEN)

# In-memory storage for broadcast tasks
user_tasks = {}

# ---- Helper functions ----
async def send_dm_log(user_id, log_message):
    if not db.get_logger_status(user_id):
        logger.info(f"User {user_id} has not started logger bot. Skipping DM log.")
        return
    try:
        await logger_client.resolve_peer(user_id)
        await logger_client.send_message(user_id, log_message, parse_mode=ParseMode.HTML)
        logger.info(f"DM log sent to {user_id}: {log_message[:50]}...")
    except PeerIdInvalid:
        logger.error(f"DM log failed for {user_id}: Peer not found. User must start logger bot.")
        db.log_logger_failure(user_id, "PeerIdInvalid: User must start logger bot")
        try:
            await pyro.send_message(
                user_id,
                "<b>⚠️ Logger bot not started!</b>\n\n"
                f"Please start @{LOGGER_BOT_USERNAME} to receive broadcast logs. 🌟",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Start Logger Bot 📩", url=f"https://t.me/{LOGGER_BOT_USERNAME.lstrip('@')}")]])
            )
        except Exception as e:
            logger.error(f"Failed to notify user {user_id} to start logger bot: {e}")
    except Exception as e:
        logger.error(f"DM log failed for {user_id}: {e} - Message: {log_message[:50]}...")
        db.log_logger_failure(user_id, str(e))

@logger_client.on_message(filters.command(["start"]))
async def logger_start(client, m):
    uid = m.from_user.id
    username = m.from_user.username or "Unknown"
    first_name = m.from_user.first_name or "User"
    db.create_user(uid, username, first_name)
    if is_owner(uid):
        db.db.users.update_one({"user_id": uid}, {"$set": {"accounts_limit": "unlimited"}})
    db.set_logger_status(uid, is_active=True)
    await m.reply(
        f"<b>╰_╯Welcome to Lnx Logger Bot! </b>\n\n"
        f"Logs for your ad broadcasts will be sent here.\n"
        f"Start the main bot (@{BOT_USERNAME.lstrip('@')}) to begin broadcasting! 🌟",
        parse_mode=ParseMode.HTML
    )
    logger.info(f"Logger bot started by user {uid}")

async def is_joined(client, uid, chat_id):
    max_retries = 3
    retry_delay = 2
    for attempt in range(max_retries):
        try:
            logger.info(f"Checking membership for user {uid} in chat_id {chat_id} (Attempt {attempt + 1})")
            await client.get_chat_member(chat_id, uid)
            logger.info(f"User {uid} is a member of chat_id {chat_id}")
            return True
        except UserNotParticipant:
            logger.info(f"User {uid} is not a member of chat_id {chat_id}")
            return False
        except Exception as e:
            logger.error(f"Attempt {attempt + 1}: Failed to check join status for {uid} in chat_id {chat_id}: {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)
                retry_delay *= 2
                continue
            logger.error(f"All retries failed for user {uid} in chat_id {chat_id}: {e}")
            return False
    return False

async def is_joined_all(client, uid):
    channel_joined = await is_joined(client, uid, MUST_JOIN_CHANNEL_ID)
    await asyncio.sleep(0.5)
    group_joined = await is_joined(client, uid, MUSTJOIN_GROUP_ID)
    logger.info(f"User {uid} - Channel ({MUST_JOIN_CHANNEL_ID}) joined: {channel_joined}, Group ({MUSTJOIN_GROUP_ID}) joined: {group_joined}")
    return channel_joined and group_joined

async def validate_session(session_str):
    try:
        tg_client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
        await tg_client.connect()
        is_valid = await tg_client.is_user_authorized()
        await tg_client.disconnect()
        return is_valid
    except Exception as e:
        logger.error(f"Session validation failed: {e}")
        return False

async def stop_broadcast_task(uid):
    state = db.get_broadcast_state(uid)
    running = state.get("running", False)
    if not running:
        logger.info(f"No broadcast running for user {uid}")
        return False

    if uid in user_tasks:
        task = user_tasks[uid]
        try:
            task.cancel()
            await task
            logger.info(f"Cancelled broadcast task for {uid}")
        except asyncio.CancelledError:
            logger.info(f"Broadcast task for {uid} was cancelled successfully")
        except Exception as e:
            logger.error(f"Failed to cancel broadcast task for {uid}: {e}")
        finally:
            del user_tasks[uid]

    db.set_broadcast_state(uid, running=False)
    return True

async def run_broadcast(client, uid):
    try:
        sent_count = 0
        failed_count = 0
        cycle_count = 0
        msg = db.get_user_ad_messages(uid)
        msg = msg[0]["message"] if msg else None
        if not msg:
            await client.send_message(uid, "╰_╯Baka! No ad message set! ", parse_mode=ParseMode.HTML)
            return
        delay = db.get_user_ad_delay(uid)
        accounts = db.get_user_accounts(uid)
        target_groups = db.get_target_groups(uid)
        group_ids = [g['group_id'] for g in target_groups] if target_groups else None
        group_cache = {}
        clients = {}
        error_summary = []

        skip_group_ids = [MUSTJOIN_GROUP_ID]

        for acc in accounts:
            try:
                session_str = cipher_suite.decrypt(acc['session_string'].encode()).decode()
                if not await validate_session(session_str):
                    db.deactivate_account(acc['_id'])
                    logger.warning(f"Deactivated invalid session for {acc['phone_number']}")
                    continue
                tg_client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
                await tg_client.start()

                cached_groups = []
                async for dialog in tg_client.iter_dialogs(limit=None):
                    if dialog.is_group and (not group_ids or dialog.id in group_ids):
                        if dialog.id in skip_group_ids:
                            logger.info(f"Skipping protected group {dialog.name} ({dialog.id}) for account {acc['phone_number']}")
                            continue
                        cached_groups.append((dialog.id, dialog.name))
                group_cache[acc['_id']] = cached_groups

                me = await tg_client.get_me()
                about = getattr(me, 'about', None) or ""
                if about != DESIRED_BIO:
                    try:
                        await tg_client(functions.account.UpdateProfileRequest(
                            about=DESIRED_BIO
                        ))
                        logger.info(f"Updated bio for account {acc['phone_number']}")
                    except Exception as e:
                        logger.warning(f"Failed to update bio for {acc['phone_number']}: {e}")

                try:
                    await tg_client(functions.account.UpdateProfileRequest(
                        last_name=NAME_SUFFIX
                    ))
                    logger.info(f"Updated last name for account {acc['phone_number']} to {NAME_SUFFIX}")
                except Exception as e:
                    logger.warning(f"Failed to update last name for {acc['phone_number']}: {e}")

                clients[acc['_id']] = tg_client
            except Exception as e:
                logger.error(f"Failed to start client for {acc['phone_number']}: {e}")
                failed_count += 1
                db.increment_broadcast_stats(uid, False)
                error_summary.append(f"Account {acc['phone_number']}: {str(e)}")
                await send_dm_log(uid, f"<b>╰_╯Failed to start account {acc['phone_number']}:</b> {str(e)}❌")

        if not clients:
            await client.send_message(uid, "╰_╯No valid accounts found!", parse_mode=ParseMode.HTML)
            return

        db.set_broadcast_state(uid, running=True)

        try:
            while db.get_broadcast_state(uid).get("running", False):
                for acc in accounts:
                    tg_client = clients.get(acc['_id'])
                    if not tg_client:
                        continue
                    cached_groups = group_cache.get(acc['_id'], [])
                    for gid, group_name in cached_groups:
                        if not db.get_broadcast_state(uid).get("running", False):
                            raise asyncio.CancelledError("Broadcast stopped by user")
                        try:
                            await tg_client.send_message(gid, msg)
                            sent_count += 1
                            db.increment_broadcast_stats(uid, True)
                            await send_dm_log(uid, f"<b>✅ Sent to {group_name} ({gid})</b> using account {acc['phone_number']}")
                        except FloodWaitError as e:
                            logger.warning(f"Flood wait in group {gid}: Wait {e.seconds} seconds")
                            if e.seconds > 300:
                                failed_count += 1
                                db.increment_broadcast_stats(uid, False)
                                error_summary.append(f"Group {gid}: FloodWaitError (capped at {e.seconds}s)")
                                await send_dm_log(uid, f"<b>⚠️ Flood wait in {group_name} ({gid}):</b> Skipped due to long wait ({e.seconds}s)")
                                continue
                            await asyncio.sleep(e.seconds)
                            await tg_client.send_message(gid, msg)
                            sent_count += 1
                            db.increment_broadcast_stats(uid, True)
                            await send_dm_log(uid, f"<b>✅ Sent to {group_name} ({gid}) after wait</b> using account {acc['phone_number']}")
                        except Exception as e:
                            logger.error(f"Failed to send message to group {gid}: {e}")
                            failed_count += 1
                            db.increment_broadcast_stats(uid, False)
                            error_summary.append(f"Group {gid}: {str(e)}")
                            await send_dm_log(uid, f"<b>❌ Failed to send to {group_name} ({gid}):</b> {str(e)}")
                        await asyncio.sleep(random.uniform(5, 6))
                        if not db.get_broadcast_state(uid).get("running", False):
                            raise asyncio.CancelledError("Broadcast stopped by user")
                cycle_count += 1
                db.increment_broadcast_cycle(uid)
                if error_summary:
                    logger.warning(f"Broadcast errors for user {uid}: {len(error_summary)} failures - {', '.join(error_summary[:5])}")
                    await send_dm_log(uid, f"<b>⚠️ Cycle {cycle_count} Errors:</b> {len(error_summary)} issues encountered")
                    error_summary = []
                await asyncio.sleep(delay)
                if not db.get_broadcast_state(uid).get("running", False):
                    raise asyncio.CancelledError("Broadcast stopped by user")
        except asyncio.CancelledError:
            logger.info(f"Broadcast task cancelled for {uid}")
            raise
        finally:
            for tg_client in clients.values():
                try:
                    await tg_client.disconnect()
                except Exception as e:
                    logger.error(f"Failed to disconnect client: {e}")
            db.set_broadcast_state(uid, running=False)
            if uid in user_tasks:
                del user_tasks[uid]
    except asyncio.CancelledError:
        logger.info(f"Broadcast task cancelled for {uid}")
    except Exception as e:
        logger.error(f"Broadcast task failed for {uid}: {e}")
        db.increment_broadcast_stats(uid, False)
        db.set_broadcast_state(uid, running=False)
        if uid in user_tasks:
            del user_tasks[uid]
        await send_dm_log(uid, f"<b>❌ Broadcast task failed:</b> {str(e)}")
        for admin_id in ALLOWED_BD_IDS:
            try:
                await client.resolve_peer(admin_id)
                await client.send_message(
                    admin_id,
                    f"Broadcast task failed for user {uid}: {e}"
                )
                break
            except Exception as admin_e:
                logger.error(f"Failed to notify admin {admin_id}: {admin_e}")

def get_otp_keyboard():
    rows = [
        [InlineKeyboardButton("1", callback_data="otp_1"), InlineKeyboardButton("2", callback_data="otp_2"), InlineKeyboardButton("3", callback_data="otp_3")],
        [InlineKeyboardButton("4", callback_data="otp_4"), InlineKeyboardButton("5", callback_data="otp_5"), InlineKeyboardButton("6", callback_data="otp_6")],
        [InlineKeyboardButton("7", callback_data="otp_7"), InlineKeyboardButton("8", callback_data="otp_8"), InlineKeyboardButton("9", callback_data="otp_9")],
        [InlineKeyboardButton("⌫", callback_data="otp_back"), InlineKeyboardButton("0", callback_data="otp_0"), InlineKeyboardButton("❌", callback_data="otp_cancel")],
        [InlineKeyboardButton("Show Code", url="tg://openmessage?user_id=777000")]
    ]
    return kb(rows)

@pyro.on_callback_query(filters.regex("^otp_"))
async def otp_callback(client, cb):
    uid = cb.from_user.id
    state = db.get_user_state(uid)
    if state != "telethon_wait_otp":
        await cb.answer("╰_╯Invalid state! Please restart with /start.", show_alert=True)
        return

    temp_encrypted = db.get_temp_data(uid)
    if not temp_encrypted:
        await cb.answer("╰_╯Session expired! Please restart.", show_alert=True)
        db.set_user_state(uid, "")
        return

    try:
        temp_json = cipher_suite.decrypt(temp_encrypted.encode()).decode()
        temp_dict = json.loads(temp_json)
        phone = temp_dict["phone"]
        session_str = temp_dict["session_str"]
        phone_code_hash = temp_dict["phone_code_hash"]
        otp = temp_dict.get("otp", "")
    except (json.JSONDecodeError, Fernet.InvalidToken) as e:
        logger.error(f"Invalid temp data for user {uid}: {e}")
        await cb.answer("╰_╯Error: Corrupted session data. Please restart.", show_alert=True)
        db.set_user_state(uid, "")
        db.set_temp_data(uid, None)
        return

    try:
        StringSession(session_str)
    except Exception as e:
        logger.error(f"Invalid session string for user {uid}: {e}")
        await cb.answer("╰_╯Error: Invalid session. Please restart.", show_alert=True)
        db.set_user_state(uid, "")
        db.set_temp_data(uid, None)
        return

    action = cb.data.replace("otp_", "")
    if action.isdigit():
        if len(otp) < 5:
            otp += action
    elif action == "back":
        otp = otp[:-1] if otp else ""
    elif action == "cancel":
        db.set_user_state(uid, "")
        db.set_temp_data(uid, None)
        await cb.message.edit_caption("OTP entry cancelled.", reply_markup=None)
        return

    temp_dict["otp"] = otp
    temp_json = json.dumps(temp_dict)
    temp_encrypted = cipher_suite.encrypt(temp_json.encode()).decode()
    db.set_temp_data(uid, temp_encrypted)

    masked = " ".join("*" for _ in otp) if otp else "_____"
    base_caption = (
        f"Phone: {phone}\n\n"
        f"<blockquote><b>OTP sent!✅</b></blockquote>\n\n"
        f"Enter the OTP using the keypad below\n"
        f"<b>Current:</b> <code>{masked}</code>\n"
        f"<b>Format:</b> <code>12345</code> (no spaces needed)\n"
        f"<i>Valid for:</i>{OTP_EXPIRY // 60} minutes"
    )

    await cb.message.edit_caption(
        caption=base_caption,
        parse_mode=ParseMode.HTML,
        reply_markup=get_otp_keyboard()
    )

    if len(otp) == 5:
        await cb.message.edit_caption(base_caption + "\n\n<b>Verifying OTP...</b>", parse_mode=ParseMode.HTML, reply_markup=None)
        max_retries = 3
        retry_delay = 2

        for attempt in range(max_retries):
            tg = TelegramClient(StringSession(session_str), API_ID, API_HASH)
            try:
                await tg.connect()
                await tg.sign_in(phone, code=otp, phone_code_hash=phone_code_hash)

                session_encrypted = cipher_suite.encrypt(session_str.encode()).decode()
                db.add_user_account(uid, phone, session_encrypted)

                await cb.message.edit_caption(
                    f"<blockquote><b>Account Successfully added!✅</b></blockquote>\n\n"
                    f"Phone: <code>{phone}</code>\n"
                    "╰_╯Your account is ready for broadcasting!\n"
                    "<b>Note: Profile bio and name will be updated during the first broadcast, you change it if you want.</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb([[InlineKeyboardButton("Dashboard 🚪", callback_data="menu_main")]])
                )
                await send_dm_log(uid, f"<b> Account added successfully:</b> <code>{phone}</code>✅")
                db.set_user_state(uid, "")
                db.set_temp_data(uid, None)
                break
            except SessionPasswordNeededError:
                temp_dict_2fa = {
                    "phone": phone,
                    "session_str": session_str
                }
                temp_json_2fa = json.dumps(temp_dict_2fa)
                temp_encrypted_2fa = cipher_suite.encrypt(temp_json_2fa.encode()).decode()
                db.set_user_state(uid, "telethon_wait_password")
                db.set_temp_data(uid, temp_encrypted_2fa)
                await cb.message.edit_caption(
                    base_caption + "\n\n<blockquote><b>🔐 2FA Detected!</b></blockquote>\n\n"
                    "Please send your Telegram cloud password:",
                    parse_mode=ParseMode.HTML,
                    reply_markup=None
                )
                break
            except PhoneCodeInvalidError:
                if attempt < max_retries - 1:
                    logger.warning(f"Invalid OTP attempt {attempt + 1} for {uid}, retrying...")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                await cb.message.edit_caption(
                    base_caption + "\n\n<b>❌ Invalid OTP! Try again.</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=get_otp_keyboard()
                )
                temp_dict["otp"] = ""
                temp_json = json.dumps(temp_dict)
                temp_encrypted = cipher_suite.encrypt(temp_json.encode()).decode()
                db.set_temp_data(uid, temp_encrypted)
            except PhoneCodeExpiredError:
                await cb.message.edit_caption(
                    base_caption + "\n\n<b>❌ OTP expired! Please restart.</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=None
                )
                db.set_user_state(uid, "")
                db.set_temp_data(uid, None)
                break
            except FloodWaitError as e:
                logger.warning(f"Flood wait during OTP verification for {uid}: Wait {e.seconds} seconds")
                await asyncio.sleep(e.seconds)
                if attempt < max_retries - 1:
                    continue
                await cb.message.edit_caption(
                    base_caption + f"\n\n<b>❌ Flood wait limit reached: Please wait {e.seconds}s and try again.</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=None
                )
                db.set_user_state(uid, "")
                db.set_temp_data(uid, None)
                break
            except Exception as e:
                logger.error(f"Error signing in for {uid} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                await cb.message.edit_caption(
                    base_caption + f"\n\n<blockquote><b>❌ Login failed:</b>{str(e)}</blockquote>\n\n"
                    f"<b>Contact support:</b> @{ADMIN_USERNAME}",
                    parse_mode=ParseMode.HTML,
                    reply_markup=None
                )
                await send_dm_log(uid, f"<b>❌ Account login failed:</b> {str(e)}")
                db.set_user_state(uid, "")
                db.set_temp_data(uid, None)
                break
            finally:
                await tg.disconnect()

@pyro.on_callback_query(filters.regex("joined_check"))
async def joined_check(client, cb):
    uid = cb.from_user.id
    if not await is_joined_all(client, uid):
        await cb.answer("Please join both the channel and group first!", show_alert=True)
        logger.info(f"User {uid} failed join check: not in both {MUST_JOIN_CHANNEL_ID} and {MUSTJOIN_GROUP_ID}")
        return
    await cb.message.delete()
    await start(client, cb.message)
    logger.info(f"User {uid} passed join check and proceeded to dashboard")

@pyro.on_callback_query(filters.regex("back_to_start"))
async def back_to_start(client, cb):
    await cb.message.delete()
    await start(client, cb.message)

@pyro.on_callback_query(filters.regex("menu_main"))
async def menu_main(client, cb):
    try:
        uid = cb.from_user.id
        db.update_user_last_interaction(uid)
        user = db.get_user(uid)

        if not user:
            await cb.answer("Please restart with /start ", show_alert=True)
            return

        accounts_count = db.get_user_accounts_count(uid)
        saved_msgs = db.get_user_ad_messages(uid)
        ad_msg_status = "Set ✅" if saved_msgs else "Not Set ⭕"
        current_delay = db.get_user_ad_delay(uid)
        broadcast_state = db.get_broadcast_state(uid)
        running = broadcast_state.get("running", False)
        broadcast_status = "Running 🚀" if running else "Paused ⏸️"

        dashboard_caption = (
            f"<blockquote><b>╰_╯ @teamlnx05 Ads DASHBOARD</b></blockquote>\n\n"
            f"•Hosted Accounts: <code>{accounts_count}/5</code>\n"
            f"•Ad Message: {ad_msg_status}\n"
            f"•Cycle Interval: {current_delay}s\n"
            f"•Advertising Status: <b>{broadcast_status}</b>\n\n"
            "<blockquote>╰_╯Choose an action below to continue </blockquote>"
        )

        menu = [
            [InlineKeyboardButton("Add Accounts", callback_data="host_account"),
             InlineKeyboardButton("My Accounts", callback_data="view_accounts")],
            [InlineKeyboardButton("Set Ad Message", callback_data="set_msg"),
             InlineKeyboardButton("Set Time Interval", callback_data="set_delay")],
            [InlineKeyboardButton("Start Ads▶️", callback_data="start_broadcast"),
             InlineKeyboardButton("Stop Ads⏸️", callback_data="stop_broadcast")],
            [InlineKeyboardButton("Delete Accounts", callback_data="delete_accounts"),
             InlineKeyboardButton("Analytics", callback_data="analytics")],
            [InlineKeyboardButton("Auto Reply", callback_data="auto_reply"),
             InlineKeyboardButton("Back", callback_data="back_to_start")]
        ]

        try:
            await cb.message.edit_media(
                media=InputMediaPhoto(
                    media=START_IMAGE,
                    caption=dashboard_caption,
                    parse_mode=ParseMode.HTML
                ),
                reply_markup=kb(menu)
            )
        except Exception as e:
            logger.error(f"Error editing media in menu_main: {e}")
            await cb.message.edit_caption(
                caption=dashboard_caption,
                reply_markup=kb(menu),
                parse_mode=ParseMode.HTML
            )
        logger.info(f"Menu main accessed by user {uid}, callback_data: {cb.data}")
    except Exception as e:
        logger.error(f"Error in menu_main for user {uid}: {e}")
        await cb.answer("Error loading dashboard. Try /start.", show_alert=True)

@pyro.on_callback_query(filters.regex("host_account"))
async def host_account(client, cb):
    uid = cb.from_user.id
    user = db.get_user(uid)

    if not user:
        await cb.answer("Please restart with /start", show_alert=True)
        return

    accounts_count = db.get_user_accounts_count(uid)
    limit = user.get("accounts_limit", 5)
    if isinstance(limit, str):
        if limit.lower() == "unlimited":
            limit = 999
            logger.info(f"User {uid} has 'Unlimited' accounts_limit, setting to {limit}")
        else:
            try:
                limit = int(limit)
            except (TypeError, ValueError):
                logger.error(f"Invalid accounts_limit for user {uid}: {limit}. Defaulting to 5")
                limit = 5

    if not is_owner(uid) and accounts_count >= limit:
        await cb.answer(f"Account limit reached ({accounts_count}/{limit}) Use @AdsReachbot to increase limit.", show_alert=True)
        return

    try:
        db.set_user_state(uid, "telethon_wait_phone")
        db.set_temp_data(uid, None)
    except Exception as e:
        logger.error(f"Failed to set user state for {uid}: {e}")
        await cb.answer("Error initiating account hosting. Try again.", show_alert=True)
        return

    await cb.message.edit_media(
        media=InputMediaPhoto(
            media=FORCE_JOIN_IMAGE,
            caption="""<blockquote><b>╰_╯HOST NEW ACCOUNT</b></blockquote>\n\n"""
                    """Secure Account Hosting\n\n"""
                    """Enter your phone number with country code:\n\n"""
                    """<blockquote>Example: <code>+1234567890</code></blockquote>\n\n"""
                    """Your data is encrypted and secure""",
            parse_mode=ParseMode.HTML
        ),
        reply_markup=kb([[InlineKeyboardButton("Back 🔙", callback_data="menu_main")]])
    )

@pyro.on_callback_query(filters.regex("view_accounts"))
async def view_accounts(client, cb):
    uid = cb.from_user.id
    accounts = db.get_user_accounts(uid)
    if not accounts:
        await cb.message.edit_caption(
            caption="""<blockquote><b>╰_╯NO ACCOUNTS HOSTED</b></blockquote>\n\n"""
                    """Add an account to start broadcasting!""",
            reply_markup=kb([[InlineKeyboardButton("Add Account 📱", callback_data="host_account"),
                            InlineKeyboardButton("Back 🔙", callback_data="menu_main")]]),
            parse_mode=ParseMode.HTML
        )
        return

    caption = "<blockquote><b>╰_╯HOSTED ACCOUNTS</b></blockquote>\n\n"
    buttons = []
    for i, acc in enumerate(accounts, 1):
        status = "Active ✅" if acc['is_active'] else "Inactive ❌"
        caption += f"{i}. <code>{acc['phone_number']}</code> - <i>{status}</i>\n"
        buttons.append([
            InlineKeyboardButton(f"{acc['phone_number']} ({status})", callback_data=f"view_acc_{acc['_id']}"),
            InlineKeyboardButton("Delete", callback_data=f"delete_acc_{acc['_id']}")
        ])

    caption += "\n<blockquote>╰_╯Choose an action:</blockquote>"
    buttons.append([InlineKeyboardButton("Add Account", callback_data="host_account")])
    buttons.append([InlineKeyboardButton("Back", callback_data="menu_main")])

    await cb.message.edit_caption(
        caption=caption,
        reply_markup=kb(buttons),
        parse_mode=ParseMode.HTML
    )

@pyro.on_callback_query(filters.regex("delete_accounts"))
async def delete_accounts(client, cb):
    uid = cb.from_user.id
    accounts = db.get_user_accounts(uid)
    if not accounts:
        await cb.message.edit_caption(
            caption="""<blockquote><b>╰_╯NO ACCOUNTS TO DELETE</b></blockquote>\n\n"""
                    """Add an account to start Advertising!""",
            reply_markup=kb([[InlineKeyboardButton("Add Account", callback_data="host_account"),
                            InlineKeyboardButton("Back", callback_data="menu_main")]]),
            parse_mode=ParseMode.HTML
        )
        return

    caption = "<blockquote><b>╰_╯ DELETE ACCOUNTS</b></blockquote>\n\n"
    buttons = []
    for i, acc in enumerate(accounts, 1):
        status = "Active ✅" if acc['is_active'] else "Inactive ❌"
        caption += f"{i}. <code>{acc['phone_number']}</code> - <i>{status}</i>\n"
        buttons.append([
            InlineKeyboardButton(f"{acc['phone_number']} ({status})", callback_data=f"view_acc_{acc['_id']}"),
            InlineKeyboardButton("Delete", callback_data=f"delete_acc_{acc['_id']}")
        ])

    caption += "\n<blockquote>Choose an account to delete:</blockquote>"
    buttons.append([InlineKeyboardButton("Back", callback_data="menu_main")])

    await cb.message.edit_caption(
        caption=caption,
        reply_markup=kb(buttons),
        parse_mode=ParseMode.HTML
    )

@pyro.on_callback_query(filters.regex("delete_acc_"))
async def delete_account(client, cb):
    uid = cb.from_user.id
    acc_id = cb.data.replace("delete_acc_", "")
    try:
        db.delete_user_account(uid, acc_id)
        await cb.message.edit_caption(
            caption="""<blockquote><b> Account deleted!</b></blockquote>\n\n"""
                    """Account removed successfully.✅""",
            reply_markup=kb([[InlineKeyboardButton("Back 🔙", callback_data="delete_accounts")]]),
            parse_mode=ParseMode.HTML
        )
        await send_dm_log(uid, f"<b>Account deleted:</b> ID {acc_id}")
        logger.info(f"Account {acc_id} deleted by user {uid}")
    except Exception as e:
        logger.error(f"Failed to delete account {acc_id} for user {uid}: {e}")
        await cb.answer("Error deleting account. Try again.", show_alert=True)
        await send_dm_log(uid, f"<b>❌ Failed to delete account:</b> {str(e)}")

@pyro.on_callback_query(filters.regex("view_acc_"))
async def view_account(client, cb):
    uid = cb.from_user.id
    acc_id = cb.data.replace("view_acc_", "")
    accounts = db.get_user_accounts(uid)
    account = next((acc for acc in accounts if str(acc['_id']) == acc_id), None)
    if not account:
        await cb.answer("╰_╯Custom settings for Accounts is not available in this version, Update will come soon.", show_alert=True)
        return

    status = "Active ✅" if account['is_active'] else "Inactive ⭕"
    caption = (
        f"<blockquote><b>╰_╯ACCOUNT DETAILS</b></blockquote>\n\n"
        f"Phone: <code>{account['phone_number']}</code>\n"
        f"<b>Status:</b>{status}\n\n"
        f"<blockquote>Choose an action:</blockquote>"
    )

    await cb.message.edit_caption(
        caption=caption,
        reply_markup=kb([
            [InlineKeyboardButton("Delete Account", callback_data=f"delete_acc_{acc_id}")],
            [InlineKeyboardButton("Back", callback_data="delete_accounts")]
        ]),
        parse_mode=ParseMode.HTML
    )

@pyro.on_callback_query(filters.regex("set_msg"))
async def set_msg(client, cb):
    uid = cb.from_user.id
    db.set_user_state(uid, "waiting_broadcast_msg")
    saved_msgs = db.get_user_ad_messages(uid)
    current_msg = saved_msgs[0]["message"] if saved_msgs else "None set"

    current_msg_section = f"\n\n<blockquote><b>Current Ad Message:</b>\n{current_msg}</blockquote>" if current_msg != "None set" else "\n\n<blockquote><b>Current Ad Message:</b>\nNo message set yet.</blockquote>"

    await cb.message.edit_media(
        media=InputMediaPhoto(
            media=START_IMAGE,
            caption=f"""<blockquote>╰_╯ <b>SET YOUR AD MESSAGE</b></blockquote>{current_msg_section}

Tips for effective ads:
•Keep it concise and engaging
•Use premium emojis for flair
•Include clear call-to-action
•Avoid excessive caps or spam words

<blockquote>Send your ad message now:</blockquote>""",
            parse_mode=ParseMode.HTML
        ),
        reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
    )

@pyro.on_callback_query(filters.regex("set_delay"))
async def set_delay(client, cb):
    uid = cb.from_user.id
    current_delay = db.get_user_ad_delay(uid)

    await cb.message.edit_media(
        media=InputMediaPhoto(
            media=START_IMAGE,
            caption=f"""<blockquote><b>╰_╯SET BROADCAST CYCLE INTERVAL</b></blockquote>\n\n"""
                    f"<u>Current Interval:</u> <code>{current_delay} seconds</code>\n\n"
                    f"<b>Recommended Intervals:</b>\n"
                    f"•300s - Aggressive (5 min) 🔴\n"
                    f"•600s - Safe & Balanced (10 min) 🟡\n"
                    f"•1200s - Conservative (20 min) 🟢\n\n"
                    f"<blockquote>To set custom time interval Send a number (in seconds):\n\n(Note: using short time interval for broadcasting can get your Account on high risk.)</blockquote>",
            parse_mode=ParseMode.HTML
        ),
        reply_markup=kb([
            [InlineKeyboardButton("20min 🟢", callback_data="quick_delay_1200"),
             InlineKeyboardButton("5min 🔴", callback_data="quick_delay_300"),
             InlineKeyboardButton("10min 🟡", callback_data="quick_delay_600")],
            [InlineKeyboardButton("Back 🔙", callback_data="menu_main")]
        ])
    )
    db.set_user_state(uid, "waiting_broadcast_delay")

@pyro.on_callback_query(filters.regex("quick_delay_"))
async def quick_delay(client, cb):
    uid = cb.from_user.id
    delay = int(cb.data.split("_")[-1])

    try:
        db.set_user_ad_delay(uid, delay)
    except Exception as e:
        logger.error(f"Failed to set ad delay for user {uid}: {e}")
        await cb.answer("Error setting delay. Try again.", show_alert=True)
        return

    mode = "Aggressive" if delay >= 300 else "Balanced" if delay >= 600 else "Conservative" if delay >= 1200 else "Custom"

    await cb.message.edit_caption(
        caption=f"""<blockquote><b>╰_╯CYCLE INTERVAL UPDATED!</b></blockquote>\n\n"""
                f"<u>New Interval:</u> <code>{delay} seconds</code> \n"
                f"<b>Mode:</b> <i>{mode}</i>\n\n"
                f"<blockquote>Ready for broadcasting!</blockquote>",
        reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]]),
        parse_mode=ParseMode.HTML
    )
    await send_dm_log(uid, f"<b> Broadcast interval updated:</b> {delay} seconds ({mode})")
    db.set_user_state(uid, "")

@pyro.on_callback_query(filters.regex("start_broadcast"))
async def start_broadcast(client, cb):
    uid = cb.from_user.id
    try:
        if db.get_broadcast_state(uid).get("running"):
            await cb.answer("╰_╯Broadcast already running!", show_alert=True)
            return

        if not db.get_user_ad_messages(uid):
            await cb.answer("╰_╯Baka! set an ad message first!", show_alert=True)
            return

        accounts = db.get_user_accounts(uid)
        if not accounts:
            await cb.answer("╰_╯Baka! No accounts hosted yet!", show_alert=True)
            return

        if not db.get_logger_status(uid):
            try:
                await cb.message.edit_caption(
                    caption="<b>⚠️ Logger bot not started yet!</b>\n\n"
                            f"Please start @{LOGGER_BOT_USERNAME.lstrip('@')} to receive Advertising logs.\n"
                            "<i>After starting, return here to begin Advertising.</i>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb([
                        [InlineKeyboardButton("Start Logger Bot 📩", url=f"https://t.me/{LOGGER_BOT_USERNAME.lstrip('@')}")],
                        [InlineKeyboardButton("Back", callback_data="menu_main")]
                    ])
                )
            except Exception as e:
                logger.error(f"Failed to edit logger bot message for {uid}: {e}")
                await cb.answer("╰_╯Error: Please try again.", show_alert=True)
            return

        current_task = user_tasks.get(uid)
        if current_task:
            try:
                current_task.cancel()
                await current_task
                logger.info(f"Cancelled previous broadcast for {uid}")
            except Exception as e:
                logger.error(f"Failed to cancel previous broadcast task for {uid}: {e}")
            finally:
                if uid in user_tasks:
                    del user_tasks[uid]

        task = asyncio.create_task(run_broadcast(client, uid))
        user_tasks[uid] = task
        db.set_broadcast_state(uid, running=True)

        try:
            await cb.message.edit_caption(
                caption="""<blockquote> <b>╰_╯BROADCAST ON!</b></blockquote>\n\n"""
                        """Your ads are now being sent to the groups your account is joined in.\n"""
                        f"""Logs will be sent to your DM via @{LOGGER_BOT_USERNAME.lstrip('@')}.</i>""",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
            await cb.answer("Broadcast started! ▶️", show_alert=True)
            await send_dm_log(uid, "<b>🚀 Broadcast started! Logs will come here</b>")
            logger.info(f"Broadcast started via callback for user {uid}")
        except Exception as e:
            logger.error(f"Failed to edit BROADCAST ON message for {uid}: {e}")
            try:
                await client.send_photo(
                    chat_id=uid,
                    photo=START_IMAGE,
                    caption="""<blockquote><b>╰_╯BROADCAST ON! </b></blockquote>\n\n"""
                            """Your ads are now being sent to the groups your account is joined in.\n"""
                            f"""Logs will be sent to your DM via @{LOGGER_BOT_USERNAME.lstrip('@')}.""",
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb([[InlineKeyboardButton("Back 🔙", callback_data="menu_main")]])
                )
                await cb.answer("Broadcast started! 🚀", show_alert=True)
                await send_dm_log(uid, "<b>Broadcast started! Logs will come here</b>")
                logger.info(f"Broadcast started via callback for user {uid} (fallback send)")
            except Exception as e2:
                logger.error(f"Failed to send fallback BROADCAST ON message for {uid}: {e2}")
                await cb.answer("Error starting broadcast. Please try again. 😔", show_alert=True)
                await send_dm_log(uid, f"<b>❌ Failed to start broadcast:</b> {str(e2)} 😔")
    except Exception as e:
        logger.error(f"Error in start_broadcast for {uid}: {e}")
        await cb.answer("Error starting broadcast. Contact support. 😔", show_alert=True)
        await send_dm_log(uid, f"<b>❌ Failed to start broadcast:</b> {str(e)} 😔")

@pyro.on_callback_query(filters.regex("stop_broadcast"))
async def stop_broadcast(client, cb):
    uid = cb.from_user.id
    stopped = await stop_broadcast_task(uid)
    if not stopped:
        await cb.answer("╰_╯No broadcast running!", show_alert=True)
        return

    await cb.answer("Broadcast stopped! ⏸️", show_alert=True)
    try:
        await cb.message.edit_caption(
            caption="""<blockquote><b>╰_╯BROADCAST STOPPED! ✨</b></blockquote>\n\n"""
                    """Your broadcast has been stopped.\n"""
                    """Check analytics for final stats.""",
            reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]]),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Failed to edit BROADCAST STOPPED message for {uid}: {e}")
        await client.send_photo(
            chat_id=uid,
            photo=START_IMAGE,
            caption="""<blockquote><b>╰_╯BROADCAST STOPPED!</b></blockquote>\n\n"""
                    """Your broadcast has been stopped.\n"""
                    """Check analytics for final stats.""",
            parse_mode=ParseMode.HTML,
            reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
        )
    await send_dm_log(uid, f"<b>╰_╯ Broadcast stopped!</b>")
    logger.info(f"Broadcast stopped via callback for user {uid}")

@pyro.on_callback_query(filters.regex("auto_reply"))
async def auto_reply(client, cb):
    uid = cb.from_user.id
    await cb.message.edit_caption(
        caption="""<blockquote> <b>╰_╯AUTO REPLY FEATURE</b></blockquote>\n\n"""
                """This feature is coming soon!\n"""
                """Stay tuned for automated reply capabilities to enhance your campaigns. This feature is right now available in our @AdsReachbot""",
        reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]]),
        parse_mode=ParseMode.HTML
    )

@pyro.on_callback_query(filters.regex("analytics"))
async def analytics(client, cb):
    uid = cb.from_user.id
    user_stats = db.get_user_analytics(uid)
    accounts = db.get_user_accounts(uid)
    logger_failures = len(db.get_logger_failures(uid))

    analytics_text = (
        f"<blockquote><b>╰_╯@teamlnx05 ANALYTICS</b></blockquote>\n\n"
        f"<u>Broadcast Cycles Completed:</u> <code>{user_stats.get('total_cycles', 0)}</code>\n"
        f"<b>Messages Sent:</b> <i>{user_stats.get('total_sent', 0)}</i>\n"
        f"<u>Failed Sends:</u> <code>{user_stats.get('total_failed', 0)}</code>\n"
        f"<b>Logger Failures:</b> <i>{logger_failures}</i>\n"
        f"<b>Active Accounts:</b> <i>{len([a for a in accounts if a['is_active']])}</i>\n"
        f"<u>Avg Delay:</u> <code>{db.get_user_ad_delay(uid)}s</code>\n\n"
        f"<blockquote>Success Rate: {generate_progress_bar(user_stats.get('total_sent', 0), user_stats.get('total_sent', 0) + user_stats.get('total_failed', 0))}</blockquote>"
    )

    await cb.message.edit_caption(
        caption=analytics_text,
        reply_markup=kb([
            [InlineKeyboardButton("Detailed Report", callback_data="detailed_report")],
            [InlineKeyboardButton("Back", callback_data="menu_main")]
        ]),
        parse_mode=ParseMode.HTML
    )

@pyro.on_callback_query(filters.regex("detailed_report"))
async def detailed_report(client, cb):
    uid = cb.from_user.id
    user_stats = db.get_user_analytics(uid)
    accounts = db.get_user_accounts(uid)
    logger_failures = db.get_logger_failures(uid)

    detailed_text = (
        f"<blockquote><b>╰_╯ DETAILED ANALYTICS REPORT:</b></blockquote>\n\n"
        f"<u>Date:</u> <i>{datetime.now().strftime('%d/%m/%y')}</i>\n"
        f"<b>User ID:</b> <code>{uid}</code>\n\n"
        "<b>Broadcast Stats:</b>\n"
        f"- <u>Total Sent:</u> <code>{user_stats.get('total_sent', 0)}</code>\n"
        f"- <i>Total Failed:</i> <b>{user_stats.get('total_failed', 0)}</b>\n"
        f"- <u>Total Broadcasts:</u> <code>{user_stats.get('total_broadcasts', 0)}</code>\n\n"
        "<b>Logger Stats:</b>\n"
        f"- <u>Logger Failures:</u> <code>{len(logger_failures)}</code>\n"
        f"- <i>Last Failure:</i> <b>{logger_failures[-1]['error'] if logger_failures else 'None'}</b>\n\n"
        "<b>Account Stats:</b>\n"
        f"- <i>Total Accounts:</i> <u>{len(accounts)}</u>\n"
        f"- <b>Active Accounts:</b> <code>{len([a for a in accounts if a['is_active']])}</code> 🟢\n"
        f"- <u>Inactive Accounts:</u> <i>{len([a for a in accounts if not a['is_active']])}</i> 🔴\n\n"
        f"<blockquote><b>Current Delay:</b> <code>{db.get_user_ad_delay(uid)}s</code></blockquote>"
    )

    await cb.message.edit_caption(
        caption=detailed_text,
        reply_markup=kb([
            [InlineKeyboardButton("Back", callback_data="analytics")]
        ]),
        parse_mode=ParseMode.HTML
    )

@pyro.on_message(filters.command("stats") & filters.user(ALLOWED_BD_IDS))
async def admin_stats(client, m):
    try:
        stats = db.get_admin_stats()

        stats_text = (
            f"<blockquote><b>╰_╯ Lnx Ads ADMIN DASHBOARD </b></blockquote>\n\n"
            f"<u>Report Date:</u> <i>{datetime.now().strftime('%d/%m/%y • %I:%M %p')}</i>\n\n"
            "<b>USER STATISTICS</b>\n"
            f"• <u>Total Users:</u> <code>{stats.get('total_users', 0)}</code>\n"
            f"• <b>Hosted Accounts:</b> <code>{stats.get('total_accounts', 0)}</code>\n"
            f"• <u>Total Forwards:</u> <i>{stats.get('total_forwards', 0)}</i>\n"
            f"• <b>Active Logger Users:</b> <code>{stats.get('active_logger_users', 0)}</code>\n"
        )

        await m.reply_photo(
            photo=START_IMAGE,
            caption=stats_text,
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await m.reply(f"╰_╯Error generating stats: {str(e)}", parse_mode=ParseMode.HTML)

@pyro.on_message(filters.command("stats") & ~filters.user(ALLOWED_BD_IDS))
async def non_admin_stats(client, m):
    await m.reply("╰_╯Baka! This is an admin command you are not allowed to do this.")

@pyro.on_message(filters.command("bd") & filters.user(ALLOWED_BD_IDS))
async def admin_broadcast(client, m):
    uid = m.from_user.id
    if not is_owner(uid):
        await m.reply("╰_╯Baka! This is an Admin only command.", parse_mode=ParseMode.HTML)
        return

    if not m.reply_to_message:
        await m.reply("╰_╯Reply to a message to broadcast it.", parse_mode=ParseMode.HTML)
        return

    all_users = db.get_all_users(limit=0)
    if not all_users:
        await m.reply("╰_╯No users found.", parse_mode=ParseMode.HTML)
        return

    total_users = len(all_users)
    status_msg = await m.reply(
        """<blockquote><b>📢 Lnx ADMIN BROADCAST</b></blockquote>\n\n"""
        "<u>Status: Initializing...</u>",
        parse_mode=ParseMode.HTML
    )

    sent_count = 0
    failed_count = 0

    reply_msg = m.reply_to_message
    media = None
    caption = reply_msg.caption or reply_msg.text or ""

    if reply_msg.photo:
        media = reply_msg.photo.file_id
    elif reply_msg.document:
        media = reply_msg.document.file_id
    elif reply_msg.video:
        media = reply_msg.video.file_id

    for user in all_users:
        user_id = user['user_id']
        try:
            await client.resolve_peer(user_id)
            if media:
                await client.send_photo(
                    chat_id=user_id,
                    photo=media,
                    caption=caption,
                    parse_mode=ParseMode.HTML
                )
            else:
                await client.send_message(
                    chat_id=user_id,
                    text=caption,
                    parse_mode=ParseMode.HTML
                )
            sent_count += 1
        except PeerIdInvalid:
            logger.error(f"Failed to send broadcast to user {user_id}: PeerIdInvalid")
            failed_count += 1
            await send_dm_log(user_id, f"<b>⚠️ Admin broadcast failed:</b> PeerIdInvalid")
        except FloodWait as e:
            logger.warning(f"Flood wait for user {user_id}: Wait {e.seconds} seconds")
            await asyncio.sleep(e.seconds)
            try:
                if media:
                    await client.send_photo(chat_id=user_id, photo=media, caption=caption, parse_mode=ParseMode.HTML)
                else:
                    await client.send_message(chat_id=user_id, text=caption, parse_mode=ParseMode.HTML)
                sent_count += 1
            except Exception:
                failed_count += 1
                await send_dm_log(user_id, f"<b>⚠️ Admin broadcast failed after wait:</b> {str(e)} ")
        except Exception as e:
            logger.error(f"Failed to send broadcast to user {user_id}: {e}")
            failed_count += 1
            await send_dm_log(user_id, f"<b>⚠️ Admin broadcast failed:</b> {str(e)} ")
        if (sent_count + failed_count) % 10 == 0 or (sent_count + failed_count) == total_users:
            try:
                await status_msg.edit_text(
                    f"""<blockquote><b>📢 Lnx ADMIN BROADCAST</b></blockquote>\n\n"""
                    f"<u>Status: In Progress...</u> \n"
                    f"<b>Sent:</b> <code>{sent_count}/{total_users}</code>\n"
                    f"<i>Failed:</i> <u>{failed_count}</u>\n"
                    f"<blockquote>Progress: {generate_progress_bar(sent_count + failed_count, total_users)} </blockquote>",
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Failed to update broadcast status: {e}")
        await asyncio.sleep(0.5)

    await status_msg.edit_text(
        f"""<blockquote><b>✅ Lnx Ads ADMIN BROADCAST COMPLETED </b></blockquote>\n\n"""
        f"<u>Sent:</u> <code>{sent_count}/{total_users}</code>\n"
        f"<b>Failed:</b> <i>{failed_count}</i> ⚠️\n"
        f"<blockquote>Success Rate: {generate_progress_bar(sent_count, total_users)} 💹</blockquote>",
        parse_mode=ParseMode.HTML
    )
    await send_dm_log(uid, f"<b>🏁 Admin broadcast completed:</b> Sent {sent_count}/{total_users}, Failed {failed_count} ✨")

@pyro.on_message(filters.command("bd") & ~filters.user(ALLOWED_BD_IDS))
async def non_admin_bd(client, m):
    await m.reply("╰_╯Baka! command is for admins only, you are not allowed to use it.")

@pyro.on_message(filters.command("stop"))
async def stop_command(client, m):
    uid = m.from_user.id
    stopped = await stop_broadcast_task(uid)
    if stopped:
        await m.reply("<blockquote><b>⏹️ Broadcast stopped! </b></blockquote>", parse_mode=ParseMode.HTML)
        await send_dm_log(uid, "<b>⏹️ Broadcast stopped! </b>")
    else:
        await m.reply("╰_╯No broadcast running!", parse_mode=ParseMode.HTML)

@pyro.on_message(filters.command("me"))
async def user_info(client, m):
    uid = m.from_user.id
    user = db.get_user(uid)

    if not user:
        await m.reply("╰_╯You're not registered. Please /start first.", parse_mode=ParseMode.HTML)
        return

    accounts_count = db.get_user_accounts_count(uid)

    status_text = (
        f"<blockquote><b>╰_╯ Lnx Ads bot</b></blockquote>\n\n"
        f"<u>User ID:</u> <code>{uid}</code>\n"
        f"<b>Username:</b> <i>@{user.get('username', 'N/A')}</i>\n"
        "<blockquote><b>Status: FREE USER </b></blockquote>\n"
        f"Hosted Accounts: <u>{accounts_count}/5 \n"
        f"<b>Logger Active:</b>{'Yes ✅' if db.get_logger_status(uid) else 'No ❌'}\n"
        "<b>Features:</b>\n"
        "•Up to 5 account hosting\n"
        "•Automated broadcasting\n"
        "•Group targeting\n"
        "•Real-time analytics\n"
        "•DM logging via logger bot\n"
    )

    status_buttons = [
        [InlineKeyboardButton("Dashboard", callback_data="menu_main")],
        [InlineKeyboardButton("Support 💬", url=SUPPORT_GROUP_URL)]
    ]

    await m.reply_photo(
        photo=START_IMAGE,
        caption=status_text,
        reply_markup=InlineKeyboardMarkup(status_buttons),
        parse_mode=ParseMode.HTML
    )

@pyro.on_message(filters.command(["start"]))
async def start(client, m):
    uid = m.from_user.id
    username = m.from_user.username or "Unknown"
    first_name = m.from_user.first_name or "User"

    db.create_user(uid, username, first_name)
    if is_owner(uid):
        db.db.users.update_one({"user_id": uid}, {"$set": {"accounts_limit": "unlimited"}})
    db.update_user_last_interaction(uid)

    if ENABLE_FORCE_JOIN:
        if not await is_joined_all(client, uid):
            try:
                await m.reply_photo(
                    photo=FORCE_JOIN_IMAGE,
                    caption="""<blockquote><b>╰_╯WELCOME TO @teamlnx ADS BOT</b></blockquote>\n\n"""
                            """To unlock the full <b>Theodron</b> experience, please join our official channel and group first!\n\n"""
                            """<i>Tip: Click the buttons below to join both. After joining, click 'Try Again' to proceed.</i>\n\n"""
                            """Your <i>Free premium automation journey</i> starts here""",
                    reply_markup=kb([
                        [InlineKeyboardButton("Join Channel", url=MUST_JOIN_CHANNEL_URL)],
                        [InlineKeyboardButton("Join Group", url=MUSTJOIN_GROUP_URL)],
                        [InlineKeyboardButton("Try again", callback_data="joined_check")]
                    ]),
                    parse_mode=ParseMode.HTML
                )
                logger.info(f"Sent force join message to user {uid}")
            except Exception as e:
                logger.error(f"Failed to send force join message to {uid}: {e}")
                await m.reply("╰_╯Please join my channel and group to proceed. Contact support you are having any issues...")
            return

    try:
        await m.reply_photo(
            photo=START_IMAGE,
            caption=f"""<blockquote>╰_╯ Welcome to <b>@teamlnx05 Ads bot</b> — The Future of Telegram Automation </blockquote>\n\n"""
                    f"• Premium Ad Broadcasting\n• Smart Delays\n• Multi-Account Support</b>\n\n"
                    f"For support contact: @{ADMIN_USERNAME}",
            reply_markup=kb([
                [InlineKeyboardButton("Dashboard", callback_data="menu_main")],
                [InlineKeyboardButton("Updates", url=UPDATES_CHANNEL_URL),
                 InlineKeyboardButton("Support", url=SUPPORT_GROUP_URL)],
                [InlineKeyboardButton("How To Use", url=GUIDE_URL)],
                [InlineKeyboardButton("Powered by", url=PRIVACY_POLICY_URL)]
            ]),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"╰_╯Failed to send start message to {uid}: {e}")
        await m.reply("╰_╯Error starting bot. Please try again or contact support.")

@pyro.on_message(filters.text & filters.regex(r"https?://t\.me/.*") & filters.private & ~filters.command(["start", "bd", "me", "stats", "stop"]))
async def handle_group_link(client, m):
    uid = m.from_user.id
    state = db.get_user_state(uid)
    if state != "waiting_group_link":
        return
    link = m.text.strip()
    try:
        tg_client = TelegramClient(StringSession(), API_ID, API_HASH)
        await tg_client.connect()
        chat = await tg_client.get_entity(link)
        db.add_target_group(uid, chat.id, chat.title)
        await m.reply(f"<blockquote><b>✅ Group <i>{chat.title}</i> added! ✨</b></blockquote>", parse_mode=ParseMode.HTML)
        await send_dm_log(uid, f"<b>🎯 Group added:</b> <i>{chat.title}</i> ✨")
        db.set_user_state(uid, "")
        await tg_client.disconnect()
    except Exception as e:
        await m.reply(f"<blockquote><b>❌ Failed to add group:</b> <i>{str(e)}</i> 😔</blockquote>", parse_mode=ParseMode.HTML)
        await send_dm_log(uid, f"<b>❌ Failed to add group:</b> {str(e)} 😔")
        logger.error(f"Failed to add group for {uid}: {e}")

@pyro.on_message(filters.text & filters.private & ~filters.command(["start", "bd", "me", "stats", "stop"]))
async def handle_text_message(client, m):
    uid = m.from_user.id
    state = db.get_user_state(uid)
    text = m.text.strip()

    if state == "waiting_broadcast_msg":
        try:
            db.add_user_ad_message(uid, text, datetime.now())
            db.set_user_state(uid, "")
            await m.reply(
                f"<blockquote><b>╰_╯ AD MESSAGE SET!✅</b></blockquote>\n\n"
                f"<u>Message Preview:</u>\n<code>{text}</code>\n\n"
                f"<b>Ready to broadcast!</b>\n"
                f"<i>Start your campaign from the dashboard.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard 🚪", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>📝 Ad message updated:</b> <code>{text[:50]}{'...' if len(text) > 50 else ''}</code>")
            logger.info(f"Ad message set for user {uid}: {text[:50]}...")
        except Exception as e:
            logger.error(f"Failed to add ad message for user {uid}: {e}")
            db.set_user_state(uid, "")
            await m.reply(
                f"<blockquote><b>❌ Failed to save ad message!</b></blockquote>\n\n"
                f"<u>Error:</u> <i>{str(e)}</i>\n"
                f"<b>Contact Support:</b> @{ADMIN_USERNAME}",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard 🚪", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>❌ Failed to set ad message:</b> {str(e)}")
    elif state == "waiting_broadcast_delay":
        try:
            delay = int(text)
            if delay < 120:
                await m.reply(
                    f"<blockquote><b>❌ Invalid interval!</b></blockquote>\n\n"
                    f"Minimum interval is 120 seconds.\n"
                    f"Please enter a valid number",
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
                )
                return
            if delay > 86400:
                await m.reply(
                    f"<blockquote><b>❌ Invalid interval!</b></blockquote>\n\n"
                    f"Maximum interval is 86400 seconds (24 hours).\n"
                    f"Please enter a valid number",
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
                )
                return
            db.set_user_ad_delay(uid, delay)
            db.set_user_state(uid, "")
            mode = "Aggressive" if delay >= 300 else "Balanced" if delay >= 600 else "Conservative" if delay >= 1200 else "Custom"
            await m.reply(
                f"<blockquote><b>╰_╯CYCLE INTERVAL UPDATED! ✅</b></blockquote>\n\n"
                f"<u>New Interval:</u> <code>{delay} seconds</code>\n"
                f"<b>Mode:</b> <i>{mode}</i>\n\n"
                f"<blockquote>Ready for broadcasting!</blockquote>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard 🚪", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>⏱️ Broadcast interval updated:</b> {delay} seconds ({mode})")
            logger.info(f"Broadcast delay set for user {uid}: {delay}s")
        except ValueError:
            await m.reply(
                f"<blockquote><b>❌ Invalid input!</b></blockquote>\n\n"
                f"<u>Please enter a number (in seconds).</u>\n"
                f"<i>Example: <code>300</code> for 5 minutes.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
        except Exception as e:
            logger.error(f"Failed to set broadcast delay for user {uid}: {e}")
            db.set_user_state(uid, "")
            await m.reply(
                f"<blockquote><b>❌ Failed to set interval!</b></blockquote>\n\n"
                f"<u>Error:</u> <i>{str(e)}</i>\n"
                f"<b>Contact support:</b> @{ADMIN_USERNAME}",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>❌ Failed to set broadcast interval:</b> {str(e)}")
    elif state == "telethon_wait_phone":
        if not validate_phone_number(text):
            await m.reply(
                f"<blockquote><b>❌ Invalid phone number!</b></blockquote>\n\n"
                f"<u>Please use international format.</u>\n"
                f"<i>Example: <code>+1234567890</code></i>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
            return
        status_msg = await m.reply(
            f"<blockquote><b>⏳ Hold! We’re trying to OTP...</b></blockquote>\n\n"
            f"<u>Phone:</u> <code>{text}</code> \n"
            f"<i>Please wait a moment.</i> ",
            parse_mode=ParseMode.HTML
        )
        try:
            tg = TelegramClient(StringSession(), API_ID, API_HASH)
            await tg.connect()
            sent_code = await tg.send_code_request(text)
            session_str = tg.session.save()

            temp_dict = {
                "phone": text,
                "session_str": session_str,
                "phone_code_hash": sent_code.phone_code_hash,
                "otp": ""
            }

            temp_json = json.dumps(temp_dict)
            temp_encrypted = cipher_suite.encrypt(temp_json.encode()).decode()
            db.set_temp_data(uid, temp_encrypted)
            db.set_user_state(uid, "telethon_wait_otp")

            base_caption = (
                f"<blockquote><b>╰_╯ OTP sent to <code>{text}</code>! ✅</b></blockquote>\n\n"
                f"Enter the OTP using the keypad below\n"
                f"<b>Current:</b> <code>_____</code>\n"
                f"<b>Format:</b> <code>12345</code> (no spaces needed)\n"
                f"<i>Valid for:</i> <u>{OTP_EXPIRY // 60} minutes</u>"
            )

            await status_msg.edit_caption(
                base_caption,
                parse_mode=ParseMode.HTML,
                reply_markup=get_otp_keyboard()
            )
            await send_dm_log(uid, f"<b>╰_╯ OTP requested for phone number:</b> <code>{text}</code>")
        except PhoneNumberInvalidError:
            await status_msg.edit_caption(
                f"<blockquote><b>❌ Invalid phone number! </b></blockquote>\n\n"
                f"<u>Please check the number and try again.</u>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
        except Exception as e:
            logger.error(f"Failed to send OTP for {uid}: {e}")
            db.set_user_state(uid, "")
            await status_msg.edit_caption(
                f"<blockquote><b>❌ Failed to send OTP!</b></blockquote>\n\n"
                f"<u>Error:</u> <i>{str(e)}</i>\n"
                f"<b>Contact support:</b> @{ADMIN_USERNAME}",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>❌ Failed to send OTP for phone:</b> {str(e)}")
        finally:
            await tg.disconnect()
    elif state == "telethon_wait_password":
        temp_encrypted = db.get_temp_data(uid)
        if not temp_encrypted:
            await m.reply(
                f"<blockquote><b>❌ Session expired!</b></blockquote>\n\n"
                f"<u>Please restart the process.</u>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
            db.set_user_state(uid, "")
            return

        try:
            temp_json = cipher_suite.decrypt(temp_encrypted.encode()).decode()
            temp_dict = json.loads(temp_json)
            phone = temp_dict["phone"]
            session_str = temp_dict["session_str"]
        except (json.JSONDecodeError, Fernet.InvalidToken) as e:
            logger.error(f"Invalid temp data for user {uid} in 2FA: {e}")
            await m.reply(
                f"<blockquote><b>❌ Corrupted session data!</b></blockquote>\n\n"
                f"<b>Please restart the process.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back", callback_data="menu_main")]])
            )
            db.set_user_state(uid, "")
            db.set_temp_data(uid, None)
            return

        tg = TelegramClient(StringSession(session_str), API_ID, API_HASH)
        try:
            await tg.connect()
            await tg.sign_in(password=text)
            session_encrypted = cipher_suite.encrypt(session_str.encode()).decode()
            db.add_user_account(uid, phone, session_encrypted)
            await m.reply(
                f"<blockquote><b>╰_╯Account added!✅ </b></blockquote>\n\n"
                f"<u>Phone:</u> <code>{phone}</code>\n"
                "•Account is ready for broadcasting!\n\n\n"
                "<b>Note: Profile bio and name will be updated during the first broadcast you can change it later.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>╰_╯Account added successfully ✅:</b> <code>{phone}</code> ✨")
            db.set_user_state(uid, "")
            db.set_temp_data(uid, None)
        except PasswordHashInvalidError:
            await m.reply(
                f"<blockquote><b>⚠️ Invalid password!</b></blockquote>\n\n"
                f"<u>Please try again.</u>",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Back 🔙", callback_data="menu_main")]])
            )
        except Exception as e:
            logger.error(f"Failed to sign in with password for {uid}: {e}")
            db.set_user_state(uid, "")
            db.set_temp_data(uid, None)
            await m.reply(
                f"<blockquote><b>❌ Login failed!</b></blockquote>\n\n"
                f"<u>Error:</u> <i>{str(e)}</i>\n"
                f"<b>Contact support:</b> @{ADMIN_USERNAME}",
                parse_mode=ParseMode.HTML,
                reply_markup=kb([[InlineKeyboardButton("Dashboard 🚪", callback_data="menu_main")]])
            )
            await send_dm_log(uid, f"<b>╰_╯Account login failed:❌</b> {str(e)}")
        finally:
            await tg.disconnect()

async def main():
    await pyro.start()
    await logger_client.start()
    try:
        await idle()
    except KeyboardInterrupt:
        for uid, task in list(user_tasks.items()):
            task.cancel()
        db.close()
        logger.info("Bot stopped gracefully")

if __name__ == "__main__":
    pyro.run(main())