import redis
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Fallback in-memory dictionary cache
_memory_cache = {}
redis_client = None
redis_enabled = False

try:
    # Attempt to connect to local Redis service (default localhost:6379)
    # socket_timeout is set low to prevent blocking API requests if Redis is starting or unreachable
    redis_client = redis.Redis(
        host="localhost", 
        port=6379, 
        db=0, 
        socket_timeout=1.0, 
        decode_responses=True
    )
    # Check if connection is active
    if redis_client.ping():
        logger.info("Successfully connected to Redis cache.")
        redis_enabled = True
except Exception as e:
    logger.warning(f"Redis connection failed: {e}. Falling back to in-memory dictionary cache.")
    redis_client = None
    redis_enabled = False

def get_cached_response(query: str) -> dict | None:
    """
    Looks up a user query in the cache. 
    Checks Redis first, falling back to in-memory dictionary if Redis is disabled/errors.
    """
    key = f"chat_cache:{query.strip().lower()}"
    
    if redis_enabled and redis_client:
        try:
            cached_val = redis_client.get(key)
            if cached_val:
                logger.info("Cache HIT (Redis)")
                return json.loads(cached_val)
        except Exception as e:
            logger.warning(f"Redis retrieval error: {e}. Retrying with in-memory fallback.")
            
    # Check in-memory fallback
    cached_val = _memory_cache.get(key)
    if cached_val is not None:
        logger.info("Cache HIT (In-Memory)")
    return cached_val

def set_cached_response(query: str, response: dict, expire_seconds: int = 3600) -> None:
    """
    Stores a query-response pair in the cache.
    Tries Redis first, then falls back to the in-memory dictionary.
    """
    key = f"chat_cache:{query.strip().lower()}"
    
    if redis_enabled and redis_client:
        try:
            redis_client.set(key, json.dumps(response), ex=expire_seconds)
            logger.info("Cached response stored in Redis.")
            return
        except Exception as e:
            logger.warning(f"Redis storage error: {e}. Storing in in-memory fallback instead.")
            
    _memory_cache[key] = response
    logger.info("Cached response stored in-memory.")
